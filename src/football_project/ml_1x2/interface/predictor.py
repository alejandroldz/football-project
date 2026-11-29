from typing import Protocol
from datetime import date
from pathlib import Path

import pandas as pd

from football_project.ml_1x2.contracts.contracts import MatchPrediction, MatchRequest


class Predictor(Protocol):
    def validate_features(self, input_data: MatchRequest) -> None:
        ...

    def predict(self, row: pd.Series) -> MatchPrediction:
        ...

    def predict_request(
        self,
        input_data: MatchRequest,
        local: str,
        visitante: str,
        fecha: date,
    ) -> MatchPrediction:
        ...