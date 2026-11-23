from pathlib import Path

from dotenv import load_dotenv

from football_project.repositories.config import DatabaseConfig
from football_project.repositories.interfaces.match_repository import MatchRepository
from football_project.repositories.interfaces.next_matches_repository import (
    NextMatchesRepository,
)
from football_project.repositories.providers.csv_next_matches_repository import (
    CsvNextMatchesRepository,
)
from football_project.repositories.providers.csv_repository import CsvMatchRepository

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