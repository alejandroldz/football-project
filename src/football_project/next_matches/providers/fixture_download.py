from __future__ import annotations

from typing import Callable

import pandas as pd
import requests

from football_project.dataset.esquema import a_madrid, resultado, temporada_actual
from football_project.dataset.interfaces.results_data_provider import (
    COLUMNAS_RESULTADOS,
)
from football_project.dataset.scripts.equipos import mascara_conocidos, normalizar_equipo

URL = "https://fixturedownload.com/feed/json/la-liga-{anio}"

COLUMNAS = ["fecha_partido", "equipo_local", "equipo_visitante"]


class FixtureDownloadFeed:
    """Descarga el calendario completo de la temporada de fixturedownload.com
    (JSON, sin clave). Lo comparten el proveedor de resultados y el de
    próximos partidos.

    `reloj` devuelve la hora actual en UTC (con zona).
    """

    def __init__(self, sesion: requests.Session, reloj: Callable[[], pd.Timestamp]):
        self._sesion = sesion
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

        return df[mascara_conocidos(df["HomeTeam"], df["AwayTeam"], "fixturedownload")]


class FixtureDownloadResultsProvider:
    """Partidos ya jugados con marcador, en el esquema canónico. Es la reserva
    de resultados de la actualización ligera."""

    def __init__(self, feed: FixtureDownloadFeed):
        self._feed = feed

    def resultados(self) -> pd.DataFrame:
        df = self._feed.partidos()
        df = df[df["HomeTeamScore"].notna() & df["AwayTeamScore"].notna()]
        if df.empty:
            return pd.DataFrame(columns=COLUMNAS_RESULTADOS)

        goles_local = df["HomeTeamScore"].astype(int)
        goles_visitante = df["AwayTeamScore"].astype(int)
        inicio_local = a_madrid(df["inicio"])
        return pd.DataFrame(
            {
                "temporada": df["temporada"],
                "fecha_partido": inicio_local.dt.normalize(),
                "hora_inicio": inicio_local.dt.strftime("%H:%M"),
                "equipo_local": df["HomeTeam"].map(normalizar_equipo),
                "equipo_visitante": df["AwayTeam"].map(normalizar_equipo),
                "goles_local": goles_local.astype("Int64"),
                "goles_visitante": goles_visitante.astype("Int64"),
                "resultado_final": [resultado(gl, gv) for gl, gv in zip(goles_local, goles_visitante)],
            },
            columns=COLUMNAS_RESULTADOS,
        ).reset_index(drop=True)


class FixtureDownloadNextMatchesProvider:
    """Próximos partidos de LaLiga: el calendario completo permite devolver
    los `limite` siguientes y no solo la próxima jornada."""

    def __init__(self, feed: FixtureDownloadFeed, reloj: Callable[[], pd.Timestamp]):
        self._feed = feed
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
                "fecha_partido": a_madrid(df["inicio"]).dt.normalize(),
                "equipo_local": df["HomeTeam"].map(normalizar_equipo),
                "equipo_visitante": df["AwayTeam"].map(normalizar_equipo),
            }
        ).reset_index(drop=True)
