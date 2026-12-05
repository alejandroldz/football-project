"""CsvPredictionHistoryRepository: predictionhistory en carpeta del disco."""
from datetime import date
from pathlib import Path
from typing import Callable, Sequence
import pandas as pd

import pandas as pd

from football_project.ml_1x2.contracts.contracts import MatchPrediction
from football_project.ml_goals.contracts.contracts import GoalsPrediction
from football_project.repositories import formato
from football_project.repositories.implementations.csv import ficheros
from football_project.repositories.interfaces.prediction_history_repository import PredictionHistoryRepository


class CsvPredictionHistoryRepository(PredictionHistoryRepository):
    def __init__(self, key: str, root: str | Path = ".", hoy: Callable[[], date] = formato.hoy_madrid):
        self.key = Path(root) / key
        self.hoy = hoy

    def exists(self) -> bool:
        return ficheros.sello(self.key) is not None

    def get(self, desde: date | None = None, hasta: date | None = None) -> pd.DataFrame:
        return formato.historial_de_bytes(ficheros.leer(self.key), desde, hasta)

    def save(self, predictions: Sequence[MatchPrediction]) -> None:
        df = formato.historial_con_1x2(self.get(), predictions, self.hoy())
        ficheros.escribir(self.key, formato.historial_a_bytes(df))

    def save_goals(self, predictions: Sequence[GoalsPrediction]) -> None:
        df = formato.historial_con_goles(self.get(), predictions, self.hoy())
        if df is not None:
            ficheros.escribir(self.key, formato.historial_a_bytes(df))
