"""CsvNextMatchesRepository: nextmatches en carpeta del disco."""
from pathlib import Path
import pandas as pd

import pandas as pd

from football_project.repositories import formato
from football_project.repositories.implementations.csv import ficheros
from football_project.repositories.interfaces.next_matches_repository import NextMatchesRepository


class CsvNextMatchesRepository(NextMatchesRepository):
    def __init__(self, key: str, root: str | Path = "."):
        self.key = Path(root) / key

    def save(self, df: pd.DataFrame) -> None:
        ficheros.escribir(self.key, formato.tabla_a_bytes(df))

    def get(self, limite: int | None = None) -> pd.DataFrame:
        return formato.proximos_de_bytes(ficheros.leer(self.key), self.key, limite)

    def exists(self) -> bool:
        return ficheros.sello(self.key) is not None
