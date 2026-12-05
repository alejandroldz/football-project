from datetime import date
from typing import Protocol, Sequence

import pandas as pd

from football_project.ml_1x2.contracts.contracts import MatchPrediction
from football_project.ml_goals.contracts.contracts import GoalsPrediction

# Predicción de goles guardada junto al 1X2: la línea principal es el más/menos 2.5.
LINEA_GOLES = 2.5
PREDICCION_MAS = "MAS_2_5"
PREDICCION_MENOS = "MENOS_2_5"
COLUMNAS_GOLES = [
    "goles_esperados_local",
    "goles_esperados_visitante",
    "probabilidad_mas_2_5",
    "prediction_goles",
]


class PredictionHistoryRepository(Protocol):
    """Lee y guarda el historial de predicciones (una fila por partido)."""

    def save(self, predictions: Sequence[MatchPrediction]) -> None:
        """Añade o actualiza predicciones. Un partido ya jugado no se reescribe."""
        ...

    def save_goals(self, predictions: Sequence[GoalsPrediction]) -> None:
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
