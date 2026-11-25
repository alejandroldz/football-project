from typing import Protocol

import pandas as pd

COLUMNAS_CUOTAS = [
    "equipo_local",
    "equipo_visitante",
    "cuota_local",
    "cuota_empate",
    "cuota_visitante",
]


class OddsProvider(Protocol):
    """Provee las cuotas 1X2 decimales de los próximos partidos de LaLiga."""

    def obtener_cuotas(self) -> pd.DataFrame:
        """Devuelve las cuotas disponibles.

        Columnas: equipo_local, equipo_visitante, cuota_local, cuota_empate,
        cuota_visitante. Si no hay cuotas, devuelve un DataFrame vacío con esas
        columnas.
        """
        ...
