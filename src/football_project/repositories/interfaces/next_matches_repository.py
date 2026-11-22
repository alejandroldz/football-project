from pathlib import Path
from typing import Protocol

import pandas as pd


class NextMatchesRepository(Protocol):
    """Lee y guarda los próximos partidos de LaLiga con sus métricas."""

    def save(self, df: pd.DataFrame, limite: int | None = None) -> Path:
        """Guarda el DataFrame de próximos partidos."""
        ...

    def get(self, limite: int | None = None) -> pd.DataFrame:
        """Devuelve los próximos partidos ya guardados."""
        ...

    def exist(self, limite: int | None = None) -> bool:
        """Indica si ya existe un archivo para el límite dado."""
        ...
