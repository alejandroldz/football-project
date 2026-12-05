"""R2NextMatchesRepository: nextmatches en Cloudflare R2."""
import pandas as pd

import pandas as pd

from football_project.repositories import formato
from football_project.repositories.implementations.r2 import objetos as objetos_r2
from football_project.repositories.interfaces.next_matches_repository import NextMatchesRepository
from football_project.repositories.implementations.r2.cliente import R2Client


class R2NextMatchesRepository(NextMatchesRepository):
    def __init__(self, key: str, client: R2Client):
        self.key = key
        self.client = client

    def save(self, df: pd.DataFrame) -> None:
        objetos_r2.escribir(self.client, self.key, formato.tabla_a_bytes(df))

    def get(self, limite: int | None = None) -> pd.DataFrame:
        return formato.proximos_de_bytes(objetos_r2.leer(self.client, self.key), self.key, limite)

    def exists(self) -> bool:
        return objetos_r2.sello(self.client, self.key) is not None
