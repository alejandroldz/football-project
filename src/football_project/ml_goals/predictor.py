import logging
from pathlib import Path

import pandas as pd

from football_project.ml_goals.predictors.goals_predictor import GoalsPredictor
from football_project.repositories.factory import create_model_repository

MODEL_DIR = Path("models/goals")
MERCADO = ["prob_local_mercado", "prob_empate_mercado", "prob_visitante_mercado"]


class Predictor:
    """Envuelve un GoalsPredictor. Delega cualquier atributo/método al predictor interno.

    Si existe el modelo sin cuotas (carpeta `sin_cuotas/` junto al modelo), se usa
    en los partidos sin cuotas; con cuotas se usa el modelo principal.
    """

    def __init__(self, model_dir=MODEL_DIR, predictor=None, sin_cuotas=None):
        if predictor is not None:
            self.predictor = predictor
        else:
            self.predictor = GoalsPredictor(create_model_repository(model_dir))
            repo = create_model_repository(Path(model_dir) / "sin_cuotas")
            if sin_cuotas is None and repo.exists():
                try:
                    sin_cuotas = GoalsPredictor(repo)
                except Exception as error:
                    logging.warning("Modelo de goles sin cuotas no disponible, se omite: %s", error)
        self.sin_cuotas = sin_cuotas

    def modelo(self, datos):
        """Modelo con cuotas si el partido las tiene; si no, el modelo sin cuotas."""
        if self.sin_cuotas is not None and any(pd.isna(datos.get(c)) for c in MERCADO):
            return self.sin_cuotas
        return self.predictor

    def predict(self, row):
        return self.modelo(row).predict(row)

    def predict_request(self, input_data, local, visitante, fecha):
        return self.modelo(input_data.model_dump()).predict_request(input_data, local, visitante, fecha)

    def __getattr__(self, item):
        return getattr(self.predictor, item)
