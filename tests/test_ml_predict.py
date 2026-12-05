from football_project.ml_1x2.predict import run


def test_predict_run(monkeypatch, tmp_path):
    called = {}

    class FakePredictor:
        def __init__(self, model_path, manifest_path):
            self.model_path = model_path
            self.manifest_path = manifest_path
            self.manifest = {"feature_columns": ["a"], "class_labels": ["A", "H"]}

        def predict(self, row, guardar=False):
            assert row["fecha_partido"] == "2035-01-01"
            called["guardar"] = guardar
            from football_project.ml_1x2.contracts.contracts import MatchPrediction
            from datetime import date

            return MatchPrediction(
                local="A",
                visitante="B",
                fecha=date(2025, 1, 1),
                probabilidad_local=0.6,
                probabilidad_empate=0.2,
                probabilidad_visitante=0.2,
                prediction="H",
            )

    class FakeRepo:
        def get(self, limite=None):
            import pandas as pd

            return pd.DataFrame(
                {
                    "a": [1.0, 2.0],
                    "equipo_local": ["A", "A"],
                    "equipo_visitante": ["B", "B"],
                    "fecha_partido": ["2035-01-01", "2020-01-01"],
                }
            )

    monkeypatch.setattr("football_project.ml_1x2.predict.Predictor", FakePredictor)
    monkeypatch.setattr(
        "football_project.ml_1x2.predict.create_datos",
        lambda: __import__("types").SimpleNamespace(proximos=FakeRepo()),
    )

    import sys

    monkeypatch.setattr(sys, "argv", ["predict", "--limit", "1"])
    run()
    assert called["guardar"] is False

    monkeypatch.setattr(sys, "argv", ["predict", "--limit", "1", "--guardar"])
    run()
    assert called["guardar"] is True

