from football_project.ml.contracts.contracts import MatchPrediction, MatchRequest
from football_project.ml.interface.predictor import Predictor
import joblib
from pathlib import Path
import pandas as pd
from datetime import date
import json


class MatchPredictor(Predictor):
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
        received = list(input_data.model_dump().keys())

        missing = [column for column in expected if column not in received]
        extra = [column for column in received if column not in expected]

        if missing or extra:
            raise ValueError(
                f"Feature mismatch. Missing: {missing}, Extra: {extra}"
            )    
        if received != expected:
            raise ValueError(
                f"Feature order mismatch. Expected: {expected}, Received: {received}"
            )

    def predict(self, row: pd.Series) -> MatchPrediction:
        input_data = MatchRequest(**row[self.manifest["feature_columns"]].to_dict())
        local = row["equipo_local"]
        visitante = row["equipo_visitante"]
        fecha = pd.to_datetime(row["fecha_partido"]).date()
        return self.predict_request(input_data, local, visitante, fecha)

    def predict_request(self, input_data: MatchRequest, local: str, visitante: str, fecha: date) -> MatchPrediction:
        self.validate_features(input_data)

        feature_columns = self.manifest["feature_columns"]
        df_input = pd.DataFrame([input_data.model_dump()], columns=feature_columns)
        prediction = self.model.predict(df_input)
        prediction_proba = self.model.predict_proba(df_input)

        class_labels = self.manifest["class_labels"]
        if len(class_labels) != len(prediction_proba[0]):
            raise ValueError("Mismatch between class labels and prediction probabilities")
        probabilities = dict(zip(class_labels, prediction_proba[0]))
        label = class_labels[int(prediction[0])]
        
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
    model_path = Path(raiz) / "models" / "model.joblib"
    manifest_path = Path(raiz) / "models" / "manifest.json"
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
    
    
    