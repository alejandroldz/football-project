"""Repositorio de el historial de predicciones en Cloudflare R2."""
from datetime import date
from typing import Callable, Sequence

import pandas as pd
from botocore.exceptions import ClientError

from football_project.ml_1x2.contracts.contracts import MatchPrediction
from football_project.ml_goals.contracts.contracts import GoalsPrediction
from football_project.repositories import formato
from football_project.repositories.implementations.r2 import objetos as objetos_r2
from football_project.repositories.interfaces.prediction_history_repository import PredictionHistoryRepository
from football_project.repositories.implementations.r2.cliente import R2Client


INTENTOS_GUARDADO = 3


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
        self._guardar(predictions, formato.historial_con_1x2)

    def save_goals(self, predictions: Sequence[GoalsPrediction]) -> None:
        self._guardar(predictions, formato.historial_con_goles)

    def _guardar(self, predictions, combinar) -> None:
        hoy = self.hoy()
        for intento in range(1, INTENTOS_GUARDADO + 1):
            try:
                data, info = objetos_r2.leer_con_info(self.client, self.key)
                actualizado = combinar(formato.historial_de_bytes(data), predictions, hoy)
                if actualizado is not None:
                    self.client.put(self.key, formato.historial_a_bytes(actualizado), info)
                return
            except ClientError as error:
                status = error.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
                if status != 412 or intento == INTENTOS_GUARDADO:
                    raise
