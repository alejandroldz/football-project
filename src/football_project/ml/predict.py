from football_project.ml.contracts.contracts import MatchPrediction, MatchRequest
import joblib
from pathlib import Path
import pandas as pd
from datetime import date
import json

def load_bundle(model_path: str | Path, manifest_path: str | Path) -> tuple:
    try:
        model_path = Path(model_path)
        if not model_path.exists():
            raise FileNotFoundError(f"Model file not found at {model_path}")
        model = joblib.load(model_path)
        manifest_path = Path(manifest_path)
        if not manifest_path.exists():
            raise FileNotFoundError(f"Manifest file not found at {manifest_path}")
        with open(manifest_path, "r") as f:
            manifest = json.load(f)
        return model, manifest
    except Exception as e:
        raise RuntimeError(f"Error loading bundle: {e}")
    
    
def validate_features(manifest: dict, input_data: MatchRequest) -> None:
    expected = manifest["feature_columns"]
    received = list(input_data.model_dump().keys())

    missing = set(expected) - set(received)
    extra = set(received) - set(expected)

    if missing or extra:
        raise ValueError(
            f"Feature mismatch. Missing: {missing}, Extra: {extra}"
        )    
    if received != expected:
        raise ValueError(
            f"Feature order mismatch. Expected: {expected}, Received: {received}"
        )
        
    
def predict(model, manifest: pd.DataFrame, input_data: MatchRequest, local: str, visitante: str, fecha: date) -> MatchPrediction:
    validate_features(manifest, input_data)
    
    df_input = pd.DataFrame([input_data.model_dump()], columns=manifest["feature_columns"])
    prediction = model.predict(df_input)
    prediction_proba = model.predict_proba(df_input)
    
    class_labels = manifest["class_labels"]
    if len(class_labels) != len(prediction_proba[0]):
        raise ValueError("Mismatch between class labels and prediction probabilities")
    probabilities = dict(zip(class_labels, prediction_proba[0]))
    label = class_labels[prediction[0]]
    
    return MatchPrediction(
        local = local,
        visitante = visitante,
        fecha = fecha,
        probabilidad_local = probabilities.get("H", 0.0),
        probabilidad_empate = probabilities.get("D", 0.0),
        probabilidad_visitante = probabilities.get("A", 0.0),
        prediction = label
    )
        
 

if __name__ == "__main__":
    raiz = Path.cwd()
    model_path = Path(raiz) / "models" / "model.joblib"
    manifest_path = Path(raiz) / "models" / "manifest.json"
    
    model, manifest = load_bundle(model_path, manifest_path)
    
    
    csv = pd.read_csv(Path(raiz) / "data" / "processed" / "laliga_features.csv")
    data = csv.tail(10)
    for index, row in data.iterrows():
        data = row[manifest["feature_columns"]] 
        input_data = MatchRequest(**data.to_dict())
        local = row["equipo_local"]
        visitante = row["equipo_visitante"]
        fecha = row["fecha_partido"]
        prediction_result = predict(model, manifest, input_data, local, visitante, fecha)
        print(prediction_result)
    
    
    