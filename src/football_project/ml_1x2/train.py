from football_project.repositories.factory import create_repository
from football_project.ml_1x2.trainer import Trainer
import argparse
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def run():
    parser = argparse.ArgumentParser(description="Train a model for LaLiga match prediction.")
    parser.add_argument("--input", required=False, type=Path, default=None, help="Optional CSV path override.")
    parser.add_argument("--output", required=False, type=Path, default=Path("models"), help="Directory to save the trained model and manifest.")
    parser.add_argument("--name", required=True, type=str, help="Name of the model.")
    parser.add_argument("--random_state", required=False, type=int, default=42, help="Random state for reproducibility.")
    parser.add_argument("--test_size", required=False, type=float, default=0.2, help="Proportion of the dataset to include in the test split.")
    parser.add_argument("--version", required=False, type=str, default="1.0.0", help="Version of the model.")
    args = parser.parse_args()

    trainer = Trainer(name=args.name, version=args.version)
    output = args.output

    repository = create_repository(path=args.input)
    results = trainer.train_from_repository(
        repository,
        random_state=args.random_state,
        test_size=args.test_size,
    )
    trainer.save_bundle(results, output)
    logger.info("Modelo guardado en %s", output)
    logger.info(
        "Métricas: accuracy=%.4f, log_loss=%.4f",
        results["test_acc"],
        results["test_logloss"],
    )


if __name__ == "__main__":
    run()
