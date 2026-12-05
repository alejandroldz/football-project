import argparse
import logging
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd

from football_project.ml_1x2.predictor import cargar_predictor
from football_project.repositories.factory import create_datos

logger = logging.getLogger(__name__)


def run():
    parser = argparse.ArgumentParser(
        description="Predice los proximos partidos de LaLiga."
    )
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--guardar", action="store_true", help="Guarda las predicciones en el historial.")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s - %(message)s")
    datos = create_datos()
    predict_upcoming_matches(datos, args.limit, guardar=args.guardar)


def predict_upcoming_matches(datos, limit=None, *, guardar=False):
    try:
        matches = datos.proximos.get(limit)
    except FileNotFoundError:
        command = "python -m football_project.next_matches.main"
        if limit is not None:
            command += f" --limite {limit}"
        logger.warning("Genera primero los partidos con %s", command)
        return

    today = datetime.now(ZoneInfo("Europe/Madrid")).date()
    dates = pd.to_datetime(matches["fecha_partido"], errors="coerce")
    matches = matches.loc[dates >= pd.Timestamp(today)]
    if matches.empty:
        logger.warning("No hay partidos próximos en el calendario guardado.")
        return

    predictor = cargar_predictor(datos)
    for _, row in matches.iterrows():
        prediction = predictor.predict(row, guardar=guardar)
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
