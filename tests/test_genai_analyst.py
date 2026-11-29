from datetime import date

from football_project.genai.football_analyst import FootballAnalyst
from football_project.genai.providers.mock import MockProvider
from football_project.ml_1x2.contracts.contracts import MatchPrediction, MatchRequest


def test_analyst_init_default_llm():
    analyst = FootballAnalyst()
    assert analyst.llm is not None


def test_analyst_analyze_match():
    provider = MockProvider(response="Análisis del partido")
    analyst = FootballAnalyst(llm=__import__("football_project.genai.client", fromlist=["LLMClient"]).LLMClient(provider=provider))
    match_data = MatchRequest(elo_local_pre=1600.0, elo_visitante_pre=1500.0)
    prediction = MatchPrediction(
        local="A",
        visitante="B",
        fecha=date(2024, 8, 1),
        probabilidad_local=0.5,
        probabilidad_empate=0.3,
        probabilidad_visitante=0.2,
        prediction="H",
    )
    result = analyst.analyze_match(match_data, prediction)
    assert "Análisis del partido" in result
    assert provider.last_messages is not None


def test_analyst_analyze_match_bets():
    provider = MockProvider(response="Estrategia de apuesta")
    analyst = FootballAnalyst(llm=__import__("football_project.genai.client", fromlist=["LLMClient"]).LLMClient(provider=provider))
    prediction = MatchPrediction(
        local="A",
        visitante="B",
        fecha=date(2024, 8, 1),
        probabilidad_local=0.5,
        probabilidad_empate=0.3,
        probabilidad_visitante=0.2,
        prediction="H",
    )
    result = analyst.analyze_match_bets(prediction)
    assert "Estrategia de apuesta" in result


def test_analyst_answer_question_match():
    provider = MockProvider(response="Respuesta a la pregunta")
    analyst = FootballAnalyst(llm=__import__("football_project.genai.client", fromlist=["LLMClient"]).LLMClient(provider=provider))
    match_data = MatchRequest(elo_local_pre=1600.0)
    prediction = MatchPrediction(
        local="A",
        visitante="B",
        fecha=date(2024, 8, 1),
        probabilidad_local=0.5,
        probabilidad_empate=0.3,
        probabilidad_visitante=0.2,
        prediction="H",
    )
    result = analyst.answer_question_match(match_data, prediction, "¿Quién gana?")
    assert "Respuesta a la pregunta" in result


def test_analyst_llm_none_creates_default():
    analyst = FootballAnalyst(llm=None)
    assert analyst.llm is not None

