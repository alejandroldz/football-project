"""Caché por versión del fichero, sin caducidad arbitraria."""
from copy import deepcopy
from functools import lru_cache
from threading import RLock

from football_project.analitica import analytics

_lock = RLock()


def version(repository):
    """Marca del contenido: todo repositorio la da (stamp)."""
    return repository.stamp()


@lru_cache(maxsize=8)
def _history(repository, stamp):
    return analytics.prepare(repository.get_all())


def history(repository):
    stamp = version(repository)
    with _lock:
        return _history(repository, stamp)


def _summarize(df, kind):
    if kind == 'metrics':
        return {'filas': len(df), 'columnas': list(df.columns)}
    if kind == 'seasons':
        return {'temporadas': analytics.seasons_summary(df)}
    return analytics.league_overview(df)


@lru_cache(maxsize=24)
def _summary(repository, stamp, kind):
    df = repository.get_all() if kind == 'metrics' else _history(repository, stamp)
    return _summarize(df, kind)


def summary(repository, kind):
    stamp = version(repository)
    with _lock:
        return deepcopy(_summary(repository, stamp, kind))
