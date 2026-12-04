import logging
from pathlib import Path

import pandas as pd

from football_project.ml_1x2.predictors.match_predictor import MatchPredictor
from football_project.repositories.factory import create_model_repository

MERCADO = ["prob_local_mercado", "prob_empate_mercado", "prob_visitante_mercado"]


class Predictor:
    """Envuelve un MatchPredictor. Delega cualquier atributo/método al predictor interno.

    Si existe el modelo sin cuotas (carpeta `sin_cuotas/` junto al modelo), se usa
    en los partidos sin cuotas; con cuotas se usa el modelo principal.
    """

    def __init__(self, model_path=None, manifest_path=None, predictor=None, sin_cuotas=None, historial=None):
        if predictor is not None:
            self.predictor = predictor
        else:
            self.predictor = MatchPredictor(
                model_path=model_path, manifest_path=manifest_path
            )
            carpeta = Path(model_path).parent / "sin_cuotas"
            if sin_cuotas is None and create_model_repository(carpeta).model_exists():
                try:
                    sin_cuotas = MatchPredictor(carpeta / "model.joblib", carpeta / "manifest.json")
                except Exception as error:
                    logging.warning("Modelo sin cuotas no disponible, se omite: %s", error)
        self.sin_cuotas = sin_cuotas
        self.historial = historial

    def modelo(self, datos):
        """Modelo con cuotas si el partido las tiene; si no, el modelo sin cuotas."""
        if self.sin_cuotas is not None and any(pd.isna(datos.get(c)) for c in MERCADO):
            return self.sin_cuotas
        return self.predictor

    def guardar(self, predictions):
        """Añade las predicciones al historial en una sola escritura."""
        if self.historial is None:
            from football_project.repositories.factory import create_prediction_history_repository

            self.historial = create_prediction_history_repository()
        self.historial.save(list(predictions))

    def _con_guardado(self, prediction, guardar):
        if guardar:
            self.guardar([prediction])
        return prediction

    def predict(self, row, guardar=False):
        """Predice un partido. Con guardar=True lo añade al historial de predicciones."""
        prediction = self.modelo(row).predict(row)
        return self._con_guardado(prediction, guardar)

    def predict_request(self, input_data, local, visitante, fecha, guardar=False):
        modelo = self.modelo(input_data.model_dump())
        prediction = modelo.predict_request(input_data, local, visitante, fecha)
        return self._con_guardado(prediction, guardar)

    def __getattr__(self, item):
        return getattr(self.predictor, item)
