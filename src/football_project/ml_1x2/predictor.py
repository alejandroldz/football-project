import logging

import pandas as pd

from football_project.columnas import MERCADO
from football_project.ml_1x2.predictors.match_predictor import MatchPredictor
from football_project.repositories.ids_modelos import MODELO_1X2, MODELO_1X2_SIN_CUOTAS

logger = logging.getLogger(__name__)


class Predictor:
    """Elige el modelo 1X2 según el partido y guarda las predicciones en el historial.

    Con cuotas se usa el modelo principal; en los partidos sin cuotas, el modelo sin
    cuotas si existe. Recibe los predictores ya construidos.
    """

    def __init__(self, predictor, historial, sin_cuotas=None):
        self.predictor = predictor
        self.sin_cuotas = sin_cuotas
        self.historial = historial

    @property
    def manifest(self):
        return self.predictor.manifest

    def modelo(self, datos):
        """Modelo con cuotas si el partido las tiene; si no, el modelo sin cuotas."""
        if self.sin_cuotas is not None and any(pd.isna(datos.get(c)) for c in MERCADO):
            return self.sin_cuotas
        return self.predictor

    def guardar(self, predictions):
        """Añade las predicciones al historial en una sola escritura."""
        self.historial.save(list(predictions))

    def _con_guardado(self, prediction, guardar):
        if guardar:
            self.guardar([prediction])
        return prediction

    def predict(self, row, guardar=False):
        """Predice un partido. Con guardar=True lo añade al historial de predicciones."""
        return self._con_guardado(self.modelo(row).predict(row), guardar)

    def predict_request(self, input_data, local, visitante, fecha, guardar=False):
        modelo = self.modelo(input_data.model_dump())
        return self._con_guardado(modelo.predict_request(input_data, local, visitante, fecha), guardar)


def cargar_predictor(datos) -> Predictor:
    """Construye el predictor 1X2 con los modelos y el historial de `datos`."""
    sin_cuotas = None
    repo = datos.modelo(MODELO_1X2_SIN_CUOTAS)
    if repo.exists():
        try:
            sin_cuotas = MatchPredictor(repo)
        except Exception as error:
            logger.warning("Modelo sin cuotas no disponible, se omite: %s", error)
    return Predictor(MatchPredictor(datos.modelo(MODELO_1X2)), datos.historial, sin_cuotas)
