"""R2PredictionHistoryRepository: predictionhistory en Cloudflare R2."""
from datetime import date
from typing import Callable, Sequence
import pandas as pd

import pandas as pd

from football_project.ml_1x2.contracts.contracts import MatchPrediction
from football_project.ml_goals.contracts.contracts import GoalsPrediction
from football_project.repositories import formato
from football_project.repositories.implementations.r2 import objetos as objetos_r2
from football_project.repositories.interfaces.prediction_history_repository import PredictionHistoryRepository
from football_project.repositories.implementations.r2.cliente import R2Client


class R2PredictionHistoryRepository(PredictionHistoryRepository):
    def __init__(self, key: str, client: R2Client, hoy: Callable[[], date] = formato.hoy_madrid):
        self.key = key
        self.client = client
        self.hoy = hoy

    def exists(self) -> bool:
        return objetos_r2.sello(self.client, self.key) is not None

    def get(self, desde: date | None = None, hasta: date | None = None) -> pd.DataFrame:
        return formato.historial_de_bytes(objetos_r2.leer(self.client, self.key), desde, hasta)

    def save(self, predictions: Sequence[MatchPrediction]) -> None:
        df = formato.historial_con_1x2(self.get(), predictions, self.hoy())
        objetos_r2.escribir(self.client, self.key, formato.historial_a_bytes(df))

    def save_goals(self, predictions: Sequence[GoalsPrediction]) -> None:
        df = formato.historial_con_goles(self.get(), predictions, self.hoy())
        if df is not None:
            objetos_r2.escribir(self.client, self.key, formato.historial_a_bytes(df))
