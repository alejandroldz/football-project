from __future__ import annotations

import re

import pandas as pd
import requests

from football_project.dataset.scripts.equipos import (
    EQUIPOS_CONOCIDOS,
    equipos_desconocidos,
    normalizar_equipo,
)
from football_project.next_matches.config import FIXTURES_URL

DIVISION = "SP1"

# Nombres de equipo reconocidos: alias (claves) y canónicos (valores).
EQUIPOS_VALIDOS = EQUIPOS_CONOCIDOS


def _validar_equipo(nombre: str) -> str | None:
    """Devuelve el nombre normalizado si está reconocido, o None si no lo está.

    No lanza excepción: los equipos desconocidos se omiten y se reportan.
    """
    normalizado = normalizar_equipo(nombre)
    if normalizado not in EQUIPOS_VALIDOS:
        return None
    return normalizado


class FootballDataNextMatchesProvider:
    """Próximos partidos de LaLiga vía football-data.co.uk/fixtures.csv (HTTP puro).

    Descarga el archivo de fixtures semanal, se queda con la división SP1 y devuelve
    los próximos partidos ordenados por fecha. Acepta un límite máximo de partidos.
    """

    def __init__(self, division: str = DIVISION) -> None:
        self._division = division

    def obtener_proximos(self, limite: int | None = None) -> pd.DataFrame:
        """Devuelve hasta `limite` próximos partidos ordenados por fecha.

        Columnas: fecha_partido, equipo_local, equipo_visitante.

        Si `limite` es None, devuelve todos los disponibles en la fuente.
        """
        df = self._descargar()
        if df.empty:
            columnas = ["fecha_partido", "equipo_local", "equipo_visitante"]
            return pd.DataFrame(columns=columnas)

        df = df.sort_values(["fecha_partido"]).reset_index(drop=True)

        if limite is not None:
            df = df.head(int(limite))

        columnas = ["fecha_partido", "equipo_local", "equipo_visitante"]
        return df[columnas].reset_index(drop=True)

    def _descargar(self) -> pd.DataFrame:
        import io

        respuesta = requests.get(FIXTURES_URL, timeout=60)
        respuesta.raise_for_status()

        df = pd.read_csv(io.StringIO(respuesta.text))
        df.columns = [re.sub(r"^[^a-zA-Z0-9]+", "", c) for c in df.columns]

        if "Div" not in df.columns:
            return pd.DataFrame()

        df = df[df["Div"] == self._division].copy()
        if df.empty:
            return df

        df["fecha_partido"] = pd.to_datetime(
            df["Date"], format="%d/%m/%Y", errors="coerce"
        )
        df = df.dropna(subset=["fecha_partido"])

        # Reportar equipos no reconocidos antes de filtrar, para no abortar la jornada.
        desconocidos = equipos_desconocidos(
            list(df["HomeTeam"]) + list(df["AwayTeam"])
        )
        if desconocidos:
            print(
                "Advertencia: equipos no reconocidos en el diccionario de equipos "
                f"(se omiten sus partidos): {sorted(desconocidos)}"
            )

        df["equipo_local"] = df["HomeTeam"].map(_validar_equipo)
        df["equipo_visitante"] = df["AwayTeam"].map(_validar_equipo)
        df = df.dropna(subset=["equipo_local", "equipo_visitante"])

        return df[["fecha_partido", "equipo_local", "equipo_visitante"]]
