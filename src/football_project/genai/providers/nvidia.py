from football_project.genai.config import LLMConfig
from openai import OpenAI

class NvidiaProvider:

    def __init__(self):
        self.nvidia_url = LLMConfig.NVIDIA_URL
        
        self.client = OpenAI(
            base_url = "https://integrate.api.nvidia.com/v1",
            api_key = LLMConfig.NVIDIA_API_KEY
        )
        self.max_tokens = LLMConfig.MAX_TOKENS
        self.temperature = LLMConfig.TEMPERATURE
        self.model = LLMConfig.NVIDIA_MODEL
        

    def generate(self, messages: list[dict]) -> str:

        completion = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            parallel_tool_calls=True,
            seed=42,
            extra_body={"chat_template_kwargs": {"enable_thinking": True}},
            # stream=True
        )
        
        return completion.choices[0].message.content or ""