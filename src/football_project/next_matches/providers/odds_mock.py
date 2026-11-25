from __future__ import annotations

import pandas as pd

from football_project.next_matches.interfaces.odds_provider import COLUMNAS_CUOTAS


class MockOddsProvider:
    """Proveedor de cuotas en memoria, útil para tests."""

    def __init__(
        self,
        df: pd.DataFrame | None = None,
        error: Exception | None = None,
    ) -> None:
        self._df = df
        self._error = error

    def obtener_cuotas(self) -> pd.DataFrame:
        if self._error is not None:
            raise self._error
        if self._df is None:
            return pd.DataFrame(columns=COLUMNAS_CUOTAS)
        return self._df.copy()
