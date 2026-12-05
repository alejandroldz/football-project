from typing import Protocol

import pandas as pd


class ResultsDataProvider(Protocol):
    """Provee los resultados (marcadores) de partidos ya jugados de LaLiga."""

    def resultados(self) -> pd.DataFrame:
        """Devuelve los partidos jugados en el esquema canónico:
        temporada, fecha_partido, hora_inicio, equipo_local, equipo_visitante,
        goles_local, goles_visitante, resultado_final."""
        ...
