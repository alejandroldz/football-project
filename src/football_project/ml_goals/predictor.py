import logging
from pathlib import Path

import pandas as pd

from football_project.ml_goals.config import MODELS_DIR, SIN_CUOTAS_DIRNAME
from football_project.ml_goals.contracts.contracts import MERCADO
from football_project.ml_goals.predictors.goals_predictor import GoalsPredictor
from football_project.repositories.factory import create_model_repository


logger = logging.getLogger(__name__)


class Predictor:
    """Envuelve un GoalsPredictor. Delega cualquier atributo/método al predictor interno.

    Si existe el modelo sin cuotas (carpeta `sin_cuotas/` junto al modelo), se usa
    en los partidos sin cuotas; con cuotas se usa el modelo principal.
    """

    def __init__(self, model_dir=MODELS_DIR, predictor=None, sin_cuotas=None):
        if predictor is not None:
            self.predictor = predictor
        else:
            self.predictor = GoalsPredictor(create_model_repository(model_dir))
            repo = create_model_repository(Path(model_dir) / SIN_CUOTAS_DIRNAME)
            if sin_cuotas is None and repo.exists():
                try:
                    sin_cuotas = GoalsPredictor(repo)
                except Exception as error:
                    logger.warning("Modelo de goles sin cuotas no disponible, se omite: %s", error)
        self.sin_cuotas = sin_cuotas

    def modelo(self, datos):
        """Modelo con cuotas si el partido las tiene; si no, el modelo sin cuotas."""
        if any(pd.isna(datos.get(c)) for c in MERCADO):
            if self.sin_cuotas is None:
                raise ValueError("Faltan las cuotas y no hay modelo de goles sin cuotas")
            return self.sin_cuotas
        return self.predictor

    @property
    def feature_columns(self):
        return self.predictor.manifest["feature_columns"]

    def predict(self, row):
        return self.modelo(row).predict(row)

    def predict_request(self, input_data, local, visitante, fecha):
        return self.modelo(input_data.model_dump()).predict_request(input_data, local, visitante, fecha)

    def __getattr__(self, item):
        return getattr(self.predictor, item)
