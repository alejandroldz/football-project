"""CsvMatchRepository: match en carpeta del disco."""
from datetime import date
from pathlib import Path
import pandas as pd

import pandas as pd

from football_project.repositories import formato
from football_project.repositories.implementations.csv import ficheros
from football_project.repositories.interfaces.match_repository import MatchRepository


class CsvMatchRepository(MatchRepository):
    def __init__(self, key: str, root: str | Path = "."):
        self.key = Path(root) / key

    def stamp(self):
        return self.key, ficheros.sello(self.key)

    def get_all(self) -> pd.DataFrame:
        return formato.partidos_de_bytes(ficheros.leer(self.key), self.key)

    def save(self, df: pd.DataFrame) -> None:
        ficheros.escribir(self.key, formato.tabla_a_bytes(df))

    def get_match(self, local: str, visitante: str, fecha: str | date) -> pd.Series:
        return formato.buscar_partido(self.get_all(), local, visitante, fecha)

    def get_random_match(self) -> pd.Series:
        return self.get_all().sample(n=1).iloc[0]
