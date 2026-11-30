from types import SimpleNamespace

import pandas as pd

from football_project.genai.agent import FootballAgent
from football_project.genai.providers.mock import MockProvider
from football_project.genai.tools.goals_tools import GoalsTools
from football_project.genai.tools.insight_tools import InsightTools
from football_project.genai.tools.prediction_tools import PredictionTools


class FakePrediction1x2:
    def __init__(self, row):
        self.local = row["equipo_local"]
        self.visitante = row["equipo_visitante"]
        self.fecha = row["fecha_partido"]
        self.probabilidad_local = 0.6
        self.probabilidad_empate = 0.25
        self.probabilidad_visitante = 0.15
        self.prediction = "H"
        self.manifest = {"feature_columns": []}


class FakePredictor1x2:
    manifest = {"feature_columns": []}

    def predict(self, row):
        return FakePrediction1x2(row)


class FakePredictionGoles:
    def model_dump(self, mode="python"):
        return {"total_mas": {"2.5": 0.4}, "goles_esperados_local": 1.1}


class FakePredictorGoles:
    def predict(self, row):
        return FakePredictionGoles()


class FakeRepo:
    def get(self, limite=None):
        return pd.DataFrame(
            {
                "equipo_local": ["Celta"],
                "equipo_visitante": ["Villarreal"],
                "fecha_partido": ["2026-12-01"],
            }
        )


def insight():
    repo = FakeRepo()
    return InsightTools(
        PredictionTools(FakePredictor1x2(), repo), GoalsTools(FakePredictorGoles(), repo)
    )


def test_predict_match_full_devuelve_1x2_y_goles():
    res = insight().predict_match_full("celta", "villarreal")
    assert res["1x2"]["prediction"] == "H"
    assert res["1x2"]["probabilidad_local"] == 0.6
    assert res["goles"]["total_mas"]["2.5"] == 0.4


def test_predict_match_full_propaga_el_error_del_partido_desconocido():
    res = insight().predict_match_full("nadie", "nadie")
    assert "error" in res["1x2"]
    assert "error" in res["goles"]


def _agent(goals=True):
    repo = FakeRepo()
    return FootballAgent(
        provider=MockProvider(),
        predictor=FakePredictor1x2(),
        next_repository=repo,
        goals_predictor=FakePredictorGoles() if goals else None,
    )


def test_agente_registra_la_tool_combinada_solo_con_modelo_de_goles():
    agent = _agent()
    assert agent.insight_tools is not None
    assert "predict_match_full" in agent.tool_functions
    assert any(
        d["function"]["name"] == "predict_match_full" for d in agent.tool_definitions
    )
    sin_goles = _agent(goals=False)
    assert sin_goles.insight_tools is None
    assert "predict_match_full" not in sin_goles.tool_functions
    assert not any(
        d["function"]["name"] == "predict_match_full" for d in sin_goles.tool_definitions
    )


def test_agente_usa_la_tool_combinada_en_una_conversacion():
    mock = MockProvider(
        responses=[
            {
                "content": None,
                "tool_calls": [
                    {
                        "id": "1",
                        "name": "predict_match_full",
                        "arguments": {"local": "Celta", "visitante": "Villarreal"},
                    }
                ],
            },
            "Favorito claro pero partido de pocos goles.",
        ]
    )
    agent = _agent()
    agent.llm = agent.llm.__class__(provider=mock)
    out = agent.chat("¿Qué esperas del Celta - Villarreal?")
    assert "pocos goles" in out
    tool_msgs = [m for m in agent.history if m["role"] == "tool"]
    assert tool_msgs and "1x2" in tool_msgs[0]["content"]
