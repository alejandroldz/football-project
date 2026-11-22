from typing import Protocol

import pandas as pd


class NextMatchesProvider(Protocol):
    """Provee los próximos partidos de LaLiga ordenados por fecha."""

    def obtener_proximos(self, limite: int | None = None) -> pd.DataFrame:
        """Devuelve hasta `limite` próximos partidos ordenados por fecha.

        Columnas: fecha_partido, equipo_local, equipo_visitante.

        Si `limite` es None, devuelve todos los disponibles en la fuente.
        """
        ...
