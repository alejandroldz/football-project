import requests

from football_project.dataset.interfaces.match_data_provider import MatchDataProvider
from football_project.dataset.providers.football_data import FootballDataMatchProvider
from football_project.dataset.providers.mock import MockMatchDataProvider
from football_project.dataset.providers.understat import UnderstatMatchProvider


def create_match_dataset_provider(
    proveedor: str,
    sesion: requests.Session,
    anio_inicio: int,
    reloj,
) -> MatchDataProvider:
    """Devuelve el proveedor de dataset completo de partidos."""
    if proveedor == "football_data":
        return FootballDataMatchProvider(sesion, anio_inicio, reloj)

    if proveedor == "understat":
        # Understat solo completa el xG: los partidos salen de football-data.
        base = FootballDataMatchProvider(sesion, anio_inicio, reloj)
        return UnderstatMatchProvider(base, sesion)

    if proveedor == "mock":
        return MockMatchDataProvider()

    raise ValueError(f"Unsupported provider: {proveedor}")
