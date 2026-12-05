from __future__ import annotations

import io
import re

import pandas as pd
import requests

from football_project.dataset.scripts.equipos import Equipos
from football_project.next_matches.config import FIXTURES_URL
from football_project.next_matches.interfaces.odds_provider import COLUMNAS_CUOTAS


class FootballDataOddsProvider:
    """Cuotas 1X2 de la jornada vía football-data.co.uk/fixtures.csv (sin clave)."""

    def __init__(self, sesion: requests.Session, equipos: Equipos, division: str = "SP1") -> None:
        self._sesion = sesion
        self._equipos = equipos
        self._division = division

    def obtener_cuotas(self) -> pd.DataFrame:
        respuesta = self._sesion.get(FIXTURES_URL, timeout=60)
        respuesta.raise_for_status()

        df = pd.read_csv(io.StringIO(respuesta.text))
        df.columns = [re.sub(r"^[^a-zA-Z0-9]+", "", columna) for columna in df.columns]

        if "Div" not in df.columns or not {"B365H", "B365D", "B365A"}.issubset(df.columns):
            return pd.DataFrame(columns=COLUMNAS_CUOTAS)

        df = df[df["Div"] == self._division].rename(
            columns={
                "B365H": "cuota_local",
                "B365D": "cuota_empate",
                "B365A": "cuota_visitante",
            }
        )
        df["equipo_local"] = df["HomeTeam"].map(self._equipos.normalizar)
        df["equipo_visitante"] = df["AwayTeam"].map(self._equipos.normalizar)

        for columna in ("cuota_local", "cuota_empate", "cuota_visitante"):
            df[columna] = pd.to_numeric(df[columna], errors="coerce")

        return df[COLUMNAS_CUOTAS].dropna().reset_index(drop=True)
