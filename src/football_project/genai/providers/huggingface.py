from huggingface_hub import InferenceClient
from football_project.genai.config import LLMConfig


class HuggingFaceProvider:

    def __init__(self):
        self.client = InferenceClient(provider=LLMConfig.HF_PROVIDER, api_key=LLMConfig.HF_API_KEY)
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