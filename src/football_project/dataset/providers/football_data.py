from datetime import date
from io import StringIO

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
    "B365H", "B365D", "B365A",
]

OBLIGATORIAS = [
    "Date", "HomeTeam", "AwayTeam",
    "FTHG", "FTAG", "FTR",
]


class FootballDataMatchProvider:
    """Dataset completo de partidos de LaLiga desde football-data.co.uk."""

    def __init__(self, sesion: requests.Session | None = None, anio_inicio: int = 2014):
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

        df = df.reindex(columns=[c for c in COLUMNAS if c in df.columns]).astype("string")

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
            "B365H", "B365D", "B365A",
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

        # Normalizar nombres de equipos para consistencia entre proveedores
        df["HomeTeam"] = df["HomeTeam"].map(normalizar_equipo)
        df["AwayTeam"] = df["AwayTeam"].map(normalizar_equipo)

        return df
