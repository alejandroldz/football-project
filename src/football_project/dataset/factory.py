import requests

from football_project.dataset.config import DatasetConfig
from football_project.dataset.interfaces.match_data_provider import MatchDataProvider
from football_project.dataset.providers.football_data import FootballDataMatchProvider
from football_project.dataset.providers.mock import MockMatchDataProvider
from football_project.dataset.providers.understat import UnderstatMatchProvider


def create_match_dataset_provider(
    proveedor: str | None = None,
    sesion: requests.Session | None = None,
) -> MatchDataProvider:
    """Devuelve el proveedor de dataset completo de partidos."""
    nombre = proveedor or DatasetConfig.PROVEEDOR
    provider = None

    if nombre == "football_data":
        provider = FootballDataMatchProvider(sesion=sesion, anio_inicio=DatasetConfig.ANIO_INICIO)

    if nombre == "understat":
        provider = UnderstatMatchProvider(sesion=sesion, anio_inicio=DatasetConfig.ANIO_INICIO)

    if nombre == "mock":
        provider = MockMatchDataProvider()

    if provider is None:
        raise ValueError(f"Unsupported provider: {nombre}")

    return provider
