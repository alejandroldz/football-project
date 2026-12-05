import logging

import pandas as pd

from football_project.columnas import MERCADO
from football_project.ml_goals.predictors.goals_predictor import GoalsPredictor
from football_project.repositories.ids_modelos import MODELO_GOLES, MODELO_GOLES_SIN_CUOTAS

logger = logging.getLogger(__name__)


class Predictor:
    """Elige el modelo de goles según el partido. Recibe los predictores ya construidos.

    Con cuotas se usa el modelo principal; sin cuotas, el modelo sin cuotas.
    """

    def __init__(self, predictor, sin_cuotas=None):
        self.predictor = predictor
        self.sin_cuotas = sin_cuotas

    @property
    def manifest(self):
        return self.predictor.manifest

    def modelo(self, datos):
        """Modelo con cuotas si el partido las tiene; si no, el modelo sin cuotas."""
        if any(pd.isna(datos.get(c)) for c in MERCADO):
            if self.sin_cuotas is None:
                raise ValueError("Faltan las cuotas y no hay modelo de goles sin cuotas")
            return self.sin_cuotas
        return self.predictor

    @property
    def feature_columns(self):
        return self.manifest["feature_columns"]

    def predict(self, row):
        return self.modelo(row).predict(row)

    def predict_request(self, input_data, local, visitante, fecha):
        return self.modelo(input_data.model_dump()).predict_request(input_data, local, visitante, fecha)


def cargar_predictor(modelos) -> Predictor:
    """Construye el predictor de goles con los modelos de `modelos` (id -> repositorio)."""
    sin_cuotas = None
    repo = modelos(MODELO_GOLES_SIN_CUOTAS)
    if repo.exists():
        try:
            sin_cuotas = GoalsPredictor(repo)
        except Exception as error:
            logger.warning("Modelo de goles sin cuotas no disponible, se omite: %s", error)
    return Predictor(GoalsPredictor(modelos(MODELO_GOLES)), sin_cuotas)
