from copy import deepcopy


class MockProvider:

    DEFAULT_RESPONSE = (
        "Análisis MOCK: el partido se ha procesado correctamente. "
        "No se ha utilizado ningún servicio de IA externo."
    )

    def __init__(self, response: str | None = None, tool_calls=None, responses=None):
        self.response = response or self.DEFAULT_RESPONSE
        self.tool_calls = tool_calls or []
        self.responses = list(responses) if responses else None
        self.last_messages: list[dict] = []
        self.last_tools: list[dict] | None = None

    def generate(self, messages: list[dict]) -> str:
        self.last_messages = deepcopy(messages)
        return self.response

    def generate_with_tools(self, messages, tools=None, max_tokens=None, temperature=None):
        self.last_messages = deepcopy(messages)
        self.last_tools = tools
        if self.responses:
            item = self.responses.pop(0)
            if isinstance(item, str):
                return {"content": item, "tool_calls": []}
            if isinstance(item, dict):
                return {
                    "content": item.get("content", self.response),
                    "tool_calls": item.get("tool_calls", []),
                }
        return {"content": self.response, "tool_calls": deepcopy(self.tool_calls)}