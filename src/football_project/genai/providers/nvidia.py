from football_project.genai.config import LLMConfig
from openai import OpenAI

class NvidiaProvider:

    def __init__(self):
        self.nvidia_url = LLMConfig.NVIDIA_URL
        
        self.client = OpenAI(
            base_url=self.nvidia_url,
            api_key=LLMConfig.NVIDIA_API_KEY,
            timeout=LLMConfig.TIMEOUT,
            max_retries=0,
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

    def generate_with_tools(self, messages, tools=None, max_tokens=None, temperature=None):
        completion = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            tools=tools or [],
            tool_choice="auto" if tools else None,
            temperature=temperature if temperature is not None else self.temperature,
            max_tokens=max_tokens if max_tokens is not None else self.max_tokens,
            parallel_tool_calls=True,
            seed=42,
            extra_body={"chat_template_kwargs": {"enable_thinking": True}},
        )
        msg = completion.choices[0].message
        tool_calls = []
        if getattr(msg, "tool_calls", None):
            import json
            for tc in msg.tool_calls:
                try:
                    args = json.loads(tc.function.arguments or "{}")
                except Exception:
                    args = {}
                tool_calls.append({"id": tc.id, "name": tc.function.name, "arguments": args})
        return {"content": msg.content, "tool_calls": tool_calls}
