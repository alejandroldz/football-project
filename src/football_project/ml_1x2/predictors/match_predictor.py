from datetime import date

import pandas as pd

from football_project.ml_1x2.contracts.contracts import MatchPrediction, MatchRequest
from football_project.repositories.interfaces.model_repository import ModelRepository


class MatchPredictor:
    def __init__(self, repository: ModelRepository):
        try:
            self.model, self.manifest = repository.load()
        except FileNotFoundError:
            raise
        except Exception as error:
            raise RuntimeError(f"Error loading bundle: {error}") from error

    def validate_features(self, input_data: MatchRequest) -> None:
        expected = self.manifest["feature_columns"]
        received = list(input_data.model_dump(exclude_unset=True).keys())

        missing = [column for column in expected if column not in received]

        if missing:
            raise ValueError(
                f"Feature mismatch. Missing: {missing}"
            )

    def predict(self, row: pd.Series) -> MatchPrediction:
        columnas = self.manifest["feature_columns"]
        features = {c: row[c] for c in columnas if c in row.index}
        input_data = MatchRequest(**features)
        local = row["equipo_local"]
        visitante = row["equipo_visitante"]
        fecha = pd.to_datetime(row["fecha_partido"]).date()
        return self.predict_request(input_data, local, visitante, fecha)

    def predict_request(self, input_data: MatchRequest, local: str, visitante: str, fecha: date) -> MatchPrediction:
        self.validate_features(input_data)

        feature_columns = self.manifest["feature_columns"]
        datos = input_data.model_dump()
        df_input = pd.DataFrame([datos], columns=feature_columns)
        prediction = self.model.predict(df_input)
        prediction_proba = self.model.predict_proba(df_input)

        class_labels = self.manifest["class_labels"]
        if len(class_labels) != len(prediction_proba[0]):
            raise ValueError("Mismatch between class labels and prediction probabilities")
        probabilities = dict(zip(class_labels, prediction_proba[0]))
        prediction_value = prediction[0]
        if isinstance(prediction_value, str):
            label = prediction_value
        else:
            label = class_labels[int(prediction_value)]
        
        return MatchPrediction(
            local=local,
            visitante=visitante,
            fecha=fecha,
            probabilidad_local=probabilities.get("H", 0.0),
            probabilidad_empate=probabilities.get("D", 0.0),
            probabilidad_visitante=probabilities.get("A", 0.0),
            prediction=label,
        )
        
