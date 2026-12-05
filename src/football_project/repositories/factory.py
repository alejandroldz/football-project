"""Único lugar donde se elige el medio de los datos (DATABASE_PROVIDER): carpeta, R2 o memoria."""
import os
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path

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
from football_project.repositories.snapshot import SnapshotStore
from football_project.repositories.stores.memory import MemoryStore
from football_project.repositories.stores.r2_client import R2Client

CLAVE_PROXIMOS = "data/next/next_matches.csv"
CLAVE_HISTORIAL = "data/history/predictions.csv"
CARPETA_ESTADO = "data"


@dataclass
class Medio:
    """Los cinco repositorios de un medio: cada campo abre uno a partir de su ruta."""

    partidos: Callable[..., MatchRepository]
    proximos: Callable[..., NextMatchesRepository]
    historial: Callable[..., PredictionHistoryRepository]
    estado: Callable[..., StateRepository]
    modelo: Callable[..., ModelRepository]


def _carpeta(root) -> Medio:
    return Medio(
        partidos=partial(folder.FolderMatchRepository, root=root),
        proximos=partial(folder.FolderNextMatchesRepository, root=root),
        historial=partial(folder.FolderPredictionHistoryRepository, root=root),
        estado=partial(folder.FolderStateRepository, root=root),
        modelo=partial(folder.FolderModelRepository, root=root),
    )


def _r2(client) -> Medio:
    return Medio(
        partidos=partial(r2.R2MatchRepository, client=client),
        proximos=partial(r2.R2NextMatchesRepository, client=client),
        historial=partial(r2.R2PredictionHistoryRepository, client=client),
        estado=partial(r2.R2StateRepository, client=client),
        modelo=partial(r2.R2ModelRepository, client=client),
    )


def _memoria(store) -> Medio:
    return Medio(
        partidos=partial(memory.MemoryMatchRepository, store=store),
        proximos=partial(memory.MemoryNextMatchesRepository, store=store),
        historial=partial(memory.MemoryPredictionHistoryRepository, store=store),
        estado=partial(memory.MemoryStateRepository, store=store),
        modelo=partial(memory.MemoryModelRepository, store=store),
    )


def create_medio(provider: str | None = None, root: str | Path = ".", client=None, memoria=None) -> Medio:
    """Elige el medio según DATABASE_PROVIDER: csv (carpeta `root`), r2 o memory."""
    provider = provider or DatabaseConfig.PROVIDER
    if provider == "csv":
        return _carpeta(root)
    if provider == "r2":
        return _r2(client or R2Client())
    if provider == "memory":
        return _memoria(memoria if memoria is not None else MemoryStore())
    raise ValueError(f"Unsupported provider: {provider}")


def create_snapshot_store() -> SnapshotStore | None:
    """Dónde se publican las versiones (R2). Sin R2 configurado no hay snapshot."""
    if os.getenv("R2_BUCKET") or os.getenv("RENDER"):
        return SnapshotStore(R2Client(prefix=""))
    return None


def _ruta(ruta: str) -> str:
    """Las rutas de datos son relativas al repositorio."""
    ruta = Path(ruta)
    if ruta.is_absolute() or ".." in ruta.parts:
        raise ValueError("Las rutas de datos deben ser relativas al repositorio")
    return ruta.as_posix()


def create_repository(path: str | Path | None = None, provider: str | None = None, **medio) -> MatchRepository:
    return create_medio(provider, **medio).partidos(str(path or DatabaseConfig.PATH))


def create_model_repository(modelo: str, provider: str | None = None, **medio) -> ModelRepository:
    """Repositorio de un modelo entrenado, por identificador (ver `repositories.modelos`)."""
    return create_medio(provider, **medio).modelo(CARPETAS[modelo])


def create_datos(provider: str | None = None, root: str | Path = ".", client=None, memoria=None) -> Datos:
    """Todos los repositorios de datos, del mismo medio y el mismo cliente.

    `root` (carpeta) contiene data/ y models/; `client` es el cliente R2; `memoria` el almacén en memoria.
    """
    from football_project.dataset.config import DatasetConfig

    medio = create_medio(provider, root, client, memoria)
    return Datos(
        raw=medio.partidos(_ruta(DatasetConfig.OUTPUT_RAW)),
        elo=medio.partidos(_ruta(DatasetConfig.OUTPUT_ELO)),
        features=medio.partidos(_ruta(DatasetConfig.OUTPUT_FEATURES)),
        proximos=medio.proximos(CLAVE_PROXIMOS),
        estado=medio.estado(CARPETA_ESTADO),
        historial=medio.historial(CLAVE_HISTORIAL),
        modelos=lambda modelo: medio.modelo(CARPETAS[modelo]),
    )
