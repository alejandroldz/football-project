"""Resultados de LaLiga desde football-data.org: reserva de la actualización
ligera. Solo descarga; el mapeo de nombres vive aquí, en el provider."""
import logging
import os

import pandas as pd
import requests

from football_project.dataset.scripts.equipos import (
    equipos_desconocidos,
    es_equipo_conocido,
    normalizar_equipo,
)
from football_project.next_matches.providers.fixture_download import COLUMNAS_RESULTADOS

log = logging.getLogger(__name__)

URL = "https://api.football-data.org/v4/competitions/PD/matches"
GANADOR = {"HOME_TEAM": "H", "AWAY_TEAM": "A", "DRAW": "D"}


class FootballDataOrgResultsProvider:
    """Partidos jugados de LaLiga (competición PD) en el esquema canónico.

    Requiere la clave del plan gratis en FOOTBALL_DATA_ORG_API_KEY; sin clave
    este proveedor no está disponible.
    """

    def __init__(self, sesion: requests.Session | None = None, clave: str | None = None):
        self._sesion = sesion or requests.Session()
        self._clave = clave if clave is not None else os.getenv("FOOTBALL_DATA_ORG_API_KEY", "")

    def resultados(self) -> pd.DataFrame:
        if not self._clave:
            raise RuntimeError("football-data.org sin clave (FOOTBALL_DATA_ORG_API_KEY)")

        respuesta = self._sesion.get(
            URL,
            headers={"X-Auth-Token": self._clave},
            params={"status": "FINISHED"},
            timeout=60,
        )
        respuesta.raise_for_status()
        partidos = respuesta.json().get("matches", [])
        if not partidos:
            return pd.DataFrame(columns=COLUMNAS_RESULTADOS)

        desconocidos = equipos_desconocidos(
            [p["homeTeam"]["name"] for p in partidos]
            + [p["awayTeam"]["name"] for p in partidos]
        )
        if desconocidos:
            log.warning(
                "Equipos no reconocidos de football-data.org (se omiten sus partidos): %s",
                sorted(desconocidos),
            )

        filas = []
        for p in partidos:
            local, visitante = p["homeTeam"]["name"], p["awayTeam"]["name"]
            if not (es_equipo_conocido(local) and es_equipo_conocido(visitante)):
                continue
            marcador = p["score"]["fullTime"]
            if marcador["home"] is None or marcador["away"] is None:
                continue
            inicio = pd.Timestamp(p["utcDate"]).tz_convert("Europe/Madrid").tz_localize(None)
            anio = int(p["season"]["startDate"][:4])
            filas.append(
                {
                    "temporada": f"{anio}/{anio + 1}",
                    "fecha_partido": inicio.normalize(),
                    "hora_inicio": inicio.strftime("%H:%M"),
                    "equipo_local": normalizar_equipo(local),
                    "equipo_visitante": normalizar_equipo(visitante),
                    "goles_local": marcador["home"],
                    "goles_visitante": marcador["away"],
                    "resultado_final": GANADOR.get(p["score"].get("winner"), "D"),
                }
            )
        if not filas:
            return pd.DataFrame(columns=COLUMNAS_RESULTADOS)

        df = pd.DataFrame(filas, columns=COLUMNAS_RESULTADOS)
        df["goles_local"] = df["goles_local"].astype("Int64")
        df["goles_visitante"] = df["goles_visitante"].astype("Int64")
        return df.sort_values("fecha_partido").reset_index(drop=True)
