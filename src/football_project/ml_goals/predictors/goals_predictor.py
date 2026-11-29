from datetime import date

import numpy as np
import pandas as pd

from football_project.ml_goals import scoreline
from football_project.ml_goals.contracts.contracts import GoalsPrediction, GoalsRequest
from football_project.ml_goals.trainers.goals_trainer import goles_esperados
from football_project.repositories.interfaces.model_repository import ModelRepository


class GoalsPredictor:
    def __init__(self, repository: ModelRepository):
        self.model, self.manifest = repository.load()

    def validate_features(self, input_data: GoalsRequest) -> None:
        expected = self.manifest["feature_columns"]
        received = list(input_data.model_dump(exclude_unset=True).keys())

        missing = [column for column in expected if column not in received]

        if missing:
            raise ValueError(f"Feature mismatch. Missing: {missing}")

    def predict(self, row: pd.Series) -> GoalsPrediction:
        columnas = self.manifest["feature_columns"]
        features = {c: (None if pd.isna(row[c]) else row[c]) for c in columnas if c in row.index}
        input_data = GoalsRequest(**features)
        local = row["equipo_local"]
        visitante = row["equipo_visitante"]
        fecha = pd.to_datetime(row["fecha_partido"]).date()
        return self.predict_request(input_data, local, visitante, fecha)

    def predict_request(self, input_data: GoalsRequest, local: str, visitante: str, fecha: date) -> GoalsPrediction:
        self.validate_features(input_data)

        df_input = pd.DataFrame([input_data.model_dump()], columns=self.manifest["feature_columns"], dtype=float)
        lh = goles_esperados(self.model["local"], df_input)
        la = goles_esperados(self.model["visitante"], df_input)
        m = scoreline.matriz(lh, la)
        mk = scoreline.mercados(m)
        i, j = np.unravel_index(m[0].argmax(), m[0].shape)

        return GoalsPrediction(
            local=local,
            visitante=visitante,
            fecha=fecha,
            goles_esperados_local=float(lh[0]),
            goles_esperados_visitante=float(la[0]),
            probabilidad_ambos_marcan=float(mk["ambos_marcan"][0]),
            total_mas={str(l): float(p[0]) for l, p in mk["total_mas"].items()},
            local_mas={str(l): float(p[0]) for l, p in mk["local_mas"].items()},
            visitante_mas={str(l): float(p[0]) for l, p in mk["visitante_mas"].items()},
            marcador_mas_probable=f"{i}-{j}",
            probabilidad_marcador=float(m[0, i, j]),
        )
