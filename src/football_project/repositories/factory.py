from pathlib import Path

from dotenv import load_dotenv

from football_project.repositories.config import DatabaseConfig
from football_project.repositories.datos import Datos
from football_project.repositories.interfaces.blob_store import BlobStore
from football_project.repositories.interfaces.match_repository import MatchRepository
from football_project.repositories.interfaces.model_repository import ModelRepository
from football_project.repositories.interfaces.next_matches_repository import (
    NextMatchesRepository,
)
from football_project.repositories.interfaces.prediction_history_repository import (
    PredictionHistoryRepository,
)
from football_project.repositories.interfaces.state_repository import StateRepository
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
from football_project.repositories.providers.store_state_repository import (
    StoreStateRepository,
)
from football_project.repositories.stores.local import LocalStore
from football_project.repositories.stores.r2 import R2Store

load_dotenv()


def create_store(provider: str | None = None, root: str | Path = ".") -> BlobStore:
    """Almacén de objetos: carpeta local (csv) o Cloudflare R2 (r2)."""
    provider = provider or DatabaseConfig.PROVIDER
    if provider == "csv":
        return LocalStore(root)
    if provider == "r2":
        return R2Store(R2Repository())
    raise ValueError(f"Unsupported provider: {provider}")


def create_repository(
    provider: str | None = None,
    path: str | Path | None = None,
    store: BlobStore | None = None,
) -> MatchRepository:
    return CsvMatchRepository(store or create_store(provider), path or DatabaseConfig.PATH)


def create_next_matches_repository(
    provider: str | None = None,
    base_dir: str | Path | None = None,
    store: BlobStore | None = None,
) -> NextMatchesRepository:
    """Repositorio de próximos partidos (por defecto data/next/next_matches.csv)."""
    key = Path(base_dir or "data/next") / "next_matches.csv"
    return CsvNextMatchesRepository(store or create_store(provider), key.as_posix())


def create_prediction_history_repository(
    provider: str | None = None,
    base_dir: str | Path | None = None,
    store: BlobStore | None = None,
) -> PredictionHistoryRepository:
    """Repositorio del historial de predicciones (por defecto data/history/predictions.csv)."""
    key = Path(base_dir or "data/history") / "predictions.csv"
    return CsvPredictionHistoryRepository(store or create_store(provider), key.as_posix())


def create_state_repository(
    provider: str | None = None,
    base_dir: str | Path | None = None,
    store: BlobStore | None = None,
) -> StateRepository:
    """Repositorio del estado de la actualización (por defecto data/)."""
    return StoreStateRepository(store or create_store(provider), Path(base_dir or "data").as_posix())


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


def create_raw_repository(provider: str | None = None, root: str | Path = ".") -> MatchRepository:
    """Repositorio del histórico crudo."""
    from football_project.dataset.config import DatasetConfig

    return create_repository(provider, _ruta(DatasetConfig.OUTPUT_RAW), store=create_store(provider, root))


def _ruta(ruta: str) -> Path:
    """Las rutas de datos son relativas al repositorio."""
    ruta = Path(ruta)
    if ruta.is_absolute() or ".." in ruta.parts:
        raise ValueError("Las rutas de datos deben ser relativas al repositorio")
    return ruta


def create_datos(provider: str | None = None, root: str | Path = ".") -> Datos:
    """Único punto donde se eligen los repositorios de datos.

    `root` (solo CSV) es la carpeta de trabajo que contiene data/ y models/.
    Todos los repositorios comparten un único almacén.
    """
    from football_project.dataset.config import DatasetConfig

    store = create_store(provider, root)
    return Datos(
        raw=create_repository(path=_ruta(DatasetConfig.OUTPUT_RAW), store=store),
        elo=create_repository(path=_ruta(DatasetConfig.OUTPUT_ELO), store=store),
        features=create_repository(path=_ruta(DatasetConfig.OUTPUT_FEATURES), store=store),
        proximos=create_next_matches_repository(store=store),
        estado=create_state_repository(store=store),
        historial=create_prediction_history_repository(store=store),
        modelos=lambda carpeta: create_model_repository(Path(root) / carpeta),
    )
