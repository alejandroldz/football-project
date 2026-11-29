import argparse
import logging
from pathlib import Path

from football_project.ml_goals.config import MODELS_DIR as MODEL_DIR
from football_project.ml_goals.predictor import Predictor
from football_project.repositories.factory import create_next_matches_repository

logger = logging.getLogger(__name__)


def run():
    parser = argparse.ArgumentParser(
        description="Predice los goles de los proximos partidos de LaLiga."
    )
    parser.add_argument("--model-dir", type=Path, default=MODEL_DIR)
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    predictor = Predictor(model_dir=args.model_dir)
    repository = create_next_matches_repository()
    matches = repository.get(args.limit)

    for _, row in matches.iterrows():
        prediction = predictor.predict(row)
        logger.info(
            "%s vs %s: %.2f-%.2f, ambos marcan %.2f, más de 2.5 %.2f, marcador %s",
            prediction.local,
            prediction.visitante,
            prediction.goles_esperados_local,
            prediction.goles_esperados_visitante,
            prediction.probabilidad_ambos_marcan,
            prediction.total_mas["2.5"],
            prediction.marcador_mas_probable,
        )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run()
