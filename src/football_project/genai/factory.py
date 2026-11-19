from football_project.genai.config import LLMConfig
from football_project.genai.interfaces.llm_provider import LLMProvider
from football_project.genai.providers.groq import GroqProvider
from football_project.genai.providers.huggingface import HuggingFaceProvider
from football_project.genai.providers.mock import MockProvider
from football_project.genai.providers.nvidia import NvidiaProvider
def create_provider() -> LLMProvider:

    providers = {
        "groq": GroqProvider,
        "huggingface": HuggingFaceProvider,
        "mock": MockProvider,
        "nvidia": NvidiaProvider
    }

    provider_class = providers.get(LLMConfig.PROVIDER)

    if provider_class is None:
        raise ValueError(
            f"Provider no soportado: {LLMConfig.PROVIDER}"
        )

    return provider_class()