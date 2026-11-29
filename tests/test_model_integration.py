import json
from datetime import date

import joblib
import pandas as pd
from sklearn.linear_model import LogisticRegression

from football_project.ml_1x2.predictors.match_predictor import MatchPredictor


def test_model_bundle_loads_and_infers(tmp_path):
    model = LogisticRegression(random_state=42).fit(
        [[0], [1], [2], [3]], ["A", "A", "H", "H"]
    )
    joblib.dump(model, tmp_path / "model.joblib")
    (tmp_path / "manifest.json").write_text(
        json.dumps(
            {
                "feature_columns": ["elo_local_pre"],
                "class_labels": ["A", "H"],
            }
        ),
        encoding="utf-8",
    )

    predictor = MatchPredictor(
        tmp_path / "model.joblib", tmp_path / "manifest.json"
    )
    prediction = predictor.predict(
        pd.Series({
            "elo_local_pre": 2,
            "equipo_local": "A",
            "equipo_visitante": "B",
            "fecha_partido": "2024-08-01",
        })
    )

    assert prediction.prediction in {"A", "H"}
    assert prediction.fecha == date(2024, 8, 1)
