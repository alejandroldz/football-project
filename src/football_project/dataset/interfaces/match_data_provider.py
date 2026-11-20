from typing import Protocol

import pandas as pd


class MatchDataProvider(Protocol):
    """Provee el dataset completo de partidos de LaLiga para un rango de temporadas."""

    def descargar(self, anio_inicio: int, anio_fin: int) -> pd.DataFrame:
        """Devuelve todos los partidos (y sus columnas, incluyendo xG cuando exista)
        para las temporadas desde anio_inicio hasta anio_fin inclusive."""
        ...
