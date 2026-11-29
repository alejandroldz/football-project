import argparse
import logging
from pathlib import Path

from football_project.ml_1x2.predictor import Predictor
from football_project.repositories.factory import create_next_matches_repository

logger = logging.getLogger(__name__)


def run():
    parser = argparse.ArgumentParser(
        description="Predice los proximos partidos de LaLiga."
    )
    parser.add_argument("--model", type=Path, default=Path("models/model.joblib"))
    parser.add_argument("--manifest", type=Path, default=Path("models/manifest.json"))
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--guardar", action="store_true", help="Guarda las predicciones en el historial.")
    args = parser.parse_args()

    predictor = Predictor(model_path=args.model, manifest_path=args.manifest)
    repository = create_next_matches_repository()
    matches = repository.get(args.limit)

    for _, row in matches.iterrows():
        prediction = predictor.predict(row, guardar=args.guardar)
        logger.info(
            "%s vs %s: %s (%.2f/%.2f/%.2f)",
            prediction.local,
            prediction.visitante,
            prediction.prediction,
            prediction.probabilidad_local,
            prediction.probabilidad_empate,
            prediction.probabilidad_visitante,
        )


if __name__ == "__main__":
    run()
