import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.model_selection import GridSearchCV
from sklearn.preprocessing import LabelEncoder
from pathlib import Path
import joblib
import json
from xgboost import XGBClassifier
from sklearn.metrics import accuracy_score, log_loss
from sklearn.model_selection import TimeSeriesSplit

import argparse

DROP_COLUMS = [
    "hora_inicio",
    "temporada",
    "fecha_partido",
    "equipo_local",
    "equipo_visitante",
    "goles_local",
    "goles_visitante",    
    "goles_local_descanso",
    "goles_visitante_descanso",
    "resultado_descanso",
    "goles_esperados_local",
    "goles_esperados_visitante",
    "tiros_local",
    "tiros_visitante",
    "tiros_a_puerta_local",
    "tiros_a_puerta_visitante",
    "faltas_cometidas_local",
    "faltas_cometidas_visitante",
    "corners_local",
    "corners_visitante",
    "tarjetas_amarillas_local",
    "tarjetas_amarillas_visitante",
    "tarjetas_rojas_local",
    "tarjetas_rojas_visitante"
]

TARGET = "resultado_final"




def prepare(df, test_size=0.2, min_matches=3): 
    d = df.copy()
    
    d = d[d["partidos_temporada_local_pre"] >= min_matches]
    
    d["fecha_partido"] = pd.to_datetime(d["fecha_partido"])
    d = d.sort_values(by="fecha_partido").reset_index(drop=True)
    fecha_corte = d["fecha_partido"].quantile(1 - test_size)
    fecha_corte = pd.to_datetime(fecha_corte)
    
    le = LabelEncoder().fit(d[TARGET])
    
    train = d[d["fecha_partido"] <= fecha_corte]
    test = d[d["fecha_partido"] > fecha_corte]
    
    X_train = train.drop(columns=DROP_COLUMS + [TARGET])
    y_train = le.transform(train[TARGET])
    X_test = test.drop(columns=DROP_COLUMS + [TARGET])
    y_test = le.transform(test[TARGET])
    
    return X_train, X_test, y_train, y_test

def train(df, name, version, param_grid, modelo="xgb", min_matches=3, random_state=42, test_size=0.2):
    X_train, X_test, y_train, y_test = prepare(df, test_size, min_matches)
    
    categorical = [c for c in X_train.columns if c not in X_train.select_dtypes(include=["number"]).columns]
    numerical = [c for c in X_train.columns if c not in categorical]
    
    if modelo == "xgb":
        preprocessor_xgb = ColumnTransformer([
            ("numerical", StandardScaler(), numerical),
            ("categorical", Pipeline([
                ("onehot", OneHotEncoder(handle_unknown="ignore"))
            ]), categorical),
        ])
        pipeline = Pipeline([
            ("preprocessor", preprocessor_xgb),
            ("classifier", XGBClassifier(random_state=random_state))
        ])
        grid_search = GridSearchCV(pipeline, param_grid, cv=TimeSeriesSplit(n_splits=5), scoring="accuracy", n_jobs=-1)
    grid_search.fit(X_train, y_train)
    
    preds = grid_search.predict(X_test)
    probs = grid_search.predict_proba(X_test)
    
    X_full = pd.concat([X_train, X_test], axis=0)
    y_full = pd.concat([
        pd.Series(y_train, index=X_train.index),
        pd.Series(y_test, index=X_test.index)
    ])
    final_model = grid_search.best_estimator_.fit(X_full, y_full)
    
    results = {
        "Name": name,
        "version": version,
        "class_labels": list(LabelEncoder().fit(df[TARGET]).classes_),
        "feature_columns": [c for c in df.columns if c not in DROP_COLUMS + [TARGET]],
        "categorical_columns": categorical,
        "n_train": len(X_train),
        "n_test": len(X_test),
        "test_size": test_size,
        "cv_acc": grid_search.best_score_,
        "test_acc": accuracy_score(y_test, preds),
        "test_logloss": log_loss(y_test, probs),
        "best_params": grid_search.best_params_,
        "min_matches" : min_matches,
        "model": final_model
        
    }
    return results

def save_bundle(results, output_path: Path):
    
    model_path = output_path / "model.joblib"
    manifest_path = output_path / "manifest.json"
    model_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(results["model"], model_path)
    manifest = create_manifest(results, output_path)
    with open(manifest_path, "w") as f:      
        json.dump(manifest, f, indent=4)   
        
def create_manifest(results, output_path: Path):
    manifest = {
        "name": results["Name"],
        "version": results["version"],
        "model_type": results["model"].named_steps["classifier"].__class__.__name__,
        "artifact": str((output_path / "model.joblib").relative_to(Path.cwd())),
        "target": TARGET,
        "class_labels": results["class_labels"],
        "feature_columns": results["feature_columns"],
        "categorical_columns": results["categorical_columns"],
        "filter": {
            "column": "partidos_temporada_local_pre",
            "operator": ">=",
            "min_value": results["min_matches"]
        },
        "split": {
            "strategy": "temporal",
            "test_size": 0.2,
        },
        "training": {
            "cross_validation": "TimeSeriesSplit(n_splits=5)",
            "scoring": "accuracy",
            "best_params": results["best_params"]
        },
        "metrics": {
            "cv_accuracy": results["cv_acc"],
            "test_accuracy": results["test_acc"],
            "test_log_loss": results["test_logloss"]
        }
    }
    return manifest


def run():
    parser = argparse.ArgumentParser(description="Train a model for LaLiga match prediction.")
    parser.add_argument("--input", required=False, type=Path, default=Path.cwd() / "data" / "processed" / "laliga_features.csv", help="Path to the input CSV file.")
    parser.add_argument("--output", required=False, type=Path, default=Path.cwd() / "models", help="Path (only directory) to save the trained model and manifest.")
    parser.add_argument("--name", required=True, type=str, help="Name of the model.")
    parser.add_argument("--random_state", required=False, type=int, default=42, help="Random state for reproducibility.")
    parser.add_argument("--test_size", required=False, type=float, default=0.2, help="Proportion of the dataset to include in the test split.")
    parser.add_argument("--version", required=False, type=str, default="1.0.0", help="Version of the model.")
    args = parser.parse_args()
    df = pd.read_csv(args.input)
    

    # por ahora dejo este param grid fijo, pero se puede hacer que sea un argumento de entrada
    xgb_param_grid = {
        "classifier__n_estimators": [120],
        "classifier__max_depth": [5],
        "classifier__min_child_weight": [38],
        "classifier__subsample": [0.7],
        "classifier__colsample_bytree": [0.55],
        "classifier__reg_lambda": [0.4],
        "classifier__learning_rate": [0.05],
        "classifier__reg_alpha": [0.001],
        "classifier__gamma": [5],
    }
    
    results = train(df, args.name, args.version, xgb_param_grid, random_state=args.random_state, test_size=args.test_size)
    save_bundle(results, args.output)
    
    
if __name__ == "__main__":
    run()
    
    
    
    
    
    