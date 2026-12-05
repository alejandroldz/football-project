"""Los cinco repositorios de r2, uno por tipo."""
from football_project.repositories.implementations.r2.partidos import R2MatchRepository
from football_project.repositories.implementations.r2.proximos import R2NextMatchesRepository
from football_project.repositories.implementations.r2.historial import R2PredictionHistoryRepository
from football_project.repositories.implementations.r2.estado import R2StateRepository
from football_project.repositories.implementations.r2.modelos import R2ModelRepository

__all__ = [
    "R2MatchRepository",
    "R2NextMatchesRepository",
    "R2PredictionHistoryRepository",
    "R2StateRepository",
    "R2ModelRepository",
]
