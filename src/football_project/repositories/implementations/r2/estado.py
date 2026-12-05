"""R2StateRepository: state en Cloudflare R2."""
from football_project.repositories import formato
from football_project.repositories.implementations.r2 import objetos as objetos_r2
from football_project.repositories.interfaces.state_repository import StateRepository
from football_project.repositories.implementations.r2.cliente import R2Client


class R2StateRepository(StateRepository):
    def __init__(self, key: str, client: R2Client):
        self.key = key
        self.client = client

    def read(self, name: str) -> str | None:
        return formato.texto_de_bytes(objetos_r2.leer(self.client, f"{self.key}/{name}"))

    def write(self, name: str, text: str) -> None:
        objetos_r2.escribir(self.client, f"{self.key}/{name}", formato.texto_a_bytes(text))

    def stamp(self, name: str):
        return objetos_r2.sello(self.client, f"{self.key}/{name}")
