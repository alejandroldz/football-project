from datetime import date
from pathlib import Path
from typing import Protocol, Sequence

import pandas as pd

from football_project.ml_1x2.contracts.contracts import MatchPrediction
from football_project.ml_goals.contracts.contracts import GoalsPrediction


class PredictionHistoryRepository(Protocol):
    """Lee y guarda el historial de predicciones (una fila por partido)."""

    def save(self, predictions: Sequence[MatchPrediction]) -> Path:
        """Añade o actualiza predicciones. Un partido ya jugado no se reescribe."""
        ...

    def save_goals(self, predictions: Sequence[GoalsPrediction]) -> Path:
        """Añade la predicción de goles a filas ya guardadas (misma clave).

        No crea filas nuevas ni toca partidos ya jugados: el 1X2 manda.
        """
        ...

    def get(self, desde: date | None = None, hasta: date | None = None) -> pd.DataFrame:
        """Devuelve el historial (vacío si no existe), filtrado por fecha del partido."""
        ...

    def exists(self) -> bool:
        """Indica si ya hay un historial guardado."""
        ...
