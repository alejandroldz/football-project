from types import SimpleNamespace

import pandas as pd

from football_project.genai.agent import Agent
from football_project.genai.providers.mock import MockProvider
from football_project.genai.tools.goals_tools import GoalsTools


class FakePrediction:
    def __init__(self, local, visitante):
        self.datos = {
            "local": local,
            "visitante": visitante,
            "fecha": "2026-12-01",
            "total_mas": {"2.5": 0.55},
            "marcadores_probables": {"1-1": 0.12},
        }

    def model_dump(self, mode="python"):
        return self.datos


class FakePredictor:
    def predict(self, row):
        if row["equipo_local"] == "Roto":
            raise ValueError("faltan datos")
        return FakePrediction(row["equipo_local"], row["equipo_visitante"])


class FakeRepo:
    def get(self, limite=None):
        df = pd.DataFrame(
            {
                "equipo_local": ["Celta", "Roto", "Getafe"],
                "equipo_visitante": ["Villarreal", "Betis", "Celta"],
                "fecha_partido": ["2026-12-01", "2026-12-02", "2026-12-03"],
            }
        )
        return df.head(limite) if limite else df


def tools():
    return GoalsTools(FakePredictor(), FakeRepo())


def test_predict_goals_devuelve_la_prediccion_tal_cual():
    res = tools().predict_goals("celta", "villarreal")
    assert res["total_mas"]["2.5"] == 0.55
    assert res["marcadores_probables"] == {"1-1": 0.12}


def test_predict_goals_errores():
    assert "error" in tools().predict_goals("nadie", "nadie")
    assert tools().predict_goals("Roto", "Betis")["error"] == "faltan datos"


def test_list_next_matches_goals_salta_los_incompletos():
    res = tools().list_next_matches_goals(limit=3)
    assert res["count"] == 2


def test_agent_usa_tool_de_goles():
    mock = MockProvider(responses=[
        {"content": None, "tool_calls": [{"id": "1", "name": "predict_goals", "arguments": {"local": "Celta", "visitante": "Villarreal"}}]},
        "Más de 2.5: 55%.",
    ])
    agent = Agent(provider=mock, goals_predictor=FakePredictor(), next_repository=FakeRepo())
    assert "55%" in agent.chat("¿más de 2.5 en el Celta-Villarreal?")
    assert "1-1" in agent.history[2]["content"]
