from huggingface_hub import InferenceClient
from football_project.genai.config import LLMConfig


class HuggingFaceProvider:

    def __init__(self):
        self.client = InferenceClient(
            provider=LLMConfig.HF_PROVIDER,
            api_key=LLMConfig.HF_API_KEY,
            timeout=LLMConfig.TIMEOUT,
        )
        self.max_tokens = LLMConfig.MAX_TOKENS
        self.temperature = LLMConfig.TEMPERATURE
        self.model = LLMConfig.HF_MODEL

    def generate(self, messages: list[dict]) -> str:

        response = self.client.chat_completion(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
            max_tokens=self.max_tokens
        )

        return response.choices[0].message.content or ""

    def generate_with_tools(self, messages, tools=None, max_tokens=None, temperature=None):
        response = self.client.chat_completion(
            model=self.model,
            messages=messages,
            tools=tools or [],
            temperature=temperature if temperature is not None else self.temperature,
            max_tokens=max_tokens if max_tokens is not None else self.max_tokens,
        )
        msg = response.choices[0].message
        tool_calls = []
        if getattr(msg, "tool_calls", None):
            import json
            for tc in msg.tool_calls:
                try:
                    args = json.loads(tc.function.arguments or "{}")
                except Exception:
                    args = {}
                tool_calls.append({"id": getattr(tc, "id", None), "name": tc.function.name, "arguments": args})
        return {"content": msg.content, "tool_calls": tool_calls}
