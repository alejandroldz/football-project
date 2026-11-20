import pandas as pd
import requests

from football_project.dataset.factory import create_match_dataset_provider
from football_project.dataset.interfaces.match_data_provider import MatchDataProvider


class DatasetClient:
    """Cliente de bajo nivel para obtener el dataset completo de partidos."""

    def __init__(self, proveedor: MatchDataProvider | None = None):
        self._proveedor = proveedor or create_match_dataset_provider()

    def descargar_dataset(self, anio_inicio: int, anio_fin: int) -> pd.DataFrame:
        """Descarga todos los partidos para el rango de temporadas."""
        return self._proveedor.descargar(anio_inicio, anio_fin)
