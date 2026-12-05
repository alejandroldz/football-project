"""Caché por versión del fichero, sin caducidad arbitraria. Una por app (vive en app.state).
Usa lru_cache acotado por instancia: guarda los últimos resultados, no crece sin límite."""
from copy import deepcopy
from functools import lru_cache
from threading import RLock

from football_project.analitica import analytics


def version(repository):
    """Marca del contenido: todo repositorio la da (stamp)."""
    return repository.stamp()


def _summarize(df, kind):
    if kind == 'metrics':
        return {'filas': len(df), 'columnas': list(df.columns)}
    if kind == 'seasons':
        return {'temporadas': analytics.seasons_summary(df)}
    return analytics.league_overview(df)


class Cache:
    def __init__(self):
        self._lock = RLock()
        self._history = lru_cache(maxsize=8)(self._preparar)
        self._summary = lru_cache(maxsize=24)(self._resumir)

    @staticmethod
    def _preparar(repository, stamp):
        return analytics.prepare(repository.get_all())

    def _resumir(self, repository, stamp, kind):
        df = repository.get_all() if kind == 'metrics' else self._history(repository, stamp)
        return _summarize(df, kind)

    def history(self, repository):
        stamp = version(repository)
        with self._lock:
            return self._history(repository, stamp)

    def summary(self, repository, kind):
        stamp = version(repository)
        with self._lock:
            return deepcopy(self._summary(repository, stamp, kind))
