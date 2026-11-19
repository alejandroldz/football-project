from football_project.genai.factory import create_provider
from football_project.genai.providers.mock import MockProvider


def test_mock_provider_returns_deterministic_response_and_records_messages():
    provider = MockProvider(response="respuesta de prueba")
    messages = [{"role": "user", "content": "Analiza este partido"}]

    assert provider.generate(messages) == "respuesta de prueba"
    assert provider.last_messages == messages
    assert provider.last_messages is not messages


def test_factory_creates_mock_provider(monkeypatch):
    monkeypatch.setattr(
        "football_project.genai.config.LLMConfig.PROVIDER",
        "mock",
    )

    assert isinstance(create_provider(), MockProvider)
