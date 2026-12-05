from __future__ import annotations

import pandas as pd


class MockMatchDataProvider:
    """Proveedor de datos de partidos en memoria, útil para tests.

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

    def descargar(self, anio_inicio: int, anio_fin: int) -> pd.DataFrame:
        if self._error is not None:
            raise self._error
        if self._df is None:
            return pd.DataFrame()
        return self._df.copy()


class MockResultsDataProvider:
    """Proveedor de resultados en memoria, útil para tests."""

    def __init__(
        self,
        df: "pd.DataFrame | None" = None,
        error: Exception | None = None,
    ) -> None:
        self._df = df
        self._error = error

    def resultados(self) -> "pd.DataFrame":
        if self._error is not None:
            raise self._error
        if self._df is None:
            return pd.DataFrame()
        return self._df.copy()
