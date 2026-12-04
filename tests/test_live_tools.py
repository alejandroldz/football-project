import pandas as pd

from football_project.genai.agent import FootballAgent
from football_project.genai.providers.mock import MockProvider
from football_project.genai.tools.live_tools import LiveTools


class FakeHistory:
    def get(self, desde=None, hasta=None):
        return pd.DataFrame(
            {
                "fecha": ["2026-12-04"],
                "local": ["alaves"],
                "visitante": ["espanyol"],
                "probabilidad_local": [0.49],
                "probabilidad_empate": [0.31],
                "probabilidad_visitante": [0.20],
                "goles_esperados_local": [1.42],
                "goles_esperados_visitante": [0.95],
            }
        )


def test_estimacion_en_vivo_alaves_espanyol():
    r = LiveTools(FakeHistory()).estimar_partido_en_vivo(
        "Alavés", "Espanyol", 63, 1, 1, "1X", 10, 13.61
    )
    p = r["probabilidad_final_estimada"]
    assert abs(sum(p.values()) - 1) < 5e-3
    assert p["1"] > p["2"]
    assert abs(r["probabilidad_de_ganar_la_apuesta"] - (p["1"] + p["X"])) < 2e-3
    assert abs(r["valor_esperado_aguantar"] - r["probabilidad_de_ganar_la_apuesta"] * 13.61) < 0.05


def test_sin_prediccion_previa():
    r = LiveTools(FakeHistory()).estimar_partido_en_vivo("Betis", "Rayo", 10, 0, 0)
    assert "error" in r


def test_agente_registra_la_herramienta():
    agent = FootballAgent(provider=MockProvider(), history_repository=FakeHistory())
    assert "estimar_partido_en_vivo" in agent.tool_functions
