from typing import Protocol


class LLMProvider(Protocol):

    def generate(
        self,
        messages: list[dict],
        max_tokens: int = 600,
        temperature: float = 0.3
    ) -> str:
        ...

    def generate_with_tools(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
        max_tokens: int = 600,
        temperature: float = 0.3,
    ) -> dict:
        ...

