import logging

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


def create_results_provider():
    """Cadena fija de resultados: fixturedownload y, si hay clave,
    football-data.org de reserva. Sin variable de entorno que elija."""
    import os

    from football_project.dataset.providers.football_data_org import (
        FootballDataOrgResultsProvider,
    )
    from football_project.dataset.providers.resultados import ResultadosLaLigaProvider
    from football_project.next_matches.providers.fixture_download import (
        FixtureDownloadNextMatchesProvider,
    )

    proveedores = [FixtureDownloadNextMatchesProvider()]
    if os.getenv("FOOTBALL_DATA_ORG_API_KEY"):
        proveedores.append(FootballDataOrgResultsProvider())
    else:
        logging.getLogger(__name__).info(
            "Sin FOOTBALL_DATA_ORG_API_KEY: reserva football-data.org omitida"
        )
    return ResultadosLaLigaProvider(proveedores)
