from groq import Groq
from football_project.genai.config import LLMConfig


class GroqProvider:

    def __init__(self):
        self.client = Groq(
            api_key=LLMConfig.GROQ_API_KEY,
            timeout=LLMConfig.TIMEOUT,
            max_retries=0,
        )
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

    def generate_with_tools(self, messages, tools=None, max_tokens=None, temperature=None):
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            tools=tools or [],
            tool_choice="auto" if tools else None,
            temperature=temperature if temperature is not None else self.temperature,
            max_tokens=max_tokens if max_tokens is not None else self.max_tokens,
        )
        msg = response.choices[0].message
        tool_calls = []
        if getattr(msg, "tool_calls", None):
            for tc in msg.tool_calls:
                import json
                try:
                    args = json.loads(tc.function.arguments or "{}")
                except Exception:
                    args = {}
                tool_calls.append({"id": tc.id, "name": tc.function.name, "arguments": args})
        return {"content": msg.content, "tool_calls": tool_calls}
