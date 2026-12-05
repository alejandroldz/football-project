"""R2MatchRepository: match en Cloudflare R2."""
from datetime import date
import pandas as pd

import pandas as pd

from football_project.repositories import formato
from football_project.repositories.implementations.r2 import objetos as objetos_r2
from football_project.repositories.interfaces.match_repository import MatchRepository
from football_project.repositories.implementations.r2.cliente import R2Client


class R2MatchRepository(MatchRepository):
    def __init__(self, key: str, client: R2Client):
        self.key = key
        self.client = client

    def stamp(self):
        return self.key, objetos_r2.sello(self.client, self.key)

    def get_all(self) -> pd.DataFrame:
        return formato.partidos_de_bytes(objetos_r2.leer(self.client, self.key), self.key)

    def save(self, df: pd.DataFrame) -> None:
        objetos_r2.escribir(self.client, self.key, formato.tabla_a_bytes(df))

    def get_match(self, local: str, visitante: str, fecha: str | date) -> pd.Series:
        return formato.buscar_partido(self.get_all(), local, visitante, fecha)

    def get_random_match(self) -> pd.Series:
        return self.get_all().sample(n=1).iloc[0]
