"""MemoryMatchRepository: match en memoria."""
from datetime import date
import pandas as pd

import pandas as pd

from football_project.repositories import formato
from football_project.repositories.interfaces.match_repository import MatchRepository


class MemoryMatchRepository(MatchRepository):
    def __init__(self, key: str, objetos: dict):
        self.key = key
        self.objetos = objetos

    def stamp(self):
        return self.key, formato.sello_de_bytes(self.objetos.get(self.key))

    def get_all(self) -> pd.DataFrame:
        return formato.partidos_de_bytes(self.objetos.get(self.key), self.key)

    def save(self, df: pd.DataFrame) -> None:
        self.objetos[self.key] = formato.tabla_a_bytes(df)

    def get_match(self, local: str, visitante: str, fecha: str | date) -> pd.Series:
        return formato.buscar_partido(self.get_all(), local, visitante, fecha)

    def get_random_match(self) -> pd.Series:
        return self.get_all().sample(n=1).iloc[0]
