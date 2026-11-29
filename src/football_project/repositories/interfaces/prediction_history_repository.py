from datetime import date
from pathlib import Path
from typing import Protocol, Sequence

import pandas as pd

from football_project.ml.contracts.contracts import MatchPrediction


class PredictionHistoryRepository(Protocol):
    """Lee y guarda el historial de predicciones (una fila por partido)."""

    def save(self, predictions: Sequence[MatchPrediction], origen: str = "live") -> Path:
        """Añade o actualiza predicciones. Un partido ya jugado no se reescribe."""
        ...

    def get(self, desde: date | None = None, hasta: date | None = None) -> pd.DataFrame:
        """Devuelve el historial (vacío si no existe), filtrado por fecha del partido."""
        ...

    def exists(self) -> bool:
        """Indica si ya hay un historial guardado."""
        ...
