import json
from pathlib import Path

import joblib
from sklearn.linear_model import LogisticRegression

from football_project.ml.predictor import Predictor
from football_project.ml.predictors.match_predictor import MatchPredictor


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
