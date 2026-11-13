from typing import Protocol


class LLMProvider(Protocol):

    def generate(
        self,
        messages: list[dict],
        max_tokens: int = 600,
        temperature: float = 0.3
    ) -> str:
        ...

