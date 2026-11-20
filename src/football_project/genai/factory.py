from football_project.genai.config import LLMConfig
from football_project.genai.interfaces.llm_provider import LLMProvider

def create_provider() -> LLMProvider:
    if LLMConfig.PROVIDER == "mock":
        from football_project.genai.providers.mock import MockProvider

        return MockProvider()
    if LLMConfig.PROVIDER == "groq":
        from football_project.genai.providers.groq import GroqProvider

        return GroqProvider()
    if LLMConfig.PROVIDER == "huggingface":
        from football_project.genai.providers.huggingface import HuggingFaceProvider

        return HuggingFaceProvider()
    if LLMConfig.PROVIDER == "nvidia":
        from football_project.genai.providers.nvidia import NvidiaProvider

        return NvidiaProvider()

    raise ValueError(f"Provider no soportado: {LLMConfig.PROVIDER}")