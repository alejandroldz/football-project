from copy import deepcopy

import pytest

from football_project.genai.agent import Agent, FootballAgent
from football_project.genai.client import LLMClient
from football_project.genai.providers.mock import MockProvider


def test_agent_init_defaults():
    agent = FootballAgent(provider=MockProvider())
    assert isinstance(agent.llm, LLMClient)
    assert agent.repository is None
    assert agent.predictor is None
    assert agent.next_repository is None
    assert agent.max_iterations == 8
    assert agent.history == []
    assert agent.system_prompt is not None
    assert agent.data_tools is None
    assert agent.prediction_tools is None


def test_agent_init_with_repository_and_predictor(tmp_path, monkeypatch):
    from football_project.repositories.providers.csv_repository import CsvMatchRepository

    csv_path = tmp_path / "m.csv"
    csv_path.write_text(
        "equipo_local,equipo_visitante,fecha_partido,temporada,resultado_final,goles_local,goles_visitante\n"
        "A,B,2024-08-01,2024/2025,H,2,1\n",
        encoding="utf-8",
    )
    repo = CsvMatchRepository(csv_path)
    mock = MockProvider()
    agent = FootballAgent(provider=mock, repository=repo)
    assert agent.data_tools is not None
    assert agent.prediction_tools is None
    assert "get_dataset_info" in agent.tool_functions
    assert "query_matches" in agent.tool_functions


def test_agent_chat_no_tools_returns_content():
    mock = MockProvider(response="respuesta directa")
    agent = FootballAgent(provider=mock)
    out = agent.chat("hola")
    assert out == "respuesta directa"
    assert len(agent.history) == 2


def test_agent_chat_tool_cycle():
    mock = MockProvider(
        responses=[
            {"content": None, "tool_calls": [{"id": "1", "name": "get_dataset_info", "arguments": {}}]},
            "Aquí tienes la información del dataset.",
        ]
    )
    repo_obj = object()
    agent = FootballAgent(provider=mock, repository=repo_obj)
    out = agent.chat("dime info del dataset")
    assert "información del dataset" in out
    assert len(agent.history) >= 4


def test_agent_chat_unknown_tool_returns_error():
    mock = MockProvider(
        responses=[
            {"content": None, "tool_calls": [{"id": "1", "name": "heramienta_inexistente", "arguments": {}}]},
            "No pude usar esa herramienta.",
        ]
    )
    agent = FootballAgent(provider=mock)
    out = agent.chat("usa una herramienta inexistente")
    assert "herramienta no disponible" in out.lower() or "No pude" in out


def test_agent_max_iterations_fallback():
    mock = MockProvider(
        responses=[
            {"content": None, "tool_calls": [{"id": "1", "name": "get_dataset_info", "arguments": {}}]},
        ]
        * 10
    )
    agent = FootballAgent(provider=mock, repository=object(), max_iterations=2)
    out = agent.chat("info")
    assert "límite" in out or "No se pudo" in out


def test_agent_reset():
    mock = MockProvider(response="ok")
    agent = FootballAgent(provider=mock)
    agent.chat("hola")
    agent.chat("adios")
    assert len(agent.history) == 4
    agent.reset()
    assert agent.history == []


def test_agent_aliases():
    assert Agent is FootballAgent
    from football_project.genai.agent import ConversationalAgent, FootballAnalystAgent
    assert ConversationalAgent is FootballAgent
    assert FootballAnalystAgent is FootballAgent


def test_agent_build_tool_functions_empty():
    agent = FootballAgent(provider=MockProvider(), repository=None)
    assert agent.tool_functions == {}
    assert len(agent.tool_definitions) > 0


def test_agent_messages_structure():
    agent = FootballAgent(provider=MockProvider())
    msgs = agent._messages("usuario dice hola")
    assert msgs[0]["role"] == "system"
    assert msgs[-1]["role"] == "user"
    assert msgs[-1]["content"] == "usuario dice hola"


def test_agent_ask_and_run_alias_chat():
    mock = MockProvider(response="respuesta")
    agent = FootballAgent(provider=mock)
    assert agent.ask("hola") == "respuesta"
    assert agent.run("hola") == "respuesta"
    assert agent.send("hola") == "respuesta"


def test_agent_tool_call_exception_captured():
    def boom(**kwargs):
        raise RuntimeError("falla herramienta")

    mock = MockProvider(
        responses=[
            {"content": None, "tool_calls": [{"id": "1", "name": "boom", "arguments": {}}]},
            "falló la herramienta.",
        ]
    )
    agent = FootballAgent(provider=mock)
    agent.tool_functions["boom"] = boom
    out = agent.chat("lanza error")
    assert "falla herramienta" in out or "falló" in out


def test_mock_provider_records_messages():
    provider = MockProvider(response="respuesta")
    messages = [{"role": "user", "content": "hola"}]
    assert provider.generate(messages) == "respuesta"
    assert provider.last_messages == messages
    assert provider.last_messages is not messages


def test_mock_provider_generate_with_tools_tool_calls():
    provider = MockProvider(
        tool_calls=[{"id": "1", "name": "get_dataset_info", "arguments": {}}]
    )
    result = provider.generate_with_tools([{"role": "user", "content": "x"}])
    assert result["tool_calls"][0]["name"] == "get_dataset_info"


def test_mock_provider_responses_list_consumed():
    provider = MockProvider(responses=["primera", "segunda"])
    assert provider.generate_with_tools([]) == {"content": "primera", "tool_calls": []}
    assert provider.generate_with_tools([]) == {"content": "segunda", "tool_calls": []}


def test_mock_provider_responses_list_dict_item():
    provider = MockProvider(
        responses=[{"content": "contenido dict", "tool_calls": []}]
    )
    result = provider.generate_with_tools([])
    assert result["content"] == "contenido dict"


def test_client_generate_not_implemented_without_tools():
    from football_project.genai.client import LLMClient

    client = LLMClient(provider=MockProvider(response="hola"))
    assert client.generate([{"role": "user", "content": "x"}]) == "hola"


def test_client_generate_with_tools_delegates():
    from football_project.genai.client import LLMClient

    mock = MockProvider(
        responses=[{"content": "c", "tool_calls": [{"id": "1", "name": "t", "arguments": {}}]}]
    )
    client = LLMClient(provider=mock)
    result = client.generate_with_tools([], tools=[{"type": "function"}])
    assert result["tool_calls"][0]["name"] == "t"


def test_client_generate_with_tools_not_implemented():
    from football_project.genai.client import LLMClient

    class NoToolsProvider:
        def generate(self, messages, max_tokens=600, temperature=0.3):
            return "x"

    client = LLMClient(provider=NoToolsProvider())
    with pytest.raises(NotImplementedError, match="No se simularán"):
        client.generate_with_tools([])


def test_agent_factory_create_provider_mock(monkeypatch):
    from football_project.genai.factory import create_provider

    monkeypatch.setattr("football_project.genai.config.LLMConfig.PROVIDER", "mock")
    provider = create_provider()
    from football_project.genai.providers.mock import MockProvider as MP

    assert isinstance(provider, MP)


def test_agent_factory_create_provider_unsupported(monkeypatch):
    from football_project.genai.factory import create_provider

    monkeypatch.setattr("football_project.genai.config.LLMConfig.PROVIDER", "inexistente")
    with pytest.raises(ValueError, match="no soportado"):
        create_provider()


def test_agent_history_length_after_two_chats():
    mock = MockProvider(response="ok")
    agent = Agent(provider=mock, repository=None)
    agent.chat("hola")
    agent.chat("adios")
    assert len(agent.history) == 4

