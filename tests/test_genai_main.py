from unittest.mock import MagicMock

from football_project.genai.main import build_agent, main


def test_build_agent(monkeypatch, tmp_path):
    fake_repo = MagicMock()
    fake_next_repo = MagicMock()
    fake_predictor = MagicMock()
    fake_llm = MagicMock()

    monkeypatch.setattr(
        "football_project.genai.main.create_repository",
        lambda path=None: fake_repo,
    )
    monkeypatch.setattr(
        "football_project.genai.main.create_next_matches_repository",
        lambda base_dir=None: fake_next_repo,
    )
    monkeypatch.setattr(
        "football_project.genai.main.Predictor",
        lambda model_path=None, manifest_path=None: fake_predictor,
    )
    monkeypatch.setattr(
        "football_project.genai.main.LLMClient", lambda: fake_llm
    )

    agent = build_agent()
    assert agent.repository == fake_repo
    assert agent.next_repository == fake_next_repo
    assert agent.predictor == fake_predictor
    assert agent.llm == fake_llm


def test_main_monkeypatched(monkeypatch):
    called = {}

    class FakeAgent:
        def __init__(self, **kwargs):
            called["init"] = True

        def chat(self, user_input):
            called["chat"] = user_input
            return "respuesta"

    monkeypatch.setattr("football_project.genai.main.build_agent", lambda: FakeAgent())
    inputs = iter(["hola", "salir"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(inputs))
    try:
        main()
    except StopIteration:
        pass

    assert called.get("init") is True

