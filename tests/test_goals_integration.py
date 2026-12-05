"""API, CLI, pipeline y ventana del modelo de goles."""
import sys
from types import SimpleNamespace
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from football_project.api import deps
from football_project.api.app import create_app
from football_project.ml_goals.contracts.contracts import GoalsPrediction
from football_project.ml_goals.trainers.goals_trainer import FEATURES


class FakeGoals:
    def __init__(self, prediccion):
        self.prediccion = prediccion
        self.feature_columns = FEATURES

    def predict_request(self, features, local, visitante, fecha):
        if features.elo_diferencia_ajustada_pre == -1:
            raise ValueError("bad")
        return self.prediccion(local, visitante)


class FakeNext:
    def __init__(self, elo=(0.5,)):
        self.elo = list(elo)

    def get(self, limite=None):
        n = len(self.elo)
        return pd.DataFrame({"equipo_local": ["A"] * n, "equipo_visitante": ["B"] * n,
                             "fecha_partido": ["2025-01-01"] * n, "elo_diferencia_ajustada_pre": self.elo})


class MissingNext:
    def get(self, limite=None):
        raise FileNotFoundError("sin próximos partidos")


@pytest.fixture
def client(prediccion_goles):
    app = create_app()
    app.dependency_overrides[deps.get_goals_predictor] = lambda: FakeGoals(prediccion_goles)
    app.dependency_overrides[deps.get_next_matches_repository] = lambda: FakeNext()
    app.dependency_overrides[deps.get_predictor] = lambda: None
    return TestClient(app)


def test_predict_goals_endpoint(client):
    body = {"local": "A", "visitante": "B", "fecha": "2025-01-01", "features": {"elo_diferencia_ajustada_pre": 0.2}}
    r = client.post("/predict/goals", json=body)
    assert r.status_code == 200 and r.json()["marcadores_probables"]["1-1"] == 0.12
    body["features"]["elo_diferencia_ajustada_pre"] = -1
    assert client.post("/predict/goals", json=body).status_code == 400
    body["features"] = {"desconocida": 1}
    assert client.post("/predict/goals", json=body).status_code == 422


def test_next_matches_goals_endpoint(client):
    r = client.post("/next-matches/goals")
    assert r.status_code == 200 and r.json()[0]["marcadores_probables"]["1-1"] == 0.12


def test_next_matches_goals_skips_bad_rows_and_handles_missing_file(prediccion_goles):
    app = create_app()
    app.dependency_overrides[deps.get_goals_predictor] = lambda: FakeGoals(prediccion_goles)
    app.dependency_overrides[deps.get_predictor] = lambda: None
    app.dependency_overrides[deps.get_next_matches_repository] = lambda: FakeNext(elo=(0.5, -1, 0.1))
    assert len(TestClient(app).post("/next-matches/goals").json()) == 2
    app.dependency_overrides[deps.get_next_matches_repository] = lambda: MissingNext()
    assert TestClient(app).post("/next-matches/goals").status_code == 404


def test_goals_endpoints_return_503_without_model(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    deps.get_goals_predictor.cache_clear()
    app = create_app()
    app.dependency_overrides[deps.get_predictor] = lambda: None
    r = TestClient(app).post("/next-matches/goals")
    assert r.status_code == 503


def test_goals_predictor_is_cached_and_reloaded_on_retrain(tmp_path, monkeypatch, partidos_goles):
    from football_project.ml_goals.trainer import Trainer
    from football_project.repositories.factory import create_model_repository

    monkeypatch.chdir(tmp_path)
    deps.get_goals_predictor.cache_clear()
    repo = create_model_repository('goals')
    trainer = Trainer(name="goles", version="1")
    repo_data = partidos_goles
    trainer.save_bundle(trainer.train(repo_data), repo)
    primero = deps.get_goals_predictor()
    assert deps.get_goals_predictor() is primero
    trainer.save_bundle(trainer.train(repo_data.iloc[:300]), repo)
    assert deps.get_goals_predictor() is not primero
    deps.get_goals_predictor.cache_clear()


def test_train_cli(monkeypatch, tmp_path):
    from football_project.ml_goals import train

    guardado = {}

    class FakeTrainer:
        def __init__(self, name, version, con_cuotas):
            guardado["con_cuotas"] = con_cuotas

        def train_from_repository(self, repository, **kw):
            return {"metrics": {}, "baseline": {}}

        def save_bundle(self, results, repository):
            guardado["repo"] = repository

    monkeypatch.setattr(train, "Trainer", FakeTrainer)
    monkeypatch.setattr(train, "create_repository", lambda path=None: object())
    monkeypatch.setattr(train, "create_model_repository", lambda modelo: modelo)
    monkeypatch.setattr(sys, "argv", ["train", "--sin_cuotas"])
    train.run()
    assert guardado["con_cuotas"] is False and guardado["repo"] == "goals/sin_cuotas"


def test_predict_cli(monkeypatch, prediccion_goles):
    from football_project.ml_goals import predict

    class FakePredictor:
        def predict(self, row):
            return prediccion_goles()

    class FakeRepo:
        def get(self, limite=None):
            return pd.DataFrame({"a": [1]})

    monkeypatch.setattr(predict, "cargar_predictor", lambda modelos: FakePredictor())
    monkeypatch.setattr(predict, "create_datos", lambda: SimpleNamespace(proximos=FakeRepo(), modelos=None))
    monkeypatch.setattr(sys, "argv", ["predict", "--limit", "1"])
    predict.run()


def test_frontend_goals_page_renders(frontend_page, prediccion_goles):
    datos = [
        prediccion_goles("barcelona", "espanyol").model_dump(mode="json"),
        prediccion_goles("real madrid", "getafe").model_dump(mode="json"),
    ]
    at = frontend_page("goles", {
        "/next-matches/goals": (datos, None),
        "/next-matches/summary": ({"partidos": []}, None),
    })
    assert not at.exception
    selector = at.selectbox(key="goles_match_select")
    assert len(selector.options) == 2
    assert at.get("echarts_chart")

    anterior = at.query_params["partido"]
    selector.select_index(1).run()
    assert not at.exception
    assert at.query_params["partido"] != anterior
    assert at.pills(key="goles_match_pills").value == at.selectbox(key="goles_match_select").value


@pytest.mark.parametrize(("respuesta", "alerta", "texto"), [
    (([], None), "info", "No hay próximos partidos"),
    ((None, "503"), "warning", "aún no está disponible"),
])
def test_frontend_goals_page_states(frontend_page, respuesta, alerta, texto):
    at = frontend_page("goles", {"/next-matches/goals": respuesta})
    assert not at.exception
    assert any(texto in mensaje.value for mensaje in at.get(alerta))


def test_frontend_only_talks_to_the_api():
    """El frontend no lee ficheros de datos ni importa el paquete del backend."""
    root = Path(__file__).resolve().parents[1] / "frontend"
    for f in root.rglob("*.py"):
        text = f.read_text()
        assert "football_project" not in text, f.name
        assert "read_csv" not in text and "joblib" not in text, f.name
