from datetime import date
from pathlib import Path
from typing import Protocol

import pandas as pd


class MatchRepository(Protocol):
    def get_all(self) -> pd.DataFrame:
        ...

    def get_match(self, local: str, visitante: str, fecha: str | date) -> pd.Series:
        ...

    def get_random_match(self) -> pd.Series:
        ...

    def save(self, df: pd.DataFrame, ruta: Path | str | None = None) -> Path:
        """Guarda un DataFrame en la ruta dada y devuelve la ruta escrita."""
        ...
