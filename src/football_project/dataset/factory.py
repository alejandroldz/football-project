import requests

from football_project.dataset.config import DatasetConfig
from football_project.dataset.interfaces.match_data_provider import MatchDataProvider
from football_project.dataset.providers.football_data import FootballDataMatchProvider


def create_match_dataset_provider(
    proveedor: str | None = None,
    sesion: requests.Session | None = None,
) -> MatchDataProvider:
    """Devuelve el proveedor de dataset completo de partidos."""
    nombre = proveedor or DatasetConfig.PROVEEDOR

    proveedores = {
        "football_data": FootballDataMatchProvider(sesion=sesion, anio_inicio=DatasetConfig.ANIO_INICIO)
    }

    provider = proveedores.get(nombre)

    if provider is None:
        raise ValueError(f"Provider de dataset no soportado: {nombre}")

    return provider
