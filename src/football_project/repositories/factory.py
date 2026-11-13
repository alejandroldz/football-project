import os
from pathlib import Path

from dotenv import load_dotenv

from football_project.repositories.interfaces.match_repository import MatchRepository
from football_project.repositories.providers.csv_repository import CsvMatchRepository
from football_project.repositories.config import DatabaseConfig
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