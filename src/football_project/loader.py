import pandas as pd


class DataLoadError(Exception):
    """Error al cargar datos de partidos."""


def load(repository) -> pd.DataFrame:
    """Carga los partidos de LaLiga desde un repositorio."""
    try:
        return repository.get_all()
    except FileNotFoundError as error:
        raise DataLoadError(f"Los datos no existen: {error}") from error
    except Exception as error:
        raise DataLoadError("Error al leer los datos") from error
