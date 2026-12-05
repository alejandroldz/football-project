from datetime import date

import pandas as pd
import requests

from football_project.dataset.providers.football_data import FootballDataMatchProvider
from football_project.dataset.scripts.equipos import normalizar_equipo

ANIO_INICIO = 2014


class UnderstatMatchProvider:
    """Dataset de LaLiga con xG de understat.com.

    Los partidos y el resto de columnas salen del provider de football-data
    (mismo esquema canónico); aquí solo se completa el xG con understat.
    Sirve como proveedor de referencia para descarga completa única.
    """

    def __init__(
        self,
        sesion: requests.Session | None = None,
        anio_inicio: int = ANIO_INICIO,
        base: FootballDataMatchProvider | None = None,
    ):
        self._sesion = sesion or requests.Session()
        self._base = base or FootballDataMatchProvider(
            sesion=self._sesion, anio_inicio=anio_inicio
        )

    def descargar(self, anio_inicio: int, anio_fin: int) -> pd.DataFrame:
        df = self._base.descargar(anio_inicio, anio_fin)
        if df.empty:
            return df
        for anio in range(anio_inicio, anio_fin + 1):
            indice = self._descargar_xg(anio)
            df = self._aplicar_xg(df, f"{anio}/{anio + 1}", indice)
        return df

    def _descargar_xg(self, anio: int) -> dict:
        """Obtiene el xG de una temporada desde understat.com."""
        pagina_url = f"https://understat.com/league/La_liga/{anio}"
        respuesta = self._sesion.get(
            f"https://understat.com/getLeagueData/La%20liga/{anio}",
            headers={
                "Referer": pagina_url,
                "X-Requested-With": "XMLHttpRequest",
            },
            timeout=60,
        )
        respuesta.raise_for_status()
        partidos = respuesta.json()["dates"]

        indice: dict = {}
        for partido in partidos:
            goles = partido.get("goals") or {}
            xg = partido.get("xG") or {}
            valores = [goles.get("h"), goles.get("a"), xg.get("h"), xg.get("a")]
            if any(valor in (None, "") for valor in valores):
                continue

            clave = (
                pd.Timestamp(partido["datetime"]).normalize(),
                normalizar_equipo(partido["h"]["title"]),
                normalizar_equipo(partido["a"]["title"]),
            )
            indice[clave] = {
                "goles_local": int(goles["h"]),
                "goles_visitante": int(goles["a"]),
                "xg_local": float(xg["h"]),
                "xg_visitante": float(xg["a"]),
            }
        return indice

    def _aplicar_xg(
        self, df: pd.DataFrame, temporada: str, indice: dict
    ) -> pd.DataFrame:
        """Rellena el xG de una temporada haciendo match por fecha + equipos."""
        df = df.copy()
        for columna in ("goles_esperados_local", "goles_esperados_visitante"):
            if columna not in df.columns:
                df[columna] = pd.NA

        for idx, fila in df[df["temporada"] == temporada].iterrows():
            fecha = pd.Timestamp(fila["fecha_partido"]).normalize()
            local = fila["equipo_local"]
            visitante = fila["equipo_visitante"]

            partido = indice.get((fecha, local, visitante))

            # Buscar a ±1 día si no coincide la fecha exacta
            if partido is None:
                candidatos = [
                    datos
                    for clave, datos in indice.items()
                    if (
                        clave[1] == local
                        and clave[2] == visitante
                        and abs(clave[0] - fecha) <= pd.Timedelta(days=1)
                        and datos["goles_local"] == fila["goles_local"]
                        and datos["goles_visitante"] == fila["goles_visitante"]
                    )
                ]
                if len(candidatos) != 1:
                    continue
                partido = candidatos[0]

            # Comprobar también el marcador de las coincidencias exactas
            if (
                partido["goles_local"] != fila["goles_local"]
                or partido["goles_visitante"] != fila["goles_visitante"]
            ):
                continue

            df.at[idx, "goles_esperados_local"] = partido["xg_local"]
            df.at[idx, "goles_esperados_visitante"] = partido["xg_visitante"]

        return df
