"""Historial de predicciones: cruce con los resultados reales y el recuento de partidos."""
from __future__ import annotations

import math

import pandas as pd

CLASES = ["H", "D", "A"]
PROB = {"H": "probabilidad_local", "D": "probabilidad_empate", "A": "probabilidad_visitante"}


def _limpio(valor):
    if valor is None or (isinstance(valor, float) and math.isnan(valor)):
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
    df["acierto"] = (df["prediction"] == df["resultado"]).where(df["resultado"].isin(CLASES))
    return df.sort_values(["fecha", "local"], ascending=[False, True]).reset_index(drop=True)


def registros(df: pd.DataFrame) -> list[dict]:
    columnas = [
        "fecha", "local", "visitante", *PROB.values(), "prediction",
        "resultado", "goles_local", "goles_visitante", "acierto",
    ]
    return [{c: _limpio(v) for c, v in fila.items()} for fila in df[columnas].to_dict(orient="records")]


def resumen(df: pd.DataFrame) -> dict:
    """Recuento de partidos del historial."""
    jugados = int(df["resultado"].isin(CLASES).sum())
    return {"total": len(df), "resueltos": jugados, "pendientes": len(df) - jugados}
