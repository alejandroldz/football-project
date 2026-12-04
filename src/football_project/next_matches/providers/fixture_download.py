from __future__ import annotations

import pandas as pd
import requests

from football_project.dataset.scripts.equipos import (
    equipos_desconocidos,
    es_equipo_conocido,
    normalizar_equipo,
)

URL = "https://fixturedownload.com/feed/json/la-liga-{anio}"
COLUMNAS = ["fecha_partido", "equipo_local", "equipo_visitante"]


class FixtureDownloadNextMatchesProvider:
    """Próximos partidos de LaLiga vía fixturedownload.com (JSON, sin clave).

    El feed trae el calendario completo de la temporada, por lo que permite
    devolver los `limite` siguientes partidos y no solo la próxima jornada.
    """

    def obtener_proximos(self, limite: int | None = None) -> pd.DataFrame:
        """Devuelve hasta `limite` próximos partidos ordenados por fecha.

        Columnas: fecha_partido, equipo_local, equipo_visitante.

        Si `limite` es None, devuelve todos los disponibles en la fuente.
        """
        df = self._descargar()
        df = df[df["inicio"] > pd.Timestamp.now(tz="UTC")]
        if limite is not None:
            df = df.head(int(limite))
        return self._formatear(df)

    def calendario(self) -> pd.DataFrame:
        """Calendario completo de la temporada (jugados y por jugar), mismas columnas."""
        return self._formatear(self._descargar())

    def _descargar(self) -> pd.DataFrame:
        ahora = pd.Timestamp.now(tz="UTC")
        # La temporada empieza en agosto: antes de julio sigue la del año anterior.
        anio = ahora.year if ahora.month >= 7 else ahora.year - 1

        respuesta = requests.get(URL.format(anio=anio), timeout=60)
        respuesta.raise_for_status()
        df = pd.DataFrame(respuesta.json())
        if df.empty:
            return pd.DataFrame(columns=["inicio", "HomeTeam", "AwayTeam"])

        df["inicio"] = pd.to_datetime(df["DateUtc"], utc=True)
        df = df.sort_values("inicio")

        desconocidos = equipos_desconocidos(list(df["HomeTeam"]) + list(df["AwayTeam"]))
        if desconocidos:
            print(
                "Advertencia: equipos no reconocidos en el diccionario de equipos "
                f"(se omiten sus partidos): {sorted(desconocidos)}"
            )
            df = df[
                df["HomeTeam"].map(es_equipo_conocido)
                & df["AwayTeam"].map(es_equipo_conocido)
            ]
        return df

    @staticmethod
    def _formatear(df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            return pd.DataFrame(columns=COLUMNAS)
        return pd.DataFrame(
            {
                "fecha_partido": df["inicio"]
                .dt.tz_convert("Europe/Madrid")
                .dt.tz_localize(None)
                .dt.normalize(),
                "equipo_local": df["HomeTeam"].map(normalizar_equipo),
                "equipo_visitante": df["AwayTeam"].map(normalizar_equipo),
            }
        ).reset_index(drop=True)
