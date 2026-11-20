import argparse
import json
import logging
from pathlib import Path

from football_project.loader import load
from football_project.metrics import compute_metrics
from football_project.validate import validate

logging.basicConfig(level=logging.INFO, format="%(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Valida y resume partidos de LaLiga."
    )
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument(
        "--model-dir",
        type=Path,
        help="Directorio del modelo para inferir sobre la última fila válida.",
    )
    parser.add_argument(
        "--train",
        action="store_true",
        help="Entrena y guarda un modelo antes de inferir.",
    )
    return parser


def save_quality_report(output: Path, data, validos, errores, metrics) -> None:
    quality = {
        "filas_totales": int(len(data)),
        "filas_validas": int(len(validos)),
        "filas_invalidas": int(len(errores)),
        "goles_totales": int(
            validos["goles_local"].sum() + validos["goles_visitante"].sum()
        ),
        "goles_por_partido": (
            0.0 if validos.empty else float(metrics["goles_por_partido"])
        ),
    }
    quality_path = output.parent / "calidad_datos.json"
    quality_path.write_text(
        json.dumps(quality, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    logger.info("Métricas de calidad guardadas en: %s", quality_path)


def train_model(validos, model_dir: Path) -> None:
    from football_project.ml.trainers.match_trainer import (
        DEFAULT_PARAM_GRID,
        MatchTrainer,
    )

    trainer = MatchTrainer(name="XGB", version="1.0.0")
    results = trainer.train(validos, DEFAULT_PARAM_GRID)
    trainer.save_bundle(results, model_dir)
    logger.info("Modelo guardado en: %s", model_dir)


def predict_last_match(validos, model_dir: Path) -> None:
    from football_project.ml.predictors.match_predictor import MatchPredictor

    predictor = MatchPredictor(
        model_dir / "model.joblib",
        model_dir / "manifest.json",
    )
    prediction = predictor.predict(validos.iloc[-1])
    logger.info("Inferencia: %s", prediction.model_dump())


def main() -> None:
    args = create_parser().parse_args()
    model_dir = args.model_dir or Path("models")

    data = load(args.input)
    validos, errores = validate(data)
    metrics = compute_metrics(validos)

    logger.info("Filas totales: %d", len(data))
    logger.info("Filas válidas: %d", len(validos))
    logger.info("Filas inválidas: %d", len(errores))
    logger.info("Resultados:\n%s", metrics["resultados"].to_string(index=False))
    logger.info(
        "Goles por equipo:\n%s",
        metrics["goles_por_equipo"].head(3).to_string(index=False),
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    validos.to_csv(args.output, index=False, encoding="utf-8-sig")
    logger.info("Archivo limpio guardado en: %s", args.output)

    save_quality_report(args.output, data, validos, errores, metrics)

    if args.train:
        train_model(validos, model_dir)

    if args.model_dir or args.train:
        predict_last_match(validos, model_dir)


if __name__ == "__main__":
    main()