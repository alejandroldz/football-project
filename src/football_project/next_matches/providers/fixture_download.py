from __future__ import annotations

from typing import Callable

import pandas as pd
import requests

from football_project.dataset.esquema import temporada_actual
from football_project.dataset.interfaces.results_data_provider import (
    COLUMNAS_RESULTADOS,
)
from football_project.dataset.scripts.equipos import Equipos

URL = "https://fixturedownload.com/feed/json/la-liga-{anio}"

COLUMNAS = ["fecha_partido", "equipo_local", "equipo_visitante"]


class FixtureDownloadFeed:
    """Descarga el calendario completo de la temporada de fixturedownload.com
    (JSON, sin clave). Lo comparten el proveedor de resultados y el de
    próximos partidos.

    `reloj` devuelve la hora actual en UTC (con zona).
    """

    def __init__(self, sesion: requests.Session, equipos: Equipos, reloj: Callable[[], pd.Timestamp]):
        self._sesion = sesion
        self._equipos = equipos
        self._reloj = reloj

    def partidos(self) -> pd.DataFrame:
        """Partidos de la temporada actual ordenados por inicio, solo equipos conocidos.

        Columnas: inicio (UTC), temporada, HomeTeam, AwayTeam, HomeTeamScore, AwayTeamScore.
        """
        anio = temporada_actual(self._reloj())
        respuesta = self._sesion.get(URL.format(anio=anio), timeout=60)
        respuesta.raise_for_status()
        df = pd.DataFrame(respuesta.json())
        if df.empty:
            return pd.DataFrame(columns=["inicio", "HomeTeam", "AwayTeam"])

        df["inicio"] = pd.to_datetime(df["DateUtc"], utc=True)
        df["temporada"] = f"{anio}/{anio + 1}"
        df = df.sort_values("inicio")

        desconocidos = self._equipos.desconocidos(list(df["HomeTeam"]) + list(df["AwayTeam"]))
        if desconocidos:
            print(
                "Advertencia: equipos no reconocidos en el diccionario de equipos "
                f"(se omiten sus partidos): {sorted(desconocidos)}"
            )
            df = df[
                df["HomeTeam"].map(self._equipos.es_conocido)
                & df["AwayTeam"].map(self._equipos.es_conocido)
            ]
        return df


class FixtureDownloadResultsProvider:
    """Partidos ya jugados con marcador, en el esquema canónico. Es la reserva
    de resultados de la actualización ligera."""

    def __init__(self, feed: FixtureDownloadFeed, equipos: Equipos):
        self._feed = feed
        self._equipos = equipos

    def resultados(self) -> pd.DataFrame:
        df = self._feed.partidos()
        df = df[df["HomeTeamScore"].notna() & df["AwayTeamScore"].notna()]
        if df.empty:
            return pd.DataFrame(columns=COLUMNAS_RESULTADOS)

        goles_local = df["HomeTeamScore"].astype(int)
        goles_visitante = df["AwayTeamScore"].astype(int)
        inicio_local = df["inicio"].dt.tz_convert("Europe/Madrid").dt.tz_localize(None)
        return pd.DataFrame(
            {
                "temporada": df["temporada"],
                "fecha_partido": inicio_local.dt.normalize(),
                "hora_inicio": inicio_local.dt.strftime("%H:%M"),
                "equipo_local": df["HomeTeam"].map(self._equipos.normalizar),
                "equipo_visitante": df["AwayTeam"].map(self._equipos.normalizar),
                "goles_local": goles_local.astype("Int64"),
                "goles_visitante": goles_visitante.astype("Int64"),
                "resultado_final": [
                    "H" if g_local > g_visit else ("A" if g_local < g_visit else "D")
                    for g_local, g_visit in zip(goles_local, goles_visitante)
                ],
            },
            columns=COLUMNAS_RESULTADOS,
        ).reset_index(drop=True)


class FixtureDownloadNextMatchesProvider:
    """Próximos partidos de LaLiga: el calendario completo permite devolver
    los `limite` siguientes y no solo la próxima jornada."""

    def __init__(self, feed: FixtureDownloadFeed, equipos: Equipos, reloj: Callable[[], pd.Timestamp]):
        self._feed = feed
        self._equipos = equipos
        self._reloj = reloj

    def obtener_proximos(self, limite: int | None = None) -> pd.DataFrame:
        """Hasta `limite` próximos partidos ordenados por fecha (todos si es None)."""
        df = self._feed.partidos()
        df = df[df["inicio"] > self._reloj()]
        if limite is not None:
            df = df.head(int(limite))
        return self._formatear(df)

    def calendario(self) -> pd.DataFrame:
        """Calendario completo de la temporada (jugados y por jugar), mismas columnas."""
        return self._formatear(self._feed.partidos())

    def _formatear(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            return pd.DataFrame(columns=COLUMNAS)
        return pd.DataFrame(
            {
                "fecha_partido": df["inicio"]
                .dt.tz_convert("Europe/Madrid")
                .dt.tz_localize(None)
                .dt.normalize(),
                "equipo_local": df["HomeTeam"].map(self._equipos.normalizar),
                "equipo_visitante": df["AwayTeam"].map(self._equipos.normalizar),
            }
        ).reset_index(drop=True)
