"""Une calendario real, modelo de goles y clasificación actual con el Montecarlo."""
import pandas as pd

from football_project.api import analytics
from football_project.next_matches.next_matches_generator import HISTORICO, NextMatchesGenerator
from football_project.ml_liga.season import simular


class _Pendientes:
    def __init__(self, df):
        self.df = df

    def obtener_proximos(self, limite=None):
        return self.df


class _EnMemoria:
    def save(self, df, limite=None):
        self.df = df


def partidos_pendientes(historico, calendario):
    """Calendario menos lo ya jugado esta temporada (por pareja local-visitante)."""
    jugados = analytics.season_frame(historico, analytics.latest_season(historico))
    pares = set(zip(jugados["equipo_local"], jugados["equipo_visitante"]))
    mask = [(l, v) not in pares for l, v in zip(calendario["equipo_local"], calendario["equipo_visitante"])]
    return calendario[mask].reset_index(drop=True)


def goles_esperados(pendientes, predictor, ruta_historico=HISTORICO):
    """Goles esperados de cada pendiente con el estado actual de los equipos."""
    memoria = _EnMemoria()
    NextMatchesGenerator(_Pendientes(pendientes), memoria, historico=ruta_historico).generar()
    return [
        (
            str(fila["equipo_local"]),
            str(fila["equipo_visitante"]),
            (p := predictor.predict(fila)).goles_esperados_local,
            p.goles_esperados_visitante,
        )
        for _, fila in memoria.df.iterrows()
    ]


def simular_temporada(historico, calendario, predictor, n=100_000, semilla=None, ruta_historico=HISTORICO):
    historico = analytics.prepare(historico)
    temporada = analytics.latest_season(historico)
    tabla = {
        f["equipo"]: (f["puntos"], f["goles_favor"], f["goles_contra"])
        for f in analytics.standings(historico, temporada)["tabla"]
    }
    pendientes = partidos_pendientes(historico, calendario)
    pendientes = pendientes[
        pendientes["equipo_local"].isin(tabla) & pendientes["equipo_visitante"].isin(tabla)
    ]
    partidos = goles_esperados(pendientes, predictor, ruta_historico)
    return {
        "temporada": temporada,
        "simulaciones": n,
        "partidos_restantes": len(partidos),
        "equipos": simular(tabla, partidos, n, semilla),
    }
