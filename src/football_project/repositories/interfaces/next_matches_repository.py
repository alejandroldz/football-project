from typing import Protocol

import pandas as pd


class NextMatchesRepository(Protocol):
    """Lee y guarda los próximos partidos de LaLiga con sus métricas."""

    def save(self, df: pd.DataFrame) -> None:
        """Reemplaza los próximos partidos guardados."""
        ...

    def get(self, limite: int | None = None) -> pd.DataFrame:
        """Devuelve los próximos partidos guardados (los `limite` primeros si se indica)."""
        ...

    def exists(self) -> bool:
        """Indica si ya hay próximos partidos guardados."""
        ...
