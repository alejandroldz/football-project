from football_project.genai.factory import create_provider
from football_project.genai.interfaces.llm_provider import LLMProvider


class LLMClient:

    def __init__(self, provider: LLMProvider | None = None):
        self.provider = provider or create_provider()

    def generate(self, messages: list[dict]) -> str:
        return self.provider.generate(messages)