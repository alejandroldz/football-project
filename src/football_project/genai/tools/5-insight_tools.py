from __future__ import annotations

from typing import Any

from football_project.genai.tools.goals_tools import GoalsTools
from football_project.genai.tools.prediction_tools import PredictionTools


class InsightTools:
    """1X2 y goles del mismo partido en una sola llamada, para razonar con ambos a la vez."""

    def __init__(self, prediction_tools: PredictionTools, goals_tools: GoalsTools):
        self.prediction_tools = prediction_tools
        self.goals_tools = goals_tools

    def predict_match_full(
        self, local: str, visitante: str, fecha: str | None = None
    ) -> dict[str, Any]:
        return {
            "1x2": self.prediction_tools.predict_match(local, visitante, fecha),
            "goles": self.goals_tools.predict_goals(local, visitante, fecha),
        }


INSIGHT_TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "predict_match_full",
            "description": (
                "Predicción completa de un próximo partido en una sola llamada: "
                "1X2 y goles (goles esperados, más/menos y marcadores probables). "
                "Úsala al analizar un partido para razonar con ambas cosas a la vez."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "local": {"type": "string"},
                    "visitante": {"type": "string"},
                    "fecha": {"type": "string"},
                },
                "required": ["local", "visitante"],
            },
        },
    },
]
