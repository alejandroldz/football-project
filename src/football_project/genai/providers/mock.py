from copy import deepcopy


class MockProvider:

    DEFAULT_RESPONSE = (
        "Análisis MOCK: el partido se ha procesado correctamente. "
        "No se ha utilizado ningún servicio de IA externo."
    )

    def __init__(self, response: str | None = None):
        self.response = response or self.DEFAULT_RESPONSE
        self.last_messages: list[dict] = []

    def generate(self, messages: list[dict]) -> str:
        self.last_messages = deepcopy(messages)
        return self.response
