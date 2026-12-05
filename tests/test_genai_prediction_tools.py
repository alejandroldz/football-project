from tests.fakes import model_repo
import json
from datetime import date
from pathlib import Path

import joblib
import pandas as pd
from sklearn.linear_model import LogisticRegression

from football_project.genai.tools.prediction_tools import PredictionTools
from football_project.ml_1x2.predictors.match_predictor import MatchPredictor


class FakeNextRepo:
    def __init__(self, df: pd.DataFrame):
        self._df = df

    def get(self, limite=None):
        df = self._df.copy()
        if limite is not None:
            df = df.head(int(limite))
        return df


def _make_predictor(tmp_path):
    model = LogisticRegression(random_state=42).fit(
        [[0], [1], [2], [3]], ["A", "A", "H", "H"]
    )
    joblib.dump(model, tmp_path / "model.joblib")
    (tmp_path / "manifest.json").write_text(
        json.dumps(
            {
                "name": "LogisticRegression",
                "version": "1.0",
                "model_type": "LogisticRegression",
                "feature_columns": ["elo_local_pre"],
                "class_labels": ["A", "H"],
                "metrics": {},
            }
        ),
        encoding="utf-8",
    )
    return MatchPredictor(model_repo(tmp_path, "."))


def test_get_model_metrics(tmp_path):
    predictor = _make_predictor(tmp_path)
    metrics = PredictionTools(predictor).get_model_metrics()
    assert metrics["name"] == "LogisticRegression"
    assert metrics["feature_columns_count"] == 1


def test_predict_match_found(tmp_path):
    predictor = _make_predictor(tmp_path)
    df = pd.DataFrame(
        {
            "equipo_local": ["real madrid", "barcelona"],
            "equipo_visitante": ["celta", "valencia"],
            "fecha_partido": pd.to_datetime(["2025-01-01", "2025-01-02"]),
            "elo_local_pre": [1600.0, 1550.0],
        }
    )
    repo = FakeNextRepo(df)
    tools = PredictionTools(predictor, repo)
    res = tools.predict_match("real madrid", "celta")
    assert res["reliable"] is True
    assert "probabilidad_local" in res
    assert res["local"] == "real madrid"


def test_predict_match_not_found(tmp_path):
    predictor = _make_predictor(tmp_path)
    df = pd.DataFrame(
        {
            "equipo_local": ["real madrid"],
            "equipo_visitante": ["celta"],
            "fecha_partido": pd.to_datetime(["2025-01-01"]),
            "elo_local_pre": [1600.0],
        }
    )
    repo = FakeNextRepo(df)
    tools = PredictionTools(predictor, repo)
    res = tools.predict_match("inexistente", "otro")
    assert "error" in res
    assert "available" in res


def test_predict_match_no_next_repo(tmp_path):
    predictor = _make_predictor(tmp_path)
    tools = PredictionTools(predictor, None)
    res = tools.predict_match("a", "b")
    assert "error" in res


def test_predict_match_missing_features(tmp_path):
    predictor = _make_predictor(tmp_path)
    df = pd.DataFrame(
        {
            "equipo_local": ["real madrid"],
            "equipo_visitante": ["celta"],
            "fecha_partido": pd.to_datetime(["2025-01-01"]),
        }
    )
    repo = FakeNextRepo(df)
    tools = PredictionTools(predictor, repo)
    res = tools.predict_match("real madrid", "celta")
    assert res["reliable"] is False
    assert "missing_features" in res


def test_predict_match_multiple_candidates(tmp_path):
    predictor = _make_predictor(tmp_path)
    df = pd.DataFrame(
        {
            "equipo_local": ["real madrid", "real madrid"],
            "equipo_visitante": ["celta", "celta"],
            "fecha_partido": pd.to_datetime(["2025-01-01", "2025-01-02"]),
            "elo_local_pre": [1600.0, 1600.0],
        }
    )
    repo = FakeNextRepo(df)
    tools = PredictionTools(predictor, repo)
    res = tools.predict_match("real madrid", "celta")
    assert res.get("multiple") is True


def test_evaluate_predictions(tmp_path):
    predictor = _make_predictor(tmp_path)
    df = pd.DataFrame(
        {
            "temporada": ["2024/2025", "2024/2025"],
            "fecha_partido": pd.to_datetime(["2024-08-01", "2024-08-02"]),
            "equipo_local": ["A", "A"],
            "equipo_visitante": ["B", "B"],
            "goles_local": [2, 0],
            "goles_visitante": [1, 0],
            "resultado_final": ["H", "D"],
            "elo_local_pre": [1600.0, 1600.0],
        }
    )

    class Repo:
        def get_all(self):
            return df

    res = PredictionTools(predictor).evaluate_predictions(Repo())
    assert res["evaluated"] == 2
    assert "accuracy" in res


def test_evaluate_predictions_no_repo(tmp_path):
    predictor = _make_predictor(tmp_path)
    try:
        PredictionTools(predictor).evaluate_predictions(None)
    except ValueError as exc:
        assert "requiere" in str(exc)


def test_list_next_matches(tmp_path):
    predictor = _make_predictor(tmp_path)
    df = pd.DataFrame(
        {
            "equipo_local": ["a", "b", "c"],
            "equipo_visitante": ["d", "e", "f"],
            "fecha_partido": pd.to_datetime(["2025-01-01", "2025-01-02", "2025-01-03"]),
        }
    )
    repo = FakeNextRepo(df)
    res = PredictionTools(predictor, repo).list_next_matches(limit=2)
    assert res["count"] == 3
    assert len(res["matches"]) == 2


def test_list_next_matches_no_repo(tmp_path):
    predictor = _make_predictor(tmp_path)
    res = PredictionTools(predictor, None).list_next_matches()
    assert "error" in res


def test_module_level_wrappers(tmp_path):
    predictor = _make_predictor(tmp_path)
    df = pd.DataFrame(
        {
            "equipo_local": ["a"],
            "equipo_visitante": ["b"],
            "fecha_partido": pd.to_datetime(["2025-01-01"]),
            "elo_local_pre": [1600.0],
        }
    )
    repo = FakeNextRepo(df)
    from football_project.genai.tools.prediction_tools import (
        get_model_metrics,
        predict_match,
        evaluate_predictions,
        list_next_matches,
    )

    class Repo:
        def get_all(self):
            return pd.DataFrame(
                {
                    "temporada": ["2024/2025"],
                    "fecha_partido": pd.to_datetime(["2024-08-01"]),
                    "equipo_local": ["A"],
                    "equipo_visitante": ["B"],
                    "goles_local": [2],
                    "goles_visitante": [1],
                    "resultado_final": ["H"],
                    "elo_local_pre": [1600.0],
                }
            )

    assert get_model_metrics(predictor)["feature_columns_count"] == 1
    assert predict_match(predictor, repo, "a", "b")["reliable"] is True
    assert evaluate_predictions(predictor, Repo())["evaluated"] == 1
    assert list_next_matches(predictor, repo)["count"] == 1


def test_predict_request_date_conversion(tmp_path):
    predictor = _make_predictor(tmp_path)
    row = pd.Series(
        {
            "equipo_local": "A",
            "equipo_visitante": "B",
            "fecha_partido": "2024-08-01",
            "elo_local_pre": 1600.0,
        }
    )
    pred = predictor.predict(row)
    assert pred.fecha == date(2024, 8, 1)
    assert pred.prediction in {"A", "H"}

