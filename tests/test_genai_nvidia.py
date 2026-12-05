import pytest
from unittest.mock import MagicMock, patch

from football_project.genai.providers.nvidia import NvidiaProvider


@pytest.fixture(autouse=True)
def _clave_falsa(monkeypatch):
    monkeypatch.setenv('NVIDIA_API_KEY', 'clave-de-prueba')
    monkeypatch.setenv('OPENAI_API_KEY', 'clave-de-prueba')


def test_nvidia_provider_init():
    provider = NvidiaProvider()
    assert provider.nvidia_url is not None
    assert provider.client is not None
    assert provider.model is not None


def test_nvidia_generate(monkeypatch):
    provider = NvidiaProvider()
    mock_completion = MagicMock()
    mock_completion.choices[0].message.content = "respuesta nvidia"
    provider.client.chat.completions.create = MagicMock(return_value=mock_completion)

    result = provider.generate([{"role": "user", "content": "hola"}])
    assert result == "respuesta nvidia"


def test_nvidia_generate_with_tools_calls(monkeypatch):
    provider = NvidiaProvider()
    mock_completion = MagicMock()
    mock_msg = MagicMock()
    mock_msg.content = "texto con herramientas"
    mock_tc = MagicMock()
    mock_tc.id = "call_1"
    mock_tc.function.name = "get_dataset_info"
    mock_tc.function.arguments = '{"key": "value"}'
    mock_msg.tool_calls = [mock_tc]
    mock_completion.choices[0].message = mock_msg
    provider.client.chat.completions.create = MagicMock(return_value=mock_completion)

    result = provider.generate_with_tools(
        [{"role": "user", "content": "usa herramientas"}],
        tools=[{"type": "function"}],
    )
    assert result["content"] == "texto con herramientas"
    assert len(result["tool_calls"]) == 1
    assert result["tool_calls"][0]["name"] == "get_dataset_info"
    assert result["tool_calls"][0]["arguments"] == {"key": "value"}


def test_nvidia_generate_with_tools_no_calls(monkeypatch):
    provider = NvidiaProvider()
    mock_completion = MagicMock()
    mock_msg = MagicMock()
    mock_msg.content = "texto simple"
    mock_msg.tool_calls = None
    mock_completion.choices[0].message = mock_msg
    provider.client.chat.completions.create = MagicMock(return_value=mock_completion)

    result = provider.generate_with_tools(
        [{"role": "user", "content": "hola"}],
        tools=[{"type": "function"}],
    )
    assert result["content"] == "texto simple"
    assert result["tool_calls"] == []


def test_nvidia_generate_empty_content(monkeypatch):
    provider = NvidiaProvider()
    mock_completion = MagicMock()
    mock_completion.choices[0].message.content = None
    provider.client.chat.completions.create = MagicMock(return_value=mock_completion)

    result = provider.generate([{"role": "user", "content": "hola"}])
    assert result == ""


def test_nvidia_generate_with_tools_invalid_json(monkeypatch):
    provider = NvidiaProvider()
    mock_completion = MagicMock()
    mock_msg = MagicMock()
    mock_msg.content = "texto"
    mock_tc = MagicMock()
    mock_tc.id = "call_1"
    mock_tc.function.name = "get_dataset_info"
    mock_tc.function.arguments = "{invalid json"
    mock_msg.tool_calls = [mock_tc]
    mock_completion.choices[0].message = mock_msg
    provider.client.chat.completions.create = MagicMock(return_value=mock_completion)

    result = provider.generate_with_tools(
        [{"role": "user", "content": "usa herramientas"}],
        tools=[{"type": "function"}],
    )
    assert result["tool_calls"][0]["arguments"] == {}

