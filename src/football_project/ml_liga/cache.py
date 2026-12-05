"""Caché de la simulación: se recalcula solo si cambian los datos, el modelo o el día.
Una por app (vive en app.state)."""
from threading import Lock

from football_project.analitica.cache import version
from football_project.ml_liga.service import simular_temporada

MAX_SIMULACIONES = 500_000


class Simulaciones:
    def __init__(self, analisis):
        self.analisis = analisis
        self._lock = Lock()
        self._guardado = {}

    def simulacion(self, repository, raw, predictor, n, calendario, hoy):
        clave = (version(repository), id(predictor), n, hoy)
        with self._lock:  # una sola simulación a la vez: acota la RAM
            if clave not in self._guardado:
                partidos = calendario.calendario()
                self._guardado.clear()
                self._guardado[clave] = simular_temporada(self.analisis.history(repository), partidos, predictor, raw, n)
            return self._guardado[clave]
