import pandas as pd
import json
from pathlib import Path

import joblib
from sklearn.linear_model import LogisticRegression

from football_project.ml_1x2.predictor import Predictor
from football_project.ml_1x2.predictors.match_predictor import MatchPredictor


def test_predictor_wraps_match_predictor(tmp_path):
    model = LogisticRegression(random_state=42).fit(
        [[0], [1], [2], [3]], ["A", "A", "H", "H"]
    )
    joblib.dump(model, tmp_path / "model.joblib")
    (tmp_path / "manifest.json").write_text(
        json.dumps({"feature_columns": ["elo_local_pre"], "class_labels": ["A", "H"]}),
        encoding="utf-8",
    )

    predictor = Predictor(tmp_path / "model.joblib", tmp_path / "manifest.json")
    assert isinstance(predictor.predictor, MatchPredictor)
    assert predictor.manifest["feature_columns"] == ["elo_local_pre"]



def test_predictor_usa_modelo_sin_cuotas_si_faltan_cuotas(tmp_path):
    def guardar(carpeta, columnas, clase):
        carpeta.mkdir(exist_ok=True)
        modelo = LogisticRegression().fit([[0] * len(columnas), [1] * len(columnas)], ["A", "H"])
        joblib.dump(modelo, carpeta / "model.joblib")
        (carpeta / "manifest.json").write_text(
            json.dumps({"feature_columns": columnas, "class_labels": ["A", "H"]}),
            encoding="utf-8",
        )

    guardar(tmp_path, ["elo_local_pre", "prob_local_mercado", "prob_empate_mercado", "prob_visitante_mercado"], "con")
    guardar(tmp_path / "sin_cuotas", ["elo_local_pre"], "sin")
    predictor = Predictor(tmp_path / "model.joblib", tmp_path / "manifest.json")
    assert predictor.sin_cuotas is not None

    fila = {"elo_local_pre": 1, "equipo_local": "A", "equipo_visitante": "B", "fecha_partido": "2024-08-01"}
    assert predictor.modelo(fila) is predictor.sin_cuotas
    con = {**fila, "prob_local_mercado": 0.5, "prob_empate_mercado": 0.3, "prob_visitante_mercado": 0.2}
    assert predictor.modelo(con) is predictor.predictor
    assert predictor.predict(pd.Series(con)).prediction in {"A", "H"}
    assert predictor.predict(pd.Series(fila)).prediction in {"A", "H"}
