"""Los cinco repositorios de memory, uno por tipo."""
from football_project.repositories.implementations.memory.partidos import MemoryMatchRepository
from football_project.repositories.implementations.memory.proximos import MemoryNextMatchesRepository
from football_project.repositories.implementations.memory.historial import MemoryPredictionHistoryRepository
from football_project.repositories.implementations.memory.estado import MemoryStateRepository
from football_project.repositories.implementations.memory.modelos import MemoryModelRepository

__all__ = [
    "MemoryMatchRepository",
    "MemoryNextMatchesRepository",
    "MemoryPredictionHistoryRepository",
    "MemoryStateRepository",
    "MemoryModelRepository",
]
