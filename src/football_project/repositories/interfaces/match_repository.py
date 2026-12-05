from datetime import date
from typing import Protocol

import pandas as pd


class MatchRepository(Protocol):
    def get_all(self) -> pd.DataFrame:
        ...

    def get_match(self, local: str, visitante: str, fecha: str | date) -> pd.Series:
        ...

    def get_random_match(self) -> pd.Series:
        ...

    def save(self, df: pd.DataFrame) -> None:
        """Reemplaza los partidos guardados."""
        ...

    def stamp(self):
        """Marca opaca que cambia cuando los datos cambian."""
        ...
