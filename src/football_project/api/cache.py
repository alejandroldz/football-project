"""Caché por versión del fichero, sin caducidad arbitraria."""
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from threading import RLock

from football_project.api import analytics
from football_project.cache_config import CACHE_VERSION_PATH

_lock = RLock()


def cache_flag():
    flag = CACHE_VERSION_PATH
    return flag.read_text() if flag.is_file() else None


def version(repository):
    path = getattr(repository, 'path', None)
    if path is None:
        return None
    path = Path(path)
    stat = path.stat()
    return (str(path.resolve()), stat.st_mtime_ns, stat.st_size, stat.st_ino, cache_flag())


@lru_cache(maxsize=8)
def _history(repository, stamp):
    return analytics.prepare(repository.get_all())


def history(repository):
    stamp = version(repository)
    with _lock:
        if stamp is None:
            return analytics.prepare(repository.get_all())
        return _history(repository, stamp)


@lru_cache(maxsize=24)
def _summary(repository, stamp, kind):
    df = _history(repository, stamp)
    if kind == 'metrics':
        return {'filas': len(df), 'columnas': list(repository.get_all().columns)}
    if kind == 'seasons':
        return {'temporadas': analytics.seasons_summary(df)}
    return analytics.league_overview(df)


def summary(repository, kind):
    stamp = version(repository)
    with _lock:
        if stamp is None:
            df = repository.get_all()
            if kind == 'metrics':
                return {'filas': len(df), 'columnas': list(df.columns)}
            df = analytics.prepare(df)
            return ({'temporadas': analytics.seasons_summary(df)} if kind == 'seasons'
                    else analytics.league_overview(df))
        return deepcopy(_summary(repository, stamp, kind))
