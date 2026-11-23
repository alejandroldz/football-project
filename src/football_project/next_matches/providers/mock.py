from __future__ import annotations

import pandas as pd


class MockNextMatchesProvider:
    """Proveedor de próximos partidos en memoria, útil para tests.

    Permite inyectar un DataFrame arbitrario o una excepción para simular
    fallos de la fuente real.
    """

    def __init__(
        self,
        df: pd.DataFrame | None = None,
        error: Exception | None = None,
    ) -> None:
        self._df = df
        self._error = error

    def obtener_proximos(self, limite: int | None = None) -> pd.DataFrame:
        if self._error is not None:
            raise self._error
        if self._df is None:
            return pd.DataFrame(columns=["fecha_partido", "equipo_local", "equipo_visitante"])
        df = self._df.copy()
        if limite is not None:
            df = df.head(int(limite))
        return df