import pandas as pd

from football_project.genai.agent import Agent
from football_project.genai.providers.mock import MockProvider
from football_project.repositories.factory import create_repository
from football_project.ml_1x2.predictor import Predictor


def test_query_matches_filter():
    repo = create_repository()
    from football_project.genai.tools.data_tools import DataTools
    tools = DataTools(repo)
    res = tools.query_matches(equipo_local="real madrid", limit=5)
    assert res["rows"] >= 0
    assert len(res["data"]) <= 5


def test_team_stats():
    repo = create_repository()
    from football_project.genai.tools.data_tools import DataTools
    tools = DataTools(repo)
    stats = tools.get_team_stats("Real Madrid", last_n=10)
    assert stats["matches"] == 10
    assert stats["wins"] + stats["draws"] + stats["losses"] == 10


def test_compare_and_h2h():
    repo = create_repository()
    from football_project.genai.tools.data_tools import DataTools
    tools = DataTools(repo)
    cmp = tools.compare_teams("Real Madrid", "Barcelona", last_n=5)
    assert "team1" in cmp and "team2" in cmp
    h2h = tools.get_head_to_head("Real Madrid", "Barcelona", limit=3)
    assert h2h["matches"] <= 3


def test_modelos_cargan():
    for carpeta in ("models", "models/sin_cuotas"):
        Predictor(model_path=f"{carpeta}/model.joblib", manifest_path=f"{carpeta}/manifest.json")


def test_prediction_tool():
    pred = Predictor(model_path="models/model.joblib", manifest_path="models/manifest.json")
    manifest = pred.manifest
    fila = {c: 0.0 for c in manifest["feature_columns"]}
    fila.update({c: "V" for c in manifest.get("categorical_columns", [])})
    fila.update(equipo_local="a", equipo_visitante="b", fecha_partido="2026-01-01")

    class NextRepo:
        def get(self, limite=None):
            return pd.DataFrame([fila])

    from football_project.genai.tools.prediction_tools import PredictionTools
    res = PredictionTools(pred, NextRepo()).predict_match("a", "b")
    assert res["reliable"] is True
    assert "probabilidad_local" in res


def test_agent_tool_cycle():
    repo = create_repository()
    mock = MockProvider(responses=[
        {"content": None, "tool_calls": [{"id": "1", "name": "get_team_stats", "arguments": {"team": "Real Madrid", "last_n": 5}}]},
        "El Real Madrid ha ganado X partidos.",
    ])
    agent = Agent(provider=mock, repository=repo)
    out = agent.chat("stats madrid")
    assert "Real Madrid" in out
    assert len(agent.history) >= 3


def test_agent_history():
    mock = MockProvider(response="ok")
    agent = Agent(provider=mock, repository=None)
    agent.chat("hola")
    agent.chat("adios")
    assert len(agent.history) == 4


def test_agent_max_iterations():
    mock = MockProvider(responses=[
        {"content": None, "tool_calls": [{"id": "1", "name": "get_dataset_info", "arguments": {}}]},
    ] * 10)
    repo = create_repository()
    agent = Agent(provider=mock, repository=repo, max_iterations=2)
    out = agent.chat("info")
    assert "límite" in out or "No se pudo" in out
