import json
from datetime import date
from pathlib import Path

import joblib
import pandas as pd

from football_project.ml_1x2.contracts.contracts import MatchPrediction, MatchRequest


class MatchPredictor:
    def __init__(self, model_path: str | Path, manifest_path: str | Path):
        self.model, self.manifest = self.load_bundle(model_path, manifest_path)

    def load_bundle(self, model_path: str | Path, manifest_path: str | Path) -> tuple:
        model_path = Path(model_path)
        manifest_path = Path(manifest_path)
        if not model_path.is_file():
            raise FileNotFoundError(f"Model file not found at {model_path}")
        if not manifest_path.is_file():
            raise FileNotFoundError(f"Manifest file not found at {manifest_path}")

        try:
            model = joblib.load(model_path)
            with manifest_path.open("r", encoding="utf-8") as file:
                manifest = json.load(file)
        except Exception as error:
            raise RuntimeError(f"Error loading bundle: {error}") from error
        return model, manifest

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
        
 

if __name__ == "__main__":
    raiz = Path.cwd()
    model_path = raiz / "models" / "model.joblib"
    manifest_path = raiz / "models" / "manifest.json"
    predictor = MatchPredictor(model_path=model_path, manifest_path=manifest_path)
    
    csv = pd.read_csv(Path(raiz) / "data" / "processed" / "laliga_features.csv")
    data = csv.tail(10)
    for index, row in data.iterrows():
        prediction = predictor.predict(row)
        print(f"Predicción para el partido {prediction.local} vs {prediction.visitante} el {prediction.fecha}:")
        print(f"Probabilidad Local: {prediction.probabilidad_local:.2f}")
        print(f"Probabilidad Empate: {prediction.probabilidad_empate:.2f}")
        print(f"Probabilidad Visitante: {prediction.probabilidad_visitante:.2f}")
        print(f"Predicción: {prediction.prediction}")
        print("-" * 50)
    
    
    