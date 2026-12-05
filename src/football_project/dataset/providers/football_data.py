from datetime import date
from io import StringIO

import pandas as pd
import requests

from football_project.dataset.scripts.equipos import normalizar_equipo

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

# Esquema canónico del proyecto: cada provider devuelve estos nombres.
RENOMBRE = {
    "Date": "fecha_partido",
    "Time": "hora_inicio",
    "HomeTeam": "equipo_local",
    "AwayTeam": "equipo_visitante",
    "FTHG": "goles_local",
    "FTAG": "goles_visitante",
    "FTR": "resultado_final",
    "HTHG": "goles_local_descanso",
    "HTAG": "goles_visitante_descanso",
    "HTR": "resultado_descanso",
    "HxG": "goles_esperados_local",
    "AxG": "goles_esperados_visitante",
    "HS": "tiros_local",
    "AS": "tiros_visitante",
    "HST": "tiros_a_puerta_local",
    "AST": "tiros_a_puerta_visitante",
    "HF": "faltas_cometidas_local",
    "AF": "faltas_cometidas_visitante",
    "HC": "corners_local",
    "AC": "corners_visitante",
    "HY": "tarjetas_amarillas_local",
    "AY": "tarjetas_amarillas_visitante",
    "HR": "tarjetas_rojas_local",
    "AR": "tarjetas_rojas_visitante",
    "B365H": "cuota_local",
    "B365D": "cuota_empate",
    "B365A": "cuota_visitante",
}

ENTERAS = [
    "goles_local", "goles_visitante",
    "goles_local_descanso", "goles_visitante_descanso",
    "tiros_local", "tiros_visitante",
    "tiros_a_puerta_local", "tiros_a_puerta_visitante",
    "faltas_cometidas_local", "faltas_cometidas_visitante",
    "corners_local", "corners_visitante",
    "tarjetas_amarillas_local", "tarjetas_amarillas_visitante",
    "tarjetas_rojas_local", "tarjetas_rojas_visitante",
]


def canonico(df: pd.DataFrame) -> pd.DataFrame:
    """Renombra al esquema canónico y fija los tipos (fechas y enteros)."""
    df = df.rename(columns={k: v for k, v in RENOMBRE.items() if k in df.columns})
    for columna in ENTERAS:
        if columna in df.columns:
            df[columna] = df[columna].astype("Int64")
    return df


class FootballDataMatchProvider:
    """Dataset de partidos de LaLiga desde football-data.co.uk.

    Devuelve el esquema canónico en español (fecha_partido, equipo_local, ...)
    con los equipos ya normalizados.
    """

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
        df = df.sort_values(
            ["fecha_partido", "equipo_local", "equipo_visitante"]
        ).reset_index(drop=True)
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

        return canonico(df)
