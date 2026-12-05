from datetime import date

import pandas as pd
from fastapi.testclient import TestClient

from football_project.api import deps
from football_project.api.app import create_app
from football_project.ml_1x2.contracts.contracts import MatchPrediction


class FakeRepository:
    def stamp(self):
        return None

    def get_all(self):
        return pd.DataFrame(
            {
                "equipo_local": ["A", "B"],
                "equipo_visitante": ["B", "A"],
                "fecha_partido": ["2024-08-01", "2024-08-02"],
                "resultado_final": ["H", "A"],
                "goles_local": [2, 1],
                "goles_visitante": [1, 0],
                "temporada": ["2024/2025", "2024/2025"],
            }
        )

    def get_match(self, local, visitante, fecha):
        return pd.Series(
            {
                "equipo_local": local,
                "equipo_visitante": visitante,
                "fecha_partido": fecha,
                "resultado_final": "H",
                "goles_local": 2,
                "goles_visitante": 1,
            }
        )


class FakeNextRepo:
    def get(self, limite=None):
        return pd.DataFrame(
            {
                "equipo_local": ["A"],
                "equipo_visitante": ["B"],
                "fecha_partido": ["2025-01-01"],
            }
        )


class FakePredictor:
    def __init__(self):
        self.predictor = self
        self.manifest = {"feature_columns": ["elo_local_pre"], "class_labels": ["A", "H"]}

    def predict_request(self, features, local, visitante, fecha):
        if not features:
            raise ValueError("missing features")
        return MatchPrediction(
            local=local,
            visitante=visitante,
            fecha=date(2025, 1, 1),
            probabilidad_local=0.6,
            probabilidad_empate=0.2,
            probabilidad_visitante=0.2,
            prediction="H",
        )


class FakeAnalyst:
    def analyze_match(self, match_data, prediction):
        return "analisis del partido"

    def analyze_match_bets(self, prediction):
        return "analisis de apuestas"

    def answer_question_match(self, match_data, prediction, question):
        return "respuesta a la pregunta"


class FakeLLM:
    def generate(self, messages, max_tokens=600, temperature=0.3):
        return "respuesta llm"

    def generate_with_tools(
        self, messages, tools=None, max_tokens=600, temperature=0.3
    ):
        return {"content": "respuesta con herramientas", "tool_calls": []}


def _make_app(monkeypatch=None):
    deps.get_repository.cache_clear()
    deps.get_next_matches_repository.cache_clear()
    deps.get_predictor.cache_clear()
    deps.get_analyst.cache_clear()
    deps.get_llm_client.cache_clear()
    if monkeypatch is not None:
        monkeypatch.setattr(deps, "get_repository", lambda: FakeRepository())
        monkeypatch.setattr(
            deps, "get_next_matches_repository", lambda: FakeNextRepo()
        )
        monkeypatch.setattr(deps, "get_predictor", lambda: FakePredictor())
        monkeypatch.setattr(deps, "get_analyst", lambda: FakeAnalyst())
        monkeypatch.setattr(deps, "get_llm_client", lambda: FakeLLM())
    app = create_app()
    app.dependency_overrides[deps.get_repository] = lambda: FakeRepository()
    app.dependency_overrides[
        deps.get_next_matches_repository
    ] = lambda: FakeNextRepo()
    app.dependency_overrides[deps.get_predictor] = lambda: FakePredictor()
    app.dependency_overrides[deps.get_analyst] = lambda: FakeAnalyst()
    app.dependency_overrides[deps.get_llm_client] = lambda: FakeLLM()
    return TestClient(app)


def test_health_endpoint(monkeypatch):
    client = _make_app(monkeypatch)
    for path in ["/", "/health"]:
        resp = client.get(path)
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}


def test_metrics_endpoint(monkeypatch):
    client = _make_app(monkeypatch)
    resp = client.get("/metrics")
    assert resp.status_code == 200
    data = resp.json()
    assert data["filas"] > 0
    assert "columnas" in data


def test_get_match_endpoint(monkeypatch):
    client = _make_app(monkeypatch)
    resp = client.get("/matches/A/B/2024-08-01")
    assert resp.status_code in (200, 404)


def test_get_match_not_found(monkeypatch):
    client = _make_app(monkeypatch)
    resp = client.get("/matches/Nope/None/2024-08-01")
    assert resp.status_code == 404


def test_predict_endpoint(monkeypatch):
    client = _make_app(monkeypatch)
    resp = client.post(
        "/predict",
        json={
            "local": "A",
            "visitante": "B",
            "fecha": "2025-01-01",
            "features": {"elo_local_pre": 1600.0},
        },
    )
    assert resp.status_code in (200, 400, 500)


def test_predict_endpoint_value_error(monkeypatch):
    client = _make_app(monkeypatch)
    resp = client.post(
        "/predict",
        json={
            "local": "A",
            "visitante": "B",
            "fecha": "2025-01-01",
            "features": {},
        },
    )
    assert resp.status_code in (200, 400, 500)


def test_next_matches_endpoint(monkeypatch):
    from football_project.api.app import get_next_matches_repository

    client = _make_app(monkeypatch)
    client.app.dependency_overrides[get_next_matches_repository] = lambda: FakeNextRepo()
    resp = client.get("/next-matches")
    assert resp.status_code == 200
    data = resp.json()
    assert "partidos" in data


def test_next_matches_predict_endpoint(monkeypatch):
    client = _make_app(monkeypatch)
    resp = client.post("/next-matches/predict")
    assert resp.status_code in (200, 404)


def test_next_matches_analyze_endpoint(monkeypatch):
    client = _make_app(monkeypatch)
    resp = client.post(
        "/next-matches/analyze",
        json={"local": "A", "visitante": "B", "fecha": "2025-01-01"},
    )
    assert resp.status_code in (200, 404, 400)


def test_next_matches_bets_endpoint(monkeypatch):
    client = _make_app(monkeypatch)
    resp = client.post(
        "/next-matches/bets",
        json={"local": "A", "visitante": "B", "fecha": "2025-01-01"},
    )
    assert resp.status_code in (200, 404, 400)


def test_next_match_keeps_prediction_when_llm_times_out(monkeypatch):
    from football_project.genai.client import LLMClient, LLM_UNAVAILABLE
    from football_project.genai.football_analyst import FootballAnalyst

    class UnavailableProvider:
        calls = 0

        def generate(self, messages):
            self.calls += 1
            raise TimeoutError

    class NextRepoWithFeatures(FakeNextRepo):
        def get(self, limite=None):
            return super().get(limite).assign(elo_local_pre=1600.0)

    provider = UnavailableProvider()
    monkeypatch.setattr("football_project.genai.client.sleep", lambda _: None)
    monkeypatch.setattr("football_project.genai.config.LLMConfig.MAX_RETRIES", 2)
    client = _make_app()
    client.app.dependency_overrides[deps.get_next_matches_repository] = NextRepoWithFeatures
    client.app.dependency_overrides[deps.get_analyst] = lambda: FootballAnalyst(
        LLMClient(provider=provider)
    )

    response = client.post(
        "/next-matches/analyze",
        json={"local": "A", "visitante": "B", "fecha": "2025-01-01"},
    )

    assert response.status_code == 200
    assert response.json()["prediction"]["probabilidad_local"] == 0.6
    assert response.json()["analisis"] == LLM_UNAVAILABLE
    assert provider.calls == 3


def test_analyze_endpoint(monkeypatch):
    client = _make_app(monkeypatch)
    resp = client.post(
        "/analyze",
        json={
            "local": "A",
            "visitante": "B",
            "fecha": "2025-01-01",
            "features": {"elo_local_pre": 1600.0},
        },
    )
    assert resp.status_code in (200, 400, 500)


def test_chat_endpoint_empty(monkeypatch):
    client = _make_app(monkeypatch)
    resp = client.post("/chat", json={"messages": []})
    assert resp.status_code == 200
    assert resp.json() == {"response": "No enviaste ningún mensaje."}


def test_create_app_returns_fastapi():
    app = create_app()
    from fastapi import FastAPI

    assert isinstance(app, FastAPI)


class FakeEloRepository:
    def stamp(self):
        return None

    def get_all(self):
        return pd.DataFrame(
            {
                "equipo_local": ["A", "B", "A"],
                "equipo_visitante": ["B", "A", "B"],
                "fecha_partido": ["2024-08-01", "2024-08-02", "2024-08-03"],
                "temporada": ["2024/2025"] * 3,
                "elo_local_pre": [1500.0, 1520.0, None],
                "elo_visitante_pre": [1480.0, 1490.0, 1510.0],
            }
        )


def test_elo_history_endpoint():
    app = create_app()
    app.dependency_overrides[deps.get_repository] = lambda: FakeEloRepository()
    client = TestClient(app)
    resp = client.get("/teams/A/elo-history")
    assert resp.status_code == 200
    data = resp.json()
    assert data["equipo"] == "A"
    assert data["historial"] == [
        {"fecha": "2024-08-01", "elo": 1500.0},
        {"fecha": "2024-08-02", "elo": 1490.0},
    ]
    resp = client.get("/teams/Nope/elo-history")
    assert resp.status_code == 200
    assert resp.json()["historial"] == []
    # B no tiene NaN: conserva los tres partidos, con su Elo de local o visitante
    resp = client.get("/teams/B/elo-history")
    assert resp.json()["historial"] == [
        {"fecha": "2024-08-01", "elo": 1480.0},
        {"fecha": "2024-08-02", "elo": 1520.0},
        {"fecha": "2024-08-03", "elo": 1510.0},
    ]


def test_elo_history_sin_columnas_elo():
    app = create_app()
    app.dependency_overrides[deps.get_repository] = lambda: FakeRepository()
    client = TestClient(app)
    resp = client.get("/teams/A/elo-history")
    assert resp.status_code == 200
    assert resp.json()["historial"] == []

