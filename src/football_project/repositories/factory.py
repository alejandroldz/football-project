"""Único lugar donde se elige el medio de los datos (DATABASE_PROVIDER): carpeta, R2 o memoria."""
from pathlib import Path
from types import SimpleNamespace

from dotenv import load_dotenv

from football_project.repositories import folder, memory, r2
from football_project.repositories.config import DatabaseConfig
from football_project.repositories.datos import Datos
from football_project.repositories.interfaces.match_repository import MatchRepository
from football_project.repositories.interfaces.model_repository import ModelRepository
from football_project.repositories.interfaces.next_matches_repository import (
    NextMatchesRepository,
)
from football_project.repositories.interfaces.prediction_history_repository import (
    PredictionHistoryRepository,
)
from football_project.repositories.interfaces.state_repository import StateRepository
from football_project.repositories.modelos import CARPETAS
from football_project.repositories.stores.memory import MemoryStore
from football_project.repositories.stores.r2_client import R2Client

load_dotenv()

CLAVE_PROXIMOS = "data/next/next_matches.csv"
CLAVE_HISTORIAL = "data/history/predictions.csv"
CARPETA_ESTADO = "data"


def _medio(provider: str | None, root: str | Path = ".", client=None, memoria=None):
    """Clases del medio elegido y lo que necesitan para abrirlo (carpeta, cliente R2 o memoria)."""
    provider = provider or DatabaseConfig.PROVIDER
    if provider == "csv":
        return folder, {"root": root}
    if provider == "r2":
        return r2, {"client": client or R2Client()}
    if provider == "memory":
        return memory, {"store": memoria if memoria is not None else MemoryStore()}
    raise ValueError(f"Unsupported provider: {provider}")


def _clases(modulo):
    prefijo = {folder: "Folder", r2: "R2", memory: "Memory"}[modulo]
    return SimpleNamespace(**{
        nombre: getattr(modulo, f"{prefijo}{clase}Repository")
        for nombre, clase in {
            "partidos": "Match", "proximos": "NextMatches", "historial": "PredictionHistory",
            "estado": "State", "modelo": "Model",
        }.items()
    })


def _ruta(ruta: str) -> str:
    """Las rutas de datos son relativas al repositorio."""
    ruta = Path(ruta)
    if ruta.is_absolute() or ".." in ruta.parts:
        raise ValueError("Las rutas de datos deben ser relativas al repositorio")
    return ruta.as_posix()


def create_repository(path: str | Path | None = None, provider: str | None = None, **medio) -> MatchRepository:
    modulo, opciones = _medio(provider, **medio)
    return _clases(modulo).partidos(str(path or DatabaseConfig.PATH), **opciones)


def create_next_matches_repository(provider: str | None = None, **medio) -> NextMatchesRepository:
    modulo, opciones = _medio(provider, **medio)
    return _clases(modulo).proximos(CLAVE_PROXIMOS, **opciones)


def create_prediction_history_repository(provider: str | None = None, **medio) -> PredictionHistoryRepository:
    modulo, opciones = _medio(provider, **medio)
    return _clases(modulo).historial(CLAVE_HISTORIAL, **opciones)


def create_state_repository(provider: str | None = None, **medio) -> StateRepository:
    modulo, opciones = _medio(provider, **medio)
    return _clases(modulo).estado(CARPETA_ESTADO, **opciones)


def create_model_repository(modelo: str, provider: str | None = None, **medio) -> ModelRepository:
    """Repositorio de un modelo entrenado, por identificador (ver `repositories.modelos`)."""
    modulo, opciones = _medio(provider, **medio)
    return _clases(modulo).modelo(CARPETAS[modelo], **opciones)


def create_raw_repository(provider: str | None = None, **medio) -> MatchRepository:
    from football_project.dataset.config import DatasetConfig

    return create_repository(_ruta(DatasetConfig.OUTPUT_RAW), provider, **medio)


def create_datos(provider: str | None = None, root: str | Path = ".", client=None, memoria=None) -> Datos:
    """Todos los repositorios de datos, del mismo medio.

    `root` (carpeta) contiene data/ y models/; `client` es el cliente R2; `memoria` el almacén en memoria.
    """
    from football_project.dataset.config import DatasetConfig

    modulo, opciones = _medio(provider, root, client, memoria)
    clases = _clases(modulo)
    return Datos(
        raw=clases.partidos(_ruta(DatasetConfig.OUTPUT_RAW), **opciones),
        elo=clases.partidos(_ruta(DatasetConfig.OUTPUT_ELO), **opciones),
        features=clases.partidos(_ruta(DatasetConfig.OUTPUT_FEATURES), **opciones),
        proximos=clases.proximos(CLAVE_PROXIMOS, **opciones),
        estado=clases.estado(CARPETA_ESTADO, **opciones),
        historial=clases.historial(CLAVE_HISTORIAL, **opciones),
        modelos=lambda modelo: clases.modelo(CARPETAS[modelo], **opciones),
    )
