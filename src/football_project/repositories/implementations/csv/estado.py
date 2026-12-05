"""Repositorio de el estado en una carpeta del disco."""
from pathlib import Path

from football_project.repositories import formato
from football_project.repositories.implementations.csv import ficheros
from football_project.repositories.interfaces.state_repository import StateRepository


class CsvStateRepository(StateRepository):
    def __init__(self, key: str, root: str | Path = "."):
        self.key = Path(root) / key

    def read(self, name: str) -> str | None:
        return formato.texto_de_bytes(ficheros.leer(self.key / name))

    def write(self, name: str, text: str) -> None:
        ficheros.escribir(self.key / name, formato.texto_a_bytes(text))

    def stamp(self, name: str):
        return ficheros.sello(self.key / name)
