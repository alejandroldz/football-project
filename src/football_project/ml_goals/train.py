import argparse
import logging
from pathlib import Path

from football_project.ml_goals.config import MODEL_NAME, MODELS_DIR
from football_project.ml_goals.trainer import Trainer
from football_project.repositories.factory import create_model_repository, create_repository

logger = logging.getLogger(__name__)


def run():
    parser = argparse.ArgumentParser(description="Train the goals model for LaLiga match prediction.")
    parser.add_argument("--input", required=False, type=Path, default=None, help="Optional CSV path override.")
    parser.add_argument("--output", required=False, type=Path, default=MODELS_DIR, help="Directory to save the trained model and manifest.")
    parser.add_argument("--name", required=False, type=str, default=MODEL_NAME, help="Name of the model.")
    parser.add_argument("--random_state", required=False, type=int, default=42, help="Random state for reproducibility.")
    parser.add_argument("--test_size", required=False, type=float, default=0.2, help="Proportion of the dataset to include in the test split.")
    parser.add_argument("--version", required=False, type=str, default="1.0.0", help="Version of the model.")
    parser.add_argument("--sin_cuotas", action="store_true", help="Train the model without bookmaker odds.")
    args = parser.parse_args()

    trainer = Trainer(name=args.name, version=args.version, con_cuotas=not args.sin_cuotas)
    repository = create_repository(path=args.input)
    results = trainer.train_from_repository(
        repository,
        random_state=args.random_state,
        test_size=args.test_size,
    )
    trainer.save_bundle(results, create_model_repository(args.output))
    logger.info("Modelo guardado en %s", args.output)
    logger.info("Métricas: %s (referencia: %s)", results["metrics"], results["baseline"])


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run()
