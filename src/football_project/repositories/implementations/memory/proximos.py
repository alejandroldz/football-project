"""MemoryNextMatchesRepository: nextmatches en memoria."""
import pandas as pd

import pandas as pd

from football_project.repositories import formato
from football_project.repositories.interfaces.next_matches_repository import NextMatchesRepository


class MemoryNextMatchesRepository(NextMatchesRepository):
    def __init__(self, key: str, objetos: dict):
        self.key = key
        self.objetos = objetos

    def save(self, df: pd.DataFrame) -> None:
        self.objetos[self.key] = formato.tabla_a_bytes(df)

    def get(self, limite: int | None = None) -> pd.DataFrame:
        return formato.proximos_de_bytes(self.objetos.get(self.key), self.key, limite)

    def exists(self) -> bool:
        return self.key in self.objetos
