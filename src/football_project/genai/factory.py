from football_project.genai.config import LLMConfig
from football_project.genai.interfaces.llm_provider import LLMProvider


def _mock():
    from football_project.genai.providers.mock import MockProvider

    return MockProvider()


def _groq():
    from football_project.genai.providers.groq import GroqProvider

    return GroqProvider()


def _huggingface():
    from football_project.genai.providers.huggingface import HuggingFaceProvider

    return HuggingFaceProvider()


def _nvidia():
    from football_project.genai.providers.nvidia import NvidiaProvider

    return NvidiaProvider()


PROVEEDORES = {"mock": _mock, "groq": _groq, "huggingface": _huggingface, "nvidia": _nvidia}


def create_provider() -> LLMProvider:
    if LLMConfig.PROVIDER not in PROVEEDORES:
        raise ValueError(f"Provider no soportado: {LLMConfig.PROVIDER}")
    return PROVEEDORES[LLMConfig.PROVIDER]()
