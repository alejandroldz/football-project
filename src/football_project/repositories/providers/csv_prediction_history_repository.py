from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
from typing import Callable, Sequence

import pandas as pd

from football_project.ml_1x2.contracts.contracts import MatchPrediction
from football_project.ml_goals.contracts.contracts import GoalsPrediction
from football_project.repositories.interfaces.prediction_history_repository import (
    PredictionHistoryRepository,
)

CLAVE = ["fecha", "local", "visitante"]
PROBS = ["probabilidad_local", "probabilidad_empate", "probabilidad_visitante", "prediction"]
COLUMNAS = [
    *CLAVE,
    "probabilidad_local",
    "probabilidad_empate",
    "probabilidad_visitante",
    "prediction",
    "predicted_at",
]

# Predicción de goles guardada junto al 1X2: la línea principal es el más/menos 2.5.
LINEA_GOLES = 2.5
PREDICCION_MAS = "MAS_2_5"
PREDICCION_MENOS = "MENOS_2_5"
COLUMNAS_GOLES = [
    "goles_esperados_local",
    "goles_esperados_visitante",
    "probabilidad_mas_2_5",
    "prediction_goles",
]


class CsvPredictionHistoryRepository(PredictionHistoryRepository):
    """Guarda las predicciones en data/history/predictions.csv.

    La clave es (fecha, local, visitante). Mientras el partido no se ha jugado la
    predicción se actualiza si cambia; una vez pasada su fecha, o si no cambia, se
    conserva la fila original (con su predicted_at).
    """

    def __init__(
        self,
        base_dir: str | Path = "data/history",
        hoy: Callable[[], date] = lambda: datetime.now(ZoneInfo("Europe/Madrid")).date(),
    ) -> None:
        self.path = Path(base_dir) / "predictions.csv"
        self.hoy = hoy

    def exists(self) -> bool:
        return self.path.is_file()

    def get(self, desde: date | None = None, hasta: date | None = None) -> pd.DataFrame:
        if not self.exists():
            return pd.DataFrame(columns=COLUMNAS)
        df = pd.read_csv(self.path, encoding="utf-8-sig", dtype={"fecha": str})
        fechas = pd.to_datetime(df["fecha"]).dt.date
        if desde is not None:
            df = df[fechas >= desde]
            fechas = fechas[df.index]
        if hasta is not None:
            df = df[fechas <= hasta]
        return df.sort_values(CLAVE).reset_index(drop=True)

    def save(self, predictions: Sequence[MatchPrediction]) -> Path:
        ahora = datetime.now(timezone.utc).isoformat(timespec="seconds")
        nuevas = pd.DataFrame(
            [
                {
                    "fecha": p.fecha.isoformat(),
                    "local": p.local,
                    "visitante": p.visitante,
                    "probabilidad_local": round(p.probabilidad_local, 6),
                    "probabilidad_empate": round(p.probabilidad_empate, 6),
                    "probabilidad_visitante": round(p.probabilidad_visitante, 6),
                    "prediction": p.prediction,
                    "predicted_at": ahora,
                }
                for p in predictions
            ],
            columns=COLUMNAS,
        )
        actuales = self.get()
        if not actuales.empty:
            antiguas = actuales.set_index(CLAVE)
            nuevas = nuevas.set_index(CLAVE)
            # Las columnas de goles sobreviven a una reescritura del 1X2.
            extra = [c for c in COLUMNAS_GOLES if c in antiguas.columns]
            if extra:
                nuevas[extra] = antiguas[extra].reindex(nuevas.index)
            comunes = nuevas.index.intersection(antiguas.index)
            jugadas = comunes[comunes.get_level_values("fecha") < self.hoy().isoformat()]
            iguales = comunes[
                (antiguas.loc[comunes, PROBS].round(6) == nuevas.loc[comunes, PROBS].round(6)).all(axis=1).to_numpy()
            ]
            nuevas = nuevas.drop(jugadas.union(iguales)).reset_index()
            actuales = antiguas.drop(nuevas.set_index(CLAVE).index.intersection(antiguas.index)).reset_index()
        df = pd.concat([actuales, nuevas], ignore_index=True).sort_values(CLAVE)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(self.path, index=False, encoding="utf-8-sig")
        return self.path

    def save_goals(self, predictions: Sequence[GoalsPrediction]) -> Path:
        nuevas = pd.DataFrame(
            [
                {
                    "fecha": p.fecha.isoformat(),
                    "local": p.local,
                    "visitante": p.visitante,
                    "goles_esperados_local": round(p.goles_esperados_local, 4),
                    "goles_esperados_visitante": round(p.goles_esperados_visitante, 4),
                    "probabilidad_mas_2_5": round(p.total_mas[str(LINEA_GOLES)], 6),
                    "prediction_goles": PREDICCION_MAS
                    if p.total_mas[str(LINEA_GOLES)] >= 0.5
                    else PREDICCION_MENOS,
                }
                for p in predictions
            ],
            columns=[*CLAVE, *COLUMNAS_GOLES],
        )
        if nuevas.empty or not self.exists():
            return self.path
        df = self.get().set_index(CLAVE)
        nuevas = nuevas.set_index(CLAVE)
        comunes = nuevas.index.intersection(df.index)
        futuras = comunes[comunes.get_level_values("fecha") >= self.hoy().isoformat()]
        if futuras.empty:
            return self.path
        for columna in COLUMNAS_GOLES:
            if columna not in df.columns:
                df[columna] = pd.NA
        df.loc[futuras, COLUMNAS_GOLES] = nuevas.loc[futuras, COLUMNAS_GOLES]
        df.reset_index().sort_values(CLAVE).to_csv(self.path, index=False, encoding="utf-8-sig")
        return self.path
