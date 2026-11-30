"""Historial de predicciones: cruce con los resultados reales y el recuento de partidos."""
from __future__ import annotations

import math

import pandas as pd

from football_project.ml_goals.scoreline import marcadores_probables, matriz, mercados
from football_project.repositories.providers.csv_prediction_history_repository import (
    COLUMNAS_GOLES,
    LINEA_GOLES,
    PREDICCION_MAS,
    PREDICCION_MENOS,
)

CLASES = ["H", "D", "A"]
PROB = {"H": "probabilidad_local", "D": "probabilidad_empate", "A": "probabilidad_visitante"}


def _limpio(valor):
    if valor is None or (isinstance(valor, float) and math.isnan(valor)):
        return None
    if valor is pd.NA:
        return None
    return valor.item() if hasattr(valor, "item") else valor


def resolver(historial: pd.DataFrame, partidos: pd.DataFrame) -> pd.DataFrame:
    """Une cada predicción con su resultado real (vacío si el partido no se ha jugado)."""
    df = historial.copy()
    df["fecha"] = df["fecha"].astype(str).str[:10]
    real = partidos.rename(
        columns={"fecha_partido": "fecha", "equipo_local": "local", "equipo_visitante": "visitante"}
    )
    real = real.assign(fecha=real["fecha"].astype(str).str[:10])
    df = df.merge(
        real[["fecha", "local", "visitante", "resultado_final", "goles_local", "goles_visitante"]]
        .drop_duplicates(["fecha", "local", "visitante"]),
        on=["fecha", "local", "visitante"],
        how="left",
    ).rename(columns={"resultado_final": "resultado"})
    # Un partido cambiado de fecha deja su fila antigua sin resultado: se descarta si hay otra
    # fila del mismo cruce con fecha posterior (menos de 120 días después).
    df["_f"] = pd.to_datetime(df["fecha"])
    otra = df.merge(df[["local", "visitante", "_f"]], on=["local", "visitante"], suffixes=("", "_o"))
    fantasma = otra[
        otra["resultado"].isna()
        & (otra["_f_o"] > otra["_f"])
        & ((otra["_f_o"] - otra["_f"]).dt.days < 120)
    ][["fecha", "local", "visitante"]].drop_duplicates()
    df = df.merge(fantasma.assign(_g=True), on=["fecha", "local", "visitante"], how="left")
    df = df[df.pop("_g").isna()].drop(columns="_f").reset_index(drop=True)
    df["acierto"] = (df["prediction"] == df["resultado"]).where(df["resultado"].isin(CLASES))
    df["acierto_goles"] = pd.Series(pd.NA, index=df.index, dtype="object")
    if "prediction_goles" in df.columns:
        resueltos = df["resultado"].isin(CLASES) & df["prediction_goles"].isin(
            [PREDICCION_MAS, PREDICCION_MENOS]
        )
        mas_real = (df["goles_local"] + df["goles_visitante"]) > LINEA_GOLES
        df.loc[resueltos, "acierto_goles"] = (
            df.loc[resueltos, "prediction_goles"] == PREDICCION_MAS
        ) == mas_real[resueltos]
    return df.sort_values(["fecha", "local"], ascending=[False, True]).reset_index(drop=True)


def _detalle_goles(gl: float, gv: float) -> dict:
    """Mercados y marcadores derivados de los goles esperados guardados (Poisson)."""
    m = matriz([gl], [gv])
    mk = mercados(m)
    return {
        "total_mas": {str(l): _limpio(p[0]) for l, p in mk["total_mas"].items()},
        "local_mas": {str(l): _limpio(p[0]) for l, p in mk["local_mas"].items()},
        "visitante_mas": {str(l): _limpio(p[0]) for l, p in mk["visitante_mas"].items()},
        "marcadores_probables": marcadores_probables(m),
    }


def registros(df: pd.DataFrame) -> list[dict]:
    columnas = [
        "fecha", "local", "visitante", *PROB.values(), "prediction",
        "resultado", "goles_local", "goles_visitante", "acierto",
    ]
    columnas += [c for c in COLUMNAS_GOLES if c in df.columns]
    columnas += ["acierto_goles"] if "acierto_goles" in df.columns else []
    salida = [{c: _limpio(v) for c, v in fila.items()} for fila in df[columnas].to_dict(orient="records")]
    for r in salida:
        gl, gv = r.get("goles_esperados_local"), r.get("goles_esperados_visitante")
        r["goles_detalle"] = _detalle_goles(gl, gv) if gl is not None and gv is not None else None
    return salida


def resumen(df: pd.DataFrame) -> dict:
    """Recuento de partidos del historial."""
    jugados = int(df["resultado"].isin(CLASES).sum())
    return {"total": len(df), "resueltos": jugados, "pendientes": len(df) - jugados}
