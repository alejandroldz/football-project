from datetime import date
from io import StringIO
from typing import Any

import pandas as pd
import requests

from football_project.dataset.scripts.equipos import normalizar_equipo
from football_project.dataset.interfaces.match_data_provider import MatchDataProvider

COLUMNAS = [
    "Date", "Time", "HomeTeam", "AwayTeam",
    "FTHG", "FTAG", "FTR",
    "HTHG", "HTAG", "HTR",
    "HxG", "AxG",
    "HS", "AS", "HST", "AST",
    "HF", "AF", "HC", "AC",
    "HY", "AY", "HR", "AR",
]

OBLIGATORIAS = ["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR"]

ANIO_INICIO = 2014


class UnderstatMatchProvider:
    """Provee el dataset completo de LaLiga.

    Partidos: football-data.co.uk (todas las temporadas desde 2014).
    xG:       understat.com (todas las temporadas desde 2014).

    Sirve como proveedor de referencia para descarga completa única.
    """

    def __init__(self, sesion: requests.Session | None = None, anio_inicio: int = ANIO_INICIO):
        self._sesion = sesion or requests.Session()
        self._anio_inicio = anio_inicio

    def descargar(self, anio_inicio: int, anio_fin: int) -> pd.DataFrame:
        datasets = []
        for anio in range(anio_inicio, anio_fin + 1):
            temporada = self._descargar_temporada(anio)
            datasets.append(temporada)

        if not datasets:
            return pd.DataFrame()

        df = pd.concat(datasets, ignore_index=True)
        df = df.sort_values(["Date", "HomeTeam", "AwayTeam"]).reset_index(drop=True)
        return df

    def _descargar_temporada(self, anio: int) -> pd.DataFrame:
        codigo = f"{anio % 100:02d}{(anio + 1) % 100:02d}"
        url = f"https://www.football-data.co.uk/mmz4281/{codigo}/SP1.csv"

        texto = self._sesion.get(url, timeout=60).text
        df = pd.read_csv(StringIO(texto))
        df.columns = df.columns.str.strip()
        df = df.dropna(how="all")

        faltantes = set(OBLIGATORIAS) - set(df.columns)
        if faltantes:
            raise ValueError(f"{anio}/{anio + 1}: faltan {sorted(faltantes)}")

        columnas = [c for c in COLUMNAS if c in df.columns]
        df = df.reindex(columns=columnas).astype("string")

        for columna in df.columns:
            df[columna] = df[columna].str.strip().replace("", pd.NA)

        fechas = df["Date"]
        df["Date"] = pd.to_datetime(
            fechas, format="%d/%m/%Y", errors="coerce"
        ).fillna(pd.to_datetime(fechas, format="%d/%m/%y", errors="coerce"))

        if df["Date"].isna().any():
            raise ValueError(f"{anio}: hay fechas inválidas.")

        numericas = [
            "FTHG", "FTAG", "HTHG", "HTAG", "HxG", "AxG",
            "HS", "AS", "HST", "AST", "HF", "AF",
            "HC", "AC", "HY", "AY", "HR", "AR",
        ]
        for columna in numericas:
            if columna in df.columns:
                df[columna] = pd.to_numeric(df[columna])

        for columna in ["FTR", "HTR"]:
            if columna in df.columns:
                df[columna] = df[columna].str.upper()

        fecha_inicio = pd.Timestamp(f"{self._anio_inicio}-07-01")
        fecha_fin = pd.Timestamp(date.today())
        df = df.loc[df["Date"].between(fecha_inicio, fecha_fin)].copy()

        if df[OBLIGATORIAS].isna().any().any():
            raise ValueError(f"{anio}: hay datos esenciales incompletos.")

        df.insert(0, "temporada", f"{anio}/{anio + 1}")
        df["HomeTeam"] = df["HomeTeam"].map(normalizar_equipo)
        df["AwayTeam"] = df["AwayTeam"].map(normalizar_equipo)

        # Enriquecer con xG de understat
        xg_indice = self._descargar_xg(anio)
        df = self._aplicar_xg(df, xg_indice)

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

    def _aplicar_xg(self, df: pd.DataFrame, indice: dict) -> pd.DataFrame:
        """Rellena HxG/AxG haciendo match por fecha + equipos normalizados."""
        if "HxG" not in df.columns:
            df["HxG"] = pd.NA
        if "AxG" not in df.columns:
            df["AxG"] = pd.NA

        for idx, fila in df.iterrows():
            fecha = fila["Date"].normalize()
            local = normalizar_equipo(fila["HomeTeam"])
            visitante = normalizar_equipo(fila["AwayTeam"])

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
                        and datos["goles_local"] == fila["FTHG"]
                        and datos["goles_visitante"] == fila["FTAG"]
                    )
                ]
                if len(candidatos) != 1:
                    continue
                partido = candidatos[0]

            # Comprobar también el marcador de las coincidencias exactas
            if (
                partido["goles_local"] != fila["FTHG"]
                or partido["goles_visitante"] != fila["FTAG"]
            ):
                continue

            df.at[idx, "HxG"] = partido["xg_local"]
            df.at[idx, "AxG"] = partido["xg_visitante"]

        return df
