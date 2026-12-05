import requests

from football_project.dataset.interfaces.match_data_provider import MatchDataProvider
from football_project.dataset.providers.football_data import FootballDataMatchProvider
from football_project.dataset.providers.mock import MockMatchDataProvider
from football_project.dataset.providers.understat import UnderstatMatchProvider


def _football_data(sesion, anio_inicio, reloj):
    return FootballDataMatchProvider(sesion, anio_inicio, reloj)


def _understat(sesion, anio_inicio, reloj):
    # Understat solo completa el xG: los partidos salen de football-data.
    return UnderstatMatchProvider(FootballDataMatchProvider(sesion, anio_inicio, reloj), sesion)


def _mock(sesion, anio_inicio, reloj):
    return MockMatchDataProvider()


PROVEEDORES = {"football_data": _football_data, "understat": _understat, "mock": _mock}


def create_match_dataset_provider(
    proveedor: str,
    sesion: requests.Session,
    anio_inicio: int,
    reloj,
) -> MatchDataProvider:
    """Devuelve el proveedor de dataset completo de partidos."""
    if proveedor not in PROVEEDORES:
        raise ValueError(f"Unsupported provider: {proveedor}")
    return PROVEEDORES[proveedor](sesion, anio_inicio, reloj)
