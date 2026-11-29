from pathlib import Path

from dotenv import load_dotenv

from football_project.repositories.config import DatabaseConfig
from football_project.repositories.interfaces.match_repository import MatchRepository
from football_project.repositories.interfaces.model_repository import ModelRepository
from football_project.repositories.interfaces.next_matches_repository import (
    NextMatchesRepository,
)
from football_project.repositories.interfaces.prediction_history_repository import (
    PredictionHistoryRepository,
)
from football_project.repositories.providers.csv_next_matches_repository import (
    CsvNextMatchesRepository,
)
from football_project.repositories.providers.csv_prediction_history_repository import (
    CsvPredictionHistoryRepository,
)
from football_project.repositories.providers.csv_repository import CsvMatchRepository
from football_project.repositories.providers.joblib_model_repository import (
    JoblibModelRepository,
)

load_dotenv()


def create_repository(
    provider: str | None = None,
    path: str | Path | None = None,
) -> MatchRepository:
    provider = provider or DatabaseConfig.PROVIDER

    if provider == "csv":
        path = path or DatabaseConfig.PATH
        return CsvMatchRepository(path)

    raise ValueError(f"Unsupported provider: {provider}")


def create_next_matches_repository(
    provider: str | None = None,
    base_dir: str | Path | None = None,
) -> NextMatchesRepository:
    """Devuelve el repositorio de próximos partidos (por defecto CSV en data/next/)."""
    provider = provider or "csv"

    if provider == "csv":
        return CsvNextMatchesRepository(base_dir=base_dir or "data/next")

    raise ValueError(f"Unsupported provider: {provider}")

def create_prediction_history_repository(
    provider: str | None = None,
    base_dir: str | Path | None = None,
) -> PredictionHistoryRepository:
    """Devuelve el repositorio del historial de predicciones (por defecto CSV en data/history/)."""
    provider = provider or "csv"

    if provider == "csv":
        return CsvPredictionHistoryRepository(base_dir=base_dir or "data/history")

    raise ValueError(f"Unsupported provider: {provider}")


def create_model_repository(
    base_dir: str | Path,
    provider: str | None = None,
) -> ModelRepository:
    """Devuelve el repositorio de un modelo entrenado (por defecto joblib + manifest.json)."""
    provider = provider or "joblib"

    if provider == "joblib":
        return JoblibModelRepository(base_dir)

    raise ValueError(f"Unsupported provider: {provider}")
