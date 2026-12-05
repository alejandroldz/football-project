"""Resultados de LaLiga desde football-data.org: primera fuente de la
actualización ligera. Solo descarga; el mapeo de nombres vive aquí, en el
provider."""
import logging

import pandas as pd
import requests

from football_project.dataset.esquema import a_madrid, resultado
from football_project.dataset.scripts.equipos import mascara_conocidos, normalizar_equipo
from football_project.dataset.interfaces.results_data_provider import (
    COLUMNAS_RESULTADOS,
)

log = logging.getLogger(__name__)

URL = "https://api.football-data.org/v4/competitions/PD/matches"
COLUMNAS_PROXIMOS = ["fecha_partido", "equipo_local", "equipo_visitante"]


def _descargar(sesion: requests.Session, clave: str, **filtros) -> list[dict]:
    """Partidos de LaLiga de football-data.org con el filtro dado. Sin clave no hay fuente."""
    if not clave:
        raise RuntimeError("football-data.org sin clave (FOOTBALL_DATA_API_KEY)")
    respuesta = sesion.get(
        URL, headers={"X-Auth-Token": clave}, params=filtros, timeout=60
    )
    respuesta.raise_for_status()
    return respuesta.json().get("matches", [])


def _conocidos(partidos: list[dict]) -> list[dict]:
    """Descarta (y avisa) los partidos con algún equipo que no reconocemos."""
    mascara = mascara_conocidos(
        [p["homeTeam"]["name"] for p in partidos],
        [p["awayTeam"]["name"] for p in partidos],
        "football-data.org",
    )
    return [p for p, conocido in zip(partidos, mascara) if conocido]


def _inicio_local(partido: dict) -> pd.Timestamp:
    return a_madrid(pd.Timestamp(partido["utcDate"]))


class FootballDataOrgNextMatchesProvider:
    """Próximos partidos de LaLiga de football-data.org (plan gratis)."""

    def __init__(self, sesion: requests.Session, clave: str, reloj):
        self._sesion = sesion
        self._clave = clave
        self._reloj = reloj

    def obtener_proximos(self, limite: int | None = None) -> pd.DataFrame:
        partidos = _conocidos(_descargar(self._sesion, self._clave, status="SCHEDULED,TIMED"))
        # Como en fixturedownload: un partido que ya empezó no es próximo.
        partidos = [p for p in partidos if pd.Timestamp(p["utcDate"]) > self._reloj()]
        partidos.sort(key=lambda p: p["utcDate"])
        if limite is not None:
            partidos = partidos[: int(limite)]
        return pd.DataFrame(
            [
                (
                    _inicio_local(p).normalize(),
                    normalizar_equipo(p["homeTeam"]["name"]),
                    normalizar_equipo(p["awayTeam"]["name"]),
                )
                for p in partidos
            ],
            columns=COLUMNAS_PROXIMOS,
        )


class FootballDataOrgResultsProvider:
    """Partidos jugados de LaLiga (competición PD) en el esquema canónico.

    Necesita la clave del plan gratis (FOOTBALL_DATA_API_KEY).
    """

    def __init__(self, sesion: requests.Session, clave: str):
        self._sesion = sesion
        self._clave = clave

    def resultados(self) -> pd.DataFrame:
        partidos = _conocidos(_descargar(self._sesion, self._clave, status="FINISHED"))
        filas = []
        for p in partidos:
            marcador = p["score"]["fullTime"]
            if marcador["home"] is None or marcador["away"] is None:
                continue
            inicio = _inicio_local(p)
            anio = int(p["season"]["startDate"][:4])
            gl, gv = marcador["home"], marcador["away"]
            filas.append(
                {
                    "temporada": f"{anio}/{anio + 1}",
                    "fecha_partido": inicio.normalize(),
                    "hora_inicio": inicio.strftime("%H:%M"),
                    "equipo_local": normalizar_equipo(p["homeTeam"]["name"]),
                    "equipo_visitante": normalizar_equipo(p["awayTeam"]["name"]),
                    "goles_local": gl,
                    "goles_visitante": gv,
                    "resultado_final": resultado(gl, gv),
                }
            )
        if not filas:
            return pd.DataFrame(columns=COLUMNAS_RESULTADOS)

        df = pd.DataFrame(filas, columns=COLUMNAS_RESULTADOS)
        df["goles_local"] = df["goles_local"].astype("Int64")
        df["goles_visitante"] = df["goles_visitante"].astype("Int64")
        return df.sort_values("fecha_partido").reset_index(drop=True)
