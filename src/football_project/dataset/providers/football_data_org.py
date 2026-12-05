"""Resultados de LaLiga desde football-data.org: primera fuente de la
actualización ligera. Solo descarga; el mapeo de nombres vive aquí, en el
provider."""
import logging

import pandas as pd
import requests

from football_project.dataset.scripts.equipos import Equipos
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


def _conocidos(partidos: list[dict], equipos: Equipos) -> list[dict]:
    """Descarta (y avisa) los partidos con algún equipo que no reconocemos."""
    desconocidos = equipos.desconocidos(
        [p["homeTeam"]["name"] for p in partidos]
        + [p["awayTeam"]["name"] for p in partidos]
    )
    if desconocidos:
        log.warning(
            "Equipos no reconocidos de football-data.org (se omiten sus partidos): %s",
            sorted(desconocidos),
        )
    return [
        p for p in partidos
        if equipos.es_conocido(p["homeTeam"]["name"]) and equipos.es_conocido(p["awayTeam"]["name"])
    ]


def _inicio_local(partido: dict) -> pd.Timestamp:
    return pd.Timestamp(partido["utcDate"]).tz_convert("Europe/Madrid").tz_localize(None)


class FootballDataOrgNextMatchesProvider:
    """Próximos partidos de LaLiga de football-data.org (plan gratis)."""

    def __init__(self, sesion: requests.Session, clave: str, equipos: Equipos, reloj):
        self._sesion = sesion
        self._clave = clave
        self._equipos = equipos
        self._reloj = reloj

    def obtener_proximos(self, limite: int | None = None) -> pd.DataFrame:
        partidos = _conocidos(
            _descargar(self._sesion, self._clave, status="SCHEDULED,TIMED"), self._equipos
        )
        # Como en fixturedownload: un partido que ya empezó no es próximo.
        partidos = [p for p in partidos if pd.Timestamp(p["utcDate"]) > self._reloj()]
        filas = sorted(
            (
                (_inicio_local(p).normalize(), _inicio_local(p), p["homeTeam"]["name"], p["awayTeam"]["name"])
                for p in partidos
            ),
        )
        if limite is not None:
            filas = filas[: int(limite)]
        return pd.DataFrame(
            [
                (fecha, self._equipos.normalizar(local), self._equipos.normalizar(visitante))
                for fecha, _, local, visitante in filas
            ],
            columns=COLUMNAS_PROXIMOS,
        )


class FootballDataOrgResultsProvider:
    """Partidos jugados de LaLiga (competición PD) en el esquema canónico.

    Necesita la clave del plan gratis (FOOTBALL_DATA_API_KEY).
    """

    def __init__(self, sesion: requests.Session, clave: str, equipos: Equipos):
        self._sesion = sesion
        self._clave = clave
        self._equipos = equipos

    def resultados(self) -> pd.DataFrame:
        partidos = _conocidos(
            _descargar(self._sesion, self._clave, status="FINISHED"), self._equipos
        )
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
                    "equipo_local": self._equipos.normalizar(p["homeTeam"]["name"]),
                    "equipo_visitante": self._equipos.normalizar(p["awayTeam"]["name"]),
                    "goles_local": gl,
                    "goles_visitante": gv,
                    "resultado_final": "H" if gl > gv else ("A" if gl < gv else "D"),
                }
            )
        if not filas:
            return pd.DataFrame(columns=COLUMNAS_RESULTADOS)

        df = pd.DataFrame(filas, columns=COLUMNAS_RESULTADOS)
        df["goles_local"] = df["goles_local"].astype("Int64")
        df["goles_visitante"] = df["goles_visitante"].astype("Int64")
        return df.sort_values("fecha_partido").reset_index(drop=True)
