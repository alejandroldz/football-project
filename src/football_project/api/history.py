"""Historial de predicciones: cruce con resultados reales y métricas de acierto."""
from __future__ import annotations

import math

import pandas as pd

CLASES = ["H", "D", "A"]
PROB = {"H": "probabilidad_local", "D": "probabilidad_empate", "A": "probabilidad_visitante"}
MERCADO = {"H": "prob_local_mercado", "D": "prob_empate_mercado", "A": "prob_visitante_mercado"}
BINS = [(0.0, 0.45), (0.45, 0.55), (0.55, 0.65), (0.65, 1.01)]


def _limpio(valor):
    if valor is None or (isinstance(valor, float) and math.isnan(valor)):
        return None
    return valor.item() if hasattr(valor, "item") else valor


def _favorito(df: pd.DataFrame, columnas: dict[str, str]) -> pd.Series:
    probs = df[[columnas[c] for c in CLASES]].astype(float)
    favorito = probs.fillna(-1).idxmax(axis=1).map({v: k for k, v in columnas.items()})
    return favorito.where(probs.notna().all(axis=1))


def resolver(historial: pd.DataFrame, partidos: pd.DataFrame) -> pd.DataFrame:
    """Une cada predicción con su resultado real (vacío si el partido no se ha jugado)."""
    df = historial.copy()
    df["fecha"] = df["fecha"].astype(str).str[:10]
    real = partidos.rename(
        columns={"fecha_partido": "fecha", "equipo_local": "local", "equipo_visitante": "visitante"}
    )
    real = real.assign(fecha=real["fecha"].astype(str).str[:10])
    extra = [c for c in ["resultado_final", "goles_local", "goles_visitante", *MERCADO.values()] if c in real.columns]
    df = df.merge(real[["fecha", "local", "visitante", *extra]].drop_duplicates(["fecha", "local", "visitante"]),
                  on=["fecha", "local", "visitante"], how="left")
    for columna in extra:
        if columna not in df.columns:
            df[columna] = None
    df = df.rename(columns={"resultado_final": "resultado"})
    if "resultado" not in df.columns:
        df["resultado"] = None
    df["confianza"] = df[list(PROB.values())].max(axis=1)
    jugado = df["resultado"].isin(CLASES)
    df["acierto"] = (df["prediction"] == df["resultado"]).where(jugado)
    if all(c in df.columns for c in MERCADO.values()):
        df["mercado"] = _favorito(df, MERCADO)
        df["acierto_mercado"] = (df["mercado"] == df["resultado"]).where(jugado & df["mercado"].notna())
    else:
        df["mercado"], df["acierto_mercado"] = None, None
    return df.sort_values(["fecha", "local"], ascending=[False, True]).reset_index(drop=True)


def registros(df: pd.DataFrame) -> list[dict]:
    columnas = [
        "fecha", "local", "visitante", "probabilidad_local", "probabilidad_empate", "probabilidad_visitante",
        "prediction", "confianza", "origen", "predicted_at", "resultado", "goles_local", "goles_visitante",
        "acierto", "mercado", "acierto_mercado",
    ]
    return [{c: _limpio(v) for c, v in fila.items()} for fila in df[columnas].to_dict(orient="records")]


def _tasa(serie: pd.Series) -> float | None:
    serie = serie.dropna()
    return None if serie.empty else round(float(serie.astype(bool).mean()) * 100, 1)


def resumen(df: pd.DataFrame) -> dict:
    """KPIs de acierto, calidad probabilística, calibración y evolución."""
    jugados = df[df["resultado"].isin(CLASES)].sort_values("fecha")
    base = {"total": len(df), "resueltos": len(jugados), "pendientes": len(df) - len(jugados)}
    if jugados.empty:
        return {**base, "aciertos": 0, "accuracy": None, "log_loss": None, "brier": None,
                "confianza_media": None, "racha": None, "baseline_local": None, "mercado": None,
                "por_origen": [], "calibracion": [], "acumulado": []}
    probs = jugados[list(PROB.values())].astype(float).clip(1e-15, 1)
    real = pd.get_dummies(jugados["resultado"]).reindex(columns=CLASES, fill_value=0).astype(float)
    p = probs.to_numpy()
    y = real.to_numpy()
    log_loss = float(-(y * pd.DataFrame(p).apply(lambda c: c.map(math.log)).to_numpy()).sum(axis=1).mean())
    brier = float(((p - y) ** 2).sum(axis=1).mean())
    aciertos = jugados["acierto"].astype(bool)
    racha = 0
    for valor in reversed(aciertos.tolist()):
        if racha and valor != (racha > 0):
            break
        racha += 1 if valor else -1
    calibracion = []
    for low, high in BINS:
        tramo = jugados[(jugados["confianza"] >= low) & (jugados["confianza"] < high)]
        if len(tramo):
            calibracion.append({
                "tramo": f"{int(low * 100)}-{min(int(high * 100), 100)}%",
                "confianza": round(float(tramo["confianza"].mean()) * 100, 1),
                "acierto": _tasa(tramo["acierto"]),
                "partidos": len(tramo),
            })
    por_dia = jugados.groupby("fecha")["acierto"].agg(["sum", "count"]).cumsum()
    acumulado = [{"fecha": f, "acierto": round(float(r["sum"] / r["count"]) * 100, 1), "partidos": int(r["count"])}
                 for f, r in por_dia.iterrows()]
    con_mercado = jugados["acierto_mercado"].dropna()
    return {
        **base,
        "aciertos": int(aciertos.sum()),
        "accuracy": _tasa(aciertos),
        "log_loss": round(log_loss, 4),
        "brier": round(brier, 4),
        "confianza_media": round(float(jugados["confianza"].mean()) * 100, 1),
        "racha": racha,
        "baseline_local": _tasa(jugados["resultado"] == "H"),
        "mercado": None if con_mercado.empty else {"accuracy": _tasa(con_mercado), "partidos": len(con_mercado),
                                                    "modelo": _tasa(jugados.loc[con_mercado.index, "acierto"])},
        "por_origen": [{"origen": o, "partidos": len(g), "acierto": _tasa(g["acierto"])}
                       for o, g in jugados.groupby("origen")],
        "calibracion": calibracion,
        "acumulado": acumulado,
    }
