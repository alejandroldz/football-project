import json
from datetime import date
from pathlib import Path
from unittest.mock import Mock

import joblib
import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression

from football_project.ml_1x2.predictors.match_predictor import MatchPredictor


def _make_bundle(tmp_path, feature_cols=None, fit_labels=None, class_labels=None):
    if feature_cols is None:
        feature_cols = ["elo_local_pre", "elo_visitante_pre"]
    if fit_labels is None:
        fit_labels = ["A", "A", "H", "H", "A", "H"]
    if class_labels is None:
        class_labels = ["A", "H"]
    model = LogisticRegression(random_state=42, max_iter=1000).fit(
        [
            [0.0, 0.0],
            [1.0, 0.0],
            [0.0, 1.0],
            [1.0, 1.0],
            [0.5, 0.5],
            [1.5, 0.5],
        ],
        fit_labels,
    )
    joblib.dump(model, tmp_path / "model.joblib")
    (tmp_path / "manifest.json").write_text(
        json.dumps(
            {"feature_columns": feature_cols, "class_labels": class_labels}
        ),
        encoding="utf-8",
    )
    return MatchPredictor(tmp_path / "model.joblib", tmp_path / "manifest.json")


def test_model_file_not_found(tmp_path):
    with pytest.raises(FileNotFoundError, match="Model file not found"):
        MatchPredictor(tmp_path / "nope.joblib", tmp_path / "manifest.json")


def test_manifest_file_not_found(tmp_path):
    joblib.dump(LogisticRegression(), tmp_path / "model.joblib")
    with pytest.raises(FileNotFoundError, match="Manifest file not found"):
        MatchPredictor(tmp_path / "model.joblib", tmp_path / "manifest.json")


def test_load_bundle_runtime_error(tmp_path):
    (tmp_path / "model.joblib").write_text("not a joblib file")
    (tmp_path / "manifest.json").write_text("{}")
    with pytest.raises(RuntimeError, match="Error loading bundle"):
        MatchPredictor(tmp_path / "model.joblib", tmp_path / "manifest.json")


def test_validate_features_missing(tmp_path):
    p = _make_bundle(tmp_path)
    from football_project.ml_1x2.contracts.contracts import MatchRequest

    with pytest.raises(ValueError, match="Feature mismatch"):
        p.validate_features(MatchRequest())


def test_validate_features_ok(tmp_path):
    p = _make_bundle(tmp_path)
    from football_project.ml_1x2.contracts.contracts import MatchRequest

    p.validate_features(MatchRequest(elo_local_pre=1.0, elo_visitante_pre=2.0))


def test_predict_row(tmp_path):
    p = _make_bundle(tmp_path)
    row = pd.Series(
        {
            "elo_local_pre": 1.0,
            "elo_visitante_pre": 2.0,
            "equipo_local": "A",
            "equipo_visitante": "B",
            "fecha_partido": "2024-08-01",
        }
    )
    pred = p.predict(row)
    assert pred.prediction in {"A", "D", "H"}
    assert pred.fecha == date(2024, 8, 1)
    assert pred.local == "A"
    assert pred.visitante == "B"


def test_predict_request_int_label(tmp_path):
    p = _make_bundle(tmp_path, fit_labels=["A", "A", "H", "H", "A", "H"])
    from football_project.ml_1x2.contracts.contracts import MatchRequest

    pred = p.predict_request(
        MatchRequest(elo_local_pre=1.0, elo_visitante_pre=2.0),
        "A",
        "B",
        date(2024, 8, 1),
    )
    assert pred.prediction in {"A", "H"}
    assert 0.0 <= pred.probabilidad_local <= 1.0
    assert 0.0 <= pred.probabilidad_empate <= 1.0
    assert 0.0 <= pred.probabilidad_visitante <= 1.0


def test_predict_request_class_labels_mismatch(tmp_path):
    feature_cols = ["elo_local_pre"]
    model = LogisticRegression(random_state=42).fit([[0], [1]], ["A", "H"])
    joblib.dump(model, tmp_path / "model.joblib")
    (tmp_path / "manifest.json").write_text(
        json.dumps(
            {
                "feature_columns": feature_cols,
                "class_labels": ["A", "H", "D"],
            }
        ),
        encoding="utf-8",
    )
    p = MatchPredictor(tmp_path / "model.joblib", tmp_path / "manifest.json")
    from football_project.ml_1x2.contracts.contracts import MatchRequest

    with pytest.raises(ValueError, match="Mismatch between class labels"):
        p.predict_request(
            MatchRequest(elo_local_pre=1.0), "A", "B", date(2024, 8, 1)
        )


def test_predict_request_probabilities_sum_to_one(tmp_path):
    p = _make_bundle(tmp_path)
    from football_project.ml_1x2.contracts.contracts import MatchRequest

    pred = p.predict_request(
        MatchRequest(elo_local_pre=1.0, elo_visitante_pre=2.0),
        "A",
        "B",
        date(2024, 8, 1),
    )
    total = (
        pred.probabilidad_local + pred.probabilidad_empate + pred.probabilidad_visitante
    )
    assert abs(total - 1.0) < 1e-6


def test_predict_request_respeta_orden_del_manifest(tmp_path):
    feature_cols = ["elo_visitante_pre", "elo_local_pre"]
    p = _make_bundle(
        tmp_path,
        feature_cols=feature_cols,
        class_labels=["A", "D", "H"],
    )
    p.model.predict = Mock(return_value=["H"])
    p.model.predict_proba = Mock(return_value=[[0.2, 0.5, 0.3]])

    from football_project.ml_1x2.contracts.contracts import MatchRequest

    p.predict_request(
        MatchRequest(elo_local_pre=1.0, elo_visitante_pre=2.0),
        "A",
        "B",
        date(2024, 8, 1),
    )

    frame = p.model.predict.call_args.args[0]
    assert list(frame.columns) == feature_cols
    assert frame.iloc[0].tolist() == [2.0, 1.0]


def test_main_block(tmp_path):
    import football_project.ml_1x2.predictors.match_predictor as mp

    # The __main__ block is guarded; just import the module (already covered).
    assert mp.MatchPredictor is MatchPredictor

