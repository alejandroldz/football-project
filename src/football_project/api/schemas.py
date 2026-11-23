from datetime import date
from typing import Any

from pydantic import BaseModel

from football_project.ml.contracts.contracts import MatchPrediction, MatchRequest


class PredictIn(BaseModel):
    """Entrada de predicción: identidad del partido + features del modelo."""

    local: str
    visitante: str
    fecha: date
    features: MatchRequest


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
