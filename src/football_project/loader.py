from pathlib import Path

import pandas as pd

from football_project.repositories.factory import create_repository


class DataLoadError(Exception):
    """Error al cargar datos de partidos."""


def load(path: Path, repository=None) -> pd.DataFrame:
    """Carga el CSV de partidos de LaLiga."""
    if repository is None:
        repository = create_repository(path=path)
    try:
        return repository.get_all()
    except FileNotFoundError as error:
        raise DataLoadError(f"El archivo no existe: {path}") from error
    except Exception as error:
        raise DataLoadError(f"Error al leer el archivo: {path}") from error
