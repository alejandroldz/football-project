from groq import Groq
from football_project.genai.config import LLMConfig


class GroqProvider:

    def __init__(self):
        self.client = Groq(api_key=LLMConfig.GROQ_API_KEY)
        self.model = LLMConfig.GROQ_MODEL
        self.max_tokens = LLMConfig.MAX_TOKENS
        self.temperature = LLMConfig.TEMPERATURE

    def generate(self, messages: list[dict]) -> str:

        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
            max_tokens=self.max_tokens
        )

        return response.choices[0].message.content or ""