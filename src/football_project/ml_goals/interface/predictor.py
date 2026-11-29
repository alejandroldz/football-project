from datetime import date
from typing import Protocol

import pandas as pd

from football_project.ml_goals.contracts.contracts import GoalsPrediction, GoalsRequest


class Predictor(Protocol):
    def validate_features(self, input_data: GoalsRequest) -> None:
        ...

    def predict(self, row: pd.Series) -> GoalsPrediction:
        ...

    def predict_request(
        self,
        input_data: GoalsRequest,
        local: str,
        visitante: str,
        fecha: date,
    ) -> GoalsPrediction:
        ...
