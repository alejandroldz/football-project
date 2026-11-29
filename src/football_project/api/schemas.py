from datetime import date
from typing import Any

from pydantic import BaseModel

from football_project.ml_1x2.contracts.contracts import MatchPrediction, MatchRequest
from football_project.ml_goals.contracts.contracts import GoalsRequest


class PredictIn(BaseModel):
    """Entrada de predicción: identidad del partido + features del modelo."""

    local: str
    visitante: str
    fecha: date
    features: MatchRequest


class GoalsPredictIn(BaseModel):
    """Entrada de predicción de goles: identidad del partido + features del modelo."""

    local: str
    visitante: str
    fecha: date
    features: GoalsRequest


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatIn(BaseModel):
    messages: list[ChatMessage]


class ChatOut(BaseModel):
    response: str


class AnalyzeBetsIn(BaseModel):
    prediction: dict[str, Any]


class AnalyzeQuestionIn(BaseModel):
    match_data: dict[str, Any]
    prediction: dict[str, Any]
    question: str
