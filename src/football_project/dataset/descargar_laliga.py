from pathlib import Path

import pandas as pd

from football_project.dataset.client import DatasetClient
from football_project.dataset.config import DatasetConfig
from football_project.repositories.factory import create_repository
from football_project.dataset.scripts.equipos import normalizar_equipo

OUTPUT_FILE = Path(DatasetConfig.OUTPUT_RAW)

COLUMNAS_NUMERICAS_INT = [
    "FTHG", "FTAG", "HTHG", "HTAG",
    "HS", "AS", "HST", "AST",
    "HF", "AF", "HC", "AC",
    "HY", "AY", "HR", "AR",
]

COLUMNAS_RENOMBRAR = {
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


def descargar_dataset(client: DatasetClient | None = None, incremental: bool | None = None) -> tuple[pd.DataFrame, bool]:
    """Descarga el dataset crudo de partidos usando el proveedor configurado.

    No calcula Elo ni métricas: solo devuelve el DataFrame crudo con todas las columnas.

    Devuelve (df, hubo_cambios). hubo_cambios es True solo si se añadieron partidos nuevos.
    """
    if client is None:
        client = DatasetClient()

    if incremental is None:
        incremental = DatasetConfig.INCREMENTAL

    fecha_hoy = pd.Timestamp(pd.Timestamp.now().date())
    anio_actual = fecha_hoy.year if fecha_hoy.month >= 8 else fecha_hoy.year - 1

    df_existente = None
    fecha_corte = None

    if incremental:
        try:
            df_existente = create_repository(path=OUTPUT_FILE).get_all()
        except FileNotFoundError:
            pass

    if df_existente is not None:
        df_existente["fecha_partido"] = pd.to_datetime(df_existente["fecha_partido"])
        # Normalizar nombres para consistencia con el proveedor (que ya normaliza).
        if "equipo_local" in df_existente.columns:
            df_existente["equipo_local"] = df_existente["equipo_local"].map(normalizar_equipo)
        if "equipo_visitante" in df_existente.columns:
            df_existente["equipo_visitante"] = df_existente["equipo_visitante"].map(normalizar_equipo)
        fecha_corte = df_existente["fecha_partido"].max()
        print(f"Dataset existente: {len(df_existente)} partidos hasta {fecha_corte.date()}")

    anio_inicio = DatasetConfig.ANIO_INICIO
    if fecha_corte is not None:
        anio_inicio = max(DatasetConfig.ANIO_INICIO, fecha_corte.year - 1)

    df_nuevos = client.descargar_dataset(anio_inicio, anio_actual)

    hubo_cambios = False

    if fecha_corte is not None and not df_nuevos.empty:
        # Margen: la fuente puede publicar con retraso un partido anterior al último ya guardado.
        df_nuevos = df_nuevos.loc[df_nuevos["Date"] >= fecha_corte - pd.Timedelta(days=14)].copy()

    # Renombrar los nuevos a los nombres que espera el resto del pipeline
    if not df_nuevos.empty:
        columnas_presentes = {k: v for k, v in COLUMNAS_RENOMBRAR.items() if k in df_nuevos.columns}
        df_nuevos = df_nuevos.rename(columns=columnas_presentes)
        if "equipo_local" in df_nuevos.columns:
            df_nuevos["equipo_local"] = df_nuevos["equipo_local"].map(normalizar_equipo)
        if "equipo_visitante" in df_nuevos.columns:
            df_nuevos["equipo_visitante"] = df_nuevos["equipo_visitante"].map(normalizar_equipo)

    if df_existente is not None and not df_nuevos.empty:
        claves = ["fecha_partido", "equipo_local", "equipo_visitante"]
        existentes = pd.MultiIndex.from_frame(df_existente[claves])
        candidatas = pd.MultiIndex.from_frame(df_nuevos[claves])
        df_nuevos = df_nuevos.loc[~candidatas.isin(existentes)].drop_duplicates(claves)
        hubo_cambios = not df_nuevos.empty
    if df_existente is not None and not hubo_cambios:
        print("Sin partidos nuevos")

    if df_existente is not None:
        df = pd.concat([df_existente, df_nuevos], ignore_index=True)
    else:
        df = df_nuevos
        hubo_cambios = True

    if df.empty:
        raise ValueError("No se descargó ningún partido.")

    for columna in COLUMNAS_NUMERICAS_INT:
        if columna in df.columns:
            df[columna] = df[columna].astype("Int64")

    if "equipo_local" in df.columns:
        df["equipo_local"] = df["equipo_local"].map(normalizar_equipo)
    if "equipo_visitante" in df.columns:
        df["equipo_visitante"] = df["equipo_visitante"].map(normalizar_equipo)

    df = df.sort_values(["fecha_partido", "equipo_local", "equipo_visitante"]).reset_index(drop=True)

    print(f"\nPartidos totales: {len(df)}")
    print(f"Con ambos xG: {df[['goles_esperados_local', 'goles_esperados_visitante']].notna().all(axis=1).sum()} de {len(df)}")

    return df, hubo_cambios
