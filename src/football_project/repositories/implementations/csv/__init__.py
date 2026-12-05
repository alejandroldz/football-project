"""Los cinco repositorios de csv, uno por tipo."""
from football_project.repositories.implementations.csv.partidos import CsvMatchRepository
from football_project.repositories.implementations.csv.proximos import CsvNextMatchesRepository
from football_project.repositories.implementations.csv.historial import CsvPredictionHistoryRepository
from football_project.repositories.implementations.csv.estado import CsvStateRepository
from football_project.repositories.implementations.csv.modelos import CsvModelRepository

__all__ = [
    "CsvMatchRepository",
    "CsvNextMatchesRepository",
    "CsvPredictionHistoryRepository",
    "CsvStateRepository",
    "CsvModelRepository",
]
