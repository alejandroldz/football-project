"""Caché de la simulación: se recalcula solo si cambian los datos, el modelo o el día."""
from datetime import date
from threading import Lock

from football_project.api.cache import history, version
from football_project.ml_liga.service import simular_temporada

MAX_SIMULACIONES = 500_000
_lock = Lock()
_guardado = {}


def simulacion(repository, raw, predictor, n, calendario):
    clave = (version(repository), id(predictor), n, date.today())
    with _lock:  # una sola simulación a la vez: acota la RAM
        if clave not in _guardado:
            partidos = calendario.calendario()
            _guardado.clear()
            _guardado[clave] = simular_temporada(history(repository), partidos, predictor, raw, n)
        return _guardado[clave]
