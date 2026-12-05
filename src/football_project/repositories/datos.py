from collections.abc import Callable
from dataclasses import dataclass

from football_project.repositories.interfaces.match_repository import MatchRepository
from football_project.repositories.interfaces.model_repository import ModelRepository
from football_project.repositories.interfaces.next_matches_repository import (
    NextMatchesRepository,
)
from football_project.repositories.interfaces.prediction_history_repository import (
    PredictionHistoryRepository,
)
from football_project.repositories.interfaces.state_repository import StateRepository


@dataclass
class Datos:
    """Repositorios de datos de la actualización: la lógica solo recibe esto."""

    raw: MatchRepository
    elo: MatchRepository
    features: MatchRepository
    proximos: NextMatchesRepository
    estado: StateRepository
    historial: PredictionHistoryRepository
    modelo: Callable[[str], ModelRepository]
    version_publicada: str | None = None
