from pathlib import Path

from dotenv import load_dotenv

from football_project.repositories.config import DatabaseConfig
from football_project.repositories.interfaces.match_repository import MatchRepository
from football_project.repositories.datos import Datos
from football_project.repositories.interfaces.state_repository import StateRepository
from football_project.repositories.providers.csv_state_repository import CsvStateRepository
from football_project.repositories.providers.r2_state_repository import R2StateRepository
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

from football_project.repositories.providers.r2 import R2Repository
from football_project.repositories.providers.r2_match_repository import R2MatchRepository
from football_project.repositories.providers.r2_next_matches_repository import R2NextMatchesRepository
from football_project.repositories.providers.r2_prediction_history_repository import R2PredictionHistoryRepository

load_dotenv()


def create_repository(
    provider: str | None = None,
    path: str | Path | None = None,
) -> MatchRepository:
    provider = provider or DatabaseConfig.PROVIDER

    if provider == "csv":
        path = path or DatabaseConfig.PATH
        return CsvMatchRepository(path)

    if provider == "r2":
        return R2MatchRepository(path or DatabaseConfig.PATH, R2Repository())

    raise ValueError(f"Unsupported provider: {provider}")


def create_next_matches_repository(
    provider: str | None = None,
    base_dir: str | Path | None = None,
) -> NextMatchesRepository:
    """Devuelve el repositorio de próximos partidos (por defecto CSV en data/next/)."""
    provider = provider or DatabaseConfig.PROVIDER

    if provider == "csv":
        return CsvNextMatchesRepository(base_dir=base_dir or "data/next")
    if provider == "r2":
        return R2NextMatchesRepository(base_dir or "data/next", R2Repository())

    raise ValueError(f"Unsupported provider: {provider}")

def create_prediction_history_repository(
    provider: str | None = None,
    base_dir: str | Path | None = None,
) -> PredictionHistoryRepository:
    """Devuelve el repositorio del historial de predicciones (por defecto CSV en data/history/)."""
    provider = provider or DatabaseConfig.PROVIDER

    if provider == "csv":
        return CsvPredictionHistoryRepository(base_dir=base_dir or "data/history")
    if provider == "r2":
        return R2PredictionHistoryRepository(base_dir or "data/history", R2Repository())

    raise ValueError(f"Unsupported provider: {provider}")


def create_model_repository(
    base_dir: str | Path,
    provider: str | None = None,
    *,
    model_path: str | Path | None = None,
    manifest_path: str | Path | None = None,
) -> ModelRepository:
    """Devuelve el repositorio de un modelo entrenado (por defecto joblib + manifest.json)."""
    provider = provider or "joblib"

    if provider == "joblib":
        return JoblibModelRepository(base_dir, model_path=model_path, manifest_path=manifest_path)

    raise ValueError(f"Unsupported provider: {provider}")


def create_state_repository(
    provider: str | None = None,
    base_dir: str | Path | None = None,
) -> StateRepository:
    """Devuelve el repositorio del estado de la actualización (por defecto CSV en data/)."""
    provider = provider or DatabaseConfig.PROVIDER

    if provider == "csv":
        return CsvStateRepository(base_dir or "data")
    if provider == "r2":
        return R2StateRepository(base_dir or "data", R2Repository())

    raise ValueError(f"Unsupported provider: {provider}")


def create_datos(provider: str | None = None) -> Datos:
    """Único punto donde se eligen los repositorios de datos."""
    from football_project.dataset.config import DatasetConfig

    return Datos(
        raw=create_repository(provider, DatasetConfig.OUTPUT_RAW),
        elo=create_repository(provider, DatasetConfig.OUTPUT_ELO),
        features=create_repository(provider, DatasetConfig.OUTPUT_FEATURES),
        proximos=create_next_matches_repository(provider),
        estado=create_state_repository(provider),
    )
