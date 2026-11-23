from football_project.genai.factory import create_provider
from football_project.genai.interfaces.llm_provider import LLMProvider


class LLMClient:

    def __init__(self, provider: LLMProvider | None = None):
        self.provider = provider or create_provider()

    def generate(self, messages: list[dict]) -> str:
        return self.provider.generate(messages)

    def generate_with_tools(self, messages, tools=None, max_tokens=None, temperature=None):
        if not hasattr(self.provider, "generate_with_tools"):
            raise NotImplementedError(
                "El proveedor no soporta tool calling. "
                "No se simularán llamadas a herramientas."
            )
        return self.provider.generate_with_tools(messages, tools=tools, max_tokens=max_tokens, temperature=temperature)