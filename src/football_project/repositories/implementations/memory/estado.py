"""Repositorio de el estado en memoria (un dict de bytes)."""
from football_project.repositories import formato
from football_project.repositories.interfaces.state_repository import StateRepository


class MemoryStateRepository(StateRepository):
    def __init__(self, key: str, objetos: dict):
        self.key = key
        self.objetos = objetos

    def read(self, name: str) -> str | None:
        return formato.texto_de_bytes(self.objetos.get(f"{self.key}/{name}"))

    def write(self, name: str, text: str) -> None:
        self.objetos[f"{self.key}/{name}"] = formato.texto_a_bytes(text)

    def stamp(self, name: str):
        return formato.sello_de_bytes(self.objetos.get(f"{self.key}/{name}"))
