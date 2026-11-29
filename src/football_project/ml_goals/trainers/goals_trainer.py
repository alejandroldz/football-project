import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import PoissonRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

from football_project.ml_goals import scoreline
from football_project.ml_goals.contracts.contracts import FEATURES, MERCADO
from football_project.ml_goals.scoreline import goles_esperados
from football_project.repositories.interfaces.match_repository import MatchRepository
from football_project.repositories.interfaces.model_repository import ModelRepository

MERCADO = ["prob_local_mercado", "prob_empate_mercado", "prob_visitante_mercado"]

FEATURES = [
    "elo_diferencia_ajustada_pre",
    *MERCADO,
    "goles_favor_media_10_local_pre",
    "goles_contra_media_10_local_pre",
    "goles_favor_media_10_visitante_pre",
    "goles_contra_media_10_visitante_pre",
    "xg_favor_media_10_local_pre",
    "xg_contra_media_10_local_pre",
    "xg_favor_media_10_visitante_pre",
    "xg_contra_media_10_visitante_pre",
    "goles_favor_media_casa_5_local_pre",
    "goles_contra_media_casa_5_local_pre",
    "goles_favor_media_fuera_5_visitante_pre",
    "goles_contra_media_fuera_5_visitante_pre",
]

# Un modelo por equipo (goles_local, goles_visitante). Cada uno promedia una
# regresión de Poisson regularizada y un XGBoost de Poisson (ver manifest).
TARGETS = {"local": "goles_local", "visitante": "goles_visitante"}
COLUMNA_FILTRO = "partidos_temporada_local_pre"

DEFAULT_PARAMS = {
    "glm": {"alpha": 0.1, "max_iter": 1000},
    "xgb": {
        "n_estimators": 150,
        "learning_rate": 0.05,
        "max_depth": 3,
        "min_child_weight": 30,
        "subsample": 0.9,
        "colsample_bytree": 0.5,
        "reg_lambda": 50,
        "reg_alpha": 1,
        "gamma": 0,
    },
}


def _estimadores(params, random_state):
    return [
        make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), PoissonRegressor(**params["glm"])),
        XGBRegressor(objective="count:poisson", random_state=random_state, **params["xgb"]),
    ]


def _deviance_poisson(mu, y):
    """Deviance media de Poisson (menor es mejor); más justa que el MAE para conteos."""
    mu = np.clip(mu, 1e-9, None)
    y = np.asarray(y, float)
    termino = np.where(y > 0, y * np.log(np.where(y > 0, y, 1) / mu), 0) - (y - mu)
    return float(2 * termino.mean())


def _ece(p, y, bins=5):
    """Error de calibración esperado: diferencia media entre probabilidad y frecuencia por tramo."""
    p = np.asarray(p, float)
    y = np.asarray(y, float)
    tramos = np.minimum((p * bins).astype(int), bins - 1)
    return float(sum(abs(p[tramos == b].mean() - y[tramos == b].mean()) * (tramos == b).mean() for b in np.unique(tramos)))


def _log_loss(p, y):
    p = np.clip(p, 1e-12, 1 - 1e-12)
    return float(-(y * np.log(p) + (1 - y) * np.log(1 - p)).mean())


class GoalsTrainer:
    def __init__(self, name, version, con_cuotas=True):
        self.name = name
        self.version = version
        self.features = [f for f in FEATURES if con_cuotas or f not in MERCADO]

    def train_from_repository(
        self,
        repository: MatchRepository,
        params=DEFAULT_PARAMS,
        min_matches=3,
        random_state=42,
        test_size=0.2,
    ):
        return self.train(
            repository.get_all(),
            params,
            min_matches=min_matches,
            random_state=random_state,
            test_size=test_size,
        )

    def prepare(self, df, test_size=0.2, min_matches=3):
        if not 0 < test_size < 1:
            raise ValueError("test_size must be between 0 and 1")
        if min_matches < 0:
            raise ValueError("min_matches must be non-negative")

        requeridas = {"fecha_partido", COLUMNA_FILTRO, *self.features, *TARGETS.values()}
        faltan = sorted(requeridas - set(df.columns))
        if faltan:
            raise ValueError(f"Missing required columns: {faltan}")

        d = df.dropna(subset=list(TARGETS.values())).copy()
        if MERCADO[0] in self.features:
            # El modelo con cuotas solo aprende de partidos con las tres cuotas.
            d = d.dropna(subset=MERCADO)
        d["fecha_partido"] = pd.to_datetime(d["fecha_partido"])
        d = d[d[COLUMNA_FILTRO] >= min_matches]
        d = d.sort_values(by="fecha_partido").reset_index(drop=True)
        if d.empty:
            raise ValueError("No matches remain after applying the training filter")

        fecha_corte = pd.to_datetime(d["fecha_partido"].quantile(1 - test_size))
        train = d[d["fecha_partido"] <= fecha_corte]
        test = d[d["fecha_partido"] > fecha_corte]
        if train.empty or test.empty:
            raise ValueError("Temporal split must contain both train and test rows")

        objetivos = list(TARGETS.values())
        return train[self.features], test[self.features], train[objetivos], test[objetivos]

    def train(self, df, params=DEFAULT_PARAMS, min_matches=3, random_state=42, test_size=0.2):
        X_train, X_test, y_train, y_test = self.prepare(df, test_size, min_matches)

        def ajustar(X, y):
            return {
                lado: [m.fit(X, y[col]) for m in _estimadores(params, random_state)]
                for lado, col in TARGETS.items()
            }

        # Evaluación temporal: ajusta solo con el pasado y mide en el 20% final.
        modelo = ajustar(X_train, y_train)
        lh = goles_esperados(modelo["local"], X_test)
        la = goles_esperados(modelo["visitante"], X_test)
        metrics = self.evaluate(lh, la, y_test)
        # Referencia: la media de goles de entrenamiento para todos los partidos.
        media = y_train.mean()
        baseline = self.evaluate(np.full(len(X_test), media["goles_local"]), np.full(len(X_test), media["goles_visitante"]), y_test)
        # Modelo final: reajustado con todos los partidos, como el modelo 1X2.
        final_model = ajustar(pd.concat([X_train, X_test]), pd.concat([y_train, y_test]))

        return {
            "Name": self.name,
            "version": self.version,
            "feature_columns": self.features,
            "n_train": len(X_train),
            "n_test": len(X_test),
            "test_size": test_size,
            "min_matches": min_matches,
            "params": params,
            "metrics": metrics,
            "baseline": baseline,
            "model": final_model,
        }

    @staticmethod
    def evaluate(lh, la, y_test):
        """Métricas de los goles esperados (lh, la) frente a los goles reales."""
        m = scoreline.matriz(lh, la)
        gl = y_test["goles_local"].to_numpy()
        gv = y_test["goles_visitante"].to_numpy()
        mk = scoreline.mercados(m)
        k = m.shape[1] - 1
        acierto = m[np.arange(len(gl)), np.minimum(gl, k), np.minimum(gv, k)]
        return {
            "log_score_marcador": float(-np.log(np.clip(acierto, 1e-12, 1)).mean()),
            "log_loss_ambos_marcan": _log_loss(mk["ambos_marcan"], (gl > 0) & (gv > 0)),
            "log_loss_mas_2_5": _log_loss(mk["total_mas"][2.5], gl + gv > 2.5),
            "ece_ambos_marcan": _ece(mk["ambos_marcan"], (gl > 0) & (gv > 0)),
            "ece_mas_2_5": _ece(mk["total_mas"][2.5], gl + gv > 2.5),
            "deviance_goles_local": _deviance_poisson(lh, gl),
            "deviance_goles_visitante": _deviance_poisson(la, gv),
            "mae_goles_local": float(np.abs(lh - gl).mean()),
            "mae_goles_visitante": float(np.abs(la - gv).mean()),
        }

    def save_bundle(self, results, repository: ModelRepository):
        repository.save(results["model"], self.create_manifest(results))

    def create_manifest(self, results):
        return {
            "name": results["Name"],
            "version": results["version"],
            "model_type": "Poisson GLM + XGBoost (promedio)",
            "targets": TARGETS,
            "feature_columns": results["feature_columns"],
            "filter": {
                "column": COLUMNA_FILTRO,
                "operator": ">=",
                "min_value": results["min_matches"],
            },
            "split": {"strategy": "temporal", "test_size": results["test_size"]},
            "training": {"params": results["params"]},
            "metrics": results["metrics"],
            "baseline": results["baseline"],
        }
