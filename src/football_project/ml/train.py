from football_project.repositories.factory import create_repository
from football_project.ml.trainers.match_trainer import MatchTrainer
import argparse
from pathlib import Path
import logging
logger = logging.getLogger(__name__)
def run():
    parser = argparse.ArgumentParser(description="Train a model for LaLiga match prediction.")
    parser.add_argument("--input", required=False, type=Path, default=None, help="Optional CSV path override.")
    parser.add_argument("--output", required=False, type=Path, default=Path.cwd() / "models", help="Path (only directory) to save the trained model and manifest.")
    parser.add_argument("--name", required=True, type=str, help="Name of the model.")
    parser.add_argument("--random_state", required=False, type=int, default=42, help="Random state for reproducibility.")
    parser.add_argument("--test_size", required=False, type=float, default=0.2, help="Proportion of the dataset to include in the test split.")
    parser.add_argument("--version", required=False, type=str, default="1.0.0", help="Version of the model.")
    args = parser.parse_args()
    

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
    
    trainer = MatchTrainer(name=args.name, version=args.version)
    
    repository = create_repository(path=args.input)
    results = trainer.train_from_repository(
        repository,
        xgb_param_grid,
        random_state=args.random_state,
        test_size=args.test_size,
    )
    trainer.save_bundle(results, args.output)
    logger.info("Modelo guardado en %s", args.output)
    logger.info(
        "Métricas: accuracy=%.4f, log_loss=%.4f",
        results["test_acc"],
        results["test_logloss"],
    )
    
    
if __name__ == "__main__":
    run()
    
    
    
    
    
    
    