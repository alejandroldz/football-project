"""Historial de predicciones: lo que dijo el modelo frente a lo que pasó."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from common import (
    BLUE,
    PRIMARY,
    OUTCOME_LABELS,
    chart_grouped_bars,
    chart_line,
    error_banner,
    hero,
    load_history,
    match_card,
    pct,
    section,
    team,
)

data, error = load_history()
if not data:
    error_banner(error)
    st.stop()

partidos = data["partidos"]
resumen = data["resumen"]

if not partidos:
    st.info("Todavía no hay predicciones guardadas.")
    st.stop()

hero(
    "Historial",
    "Lo que dijo el modelo,",
    "lo que pasó",
    "Cada predicción 1X2 queda registrada y se compara con el resultado real "
    "en cuanto se juega el partido.",
    chips=[
        ("Predicciones", resumen["total"]),
        ("Resueltas", resumen["resueltos"]),
        ("Pendientes", resumen["pendientes"]),
    ],
)

st.write("")

if resumen["resueltos"]:
    mercado = resumen.get("mercado")
    m1, m2, m3, m4 = st.columns(4, gap="small")
    m1.metric("Acierto", pct(resumen["accuracy"], 1),
              f"{resumen['aciertos']} de {resumen['resueltos']}", border=True, delta_color="off")
    racha = resumen["racha"]
    m2.metric("Racha", f"{abs(racha)} {'aciertos' if racha > 0 else 'fallos'}",
              "seguidos", border=True, delta_color="off")
    m3.metric("Brier", f"{resumen['brier']:.3f}", f"log-loss {resumen['log_loss']:.3f}",
              border=True, delta_color="off")
    if mercado:
        m4.metric("Mercado", pct(mercado["accuracy"], 1),
                  f"modelo {pct(mercado['modelo'], 1)} en esos {mercado['partidos']}",
                  border=True, delta_color="off")
    else:
        m4.metric("Siempre local", pct(resumen["baseline_local"], 1), "referencia",
                  border=True, delta_color="off")

    st.write("")
    left, right = st.columns(2, gap="medium")
    with left:
        section("Acierto acumulado", "Evolución del porcentaje de aciertos")
        chart_line(pd.DataFrame(resumen["acumulado"]), "fecha", ["acierto"], area=True, suffix="%")
    with right:
        section("Calibración", "Confianza del modelo frente a acierto real")
        calibracion = pd.DataFrame(resumen["calibracion"]).rename(
            columns={"confianza": "Confianza", "acierto": "Acierto"}
        )
        chart_grouped_bars(calibracion, "tramo", ["Confianza", "Acierto"], colors=(BLUE, PRIMARY), suffix="%")

    origenes = {o["origen"] for o in resumen["por_origen"]}
    if "backfill" in origenes:
        st.caption(
            "Las predicciones «backfill» se generaron a posteriori con un modelo entrenado "
            "solo con partidos anteriores a la ventana del historial."
        )

section("Partidos", "Predicción, resultado real y acierto")

with st.container(horizontal=True, vertical_alignment="bottom"):
    search = st.text_input(
        "Buscar equipo", placeholder="Buscar equipo…",
        label_visibility="collapsed", key="historial_search",
    )
    estado = st.selectbox(
        "Estado", ["Todos", "Acertados", "Fallados", "Pendientes"],
        label_visibility="collapsed", key="historial_estado",
    )


def visible(item: dict) -> bool:
    texto = f"{item['local']} {item['visitante']} {team(item['local'])} {team(item['visitante'])}".lower()
    if search and search.lower() not in texto:
        return False
    return {
        "Todos": True,
        "Acertados": item["acierto"] is True,
        "Fallados": item["acierto"] is False,
        "Pendientes": item["acierto"] is None,
    }[estado]


filtrados = [item for item in partidos if visible(item)]
if not filtrados:
    st.info("No hay partidos que coincidan con los filtros.")
    st.stop()


def insignia(item: dict) -> str:
    if item["acierto"] is None:
        texto, color = "Pendiente", "#94a89a"
    elif item["acierto"]:
        texto, color = "✔ Acierto", "#a3d99e"
    else:
        texto, color = "✘ Fallo", "#fc8181"
    return (
        f'<div style="margin-top:.6rem;text-align:right;font-weight:700;color:{color};">'
        f"{html.escape(texto)}</div>"
    )


columnas = st.columns(2, gap="small")
for indice, item in enumerate(filtrados):
    real = (
        f"{OUTCOME_LABELS[item['resultado']]} "
        f"({int(item['goles_local'])}-{int(item['goles_visitante'])})"
        if item["resultado"] and item["goles_local"] is not None
        else "—"
    )
    meta = [
        ("Predicción", OUTCOME_LABELS[item["prediction"]]),
        ("Confianza", pct(item["confianza"] * 100)),
        ("Resultado", real),
        ("Origen", item["origen"]),
    ]
    with columnas[indice % 2]:
        st.html(
            match_card(
                item["local"],
                item["visitante"],
                item["fecha"],
                probs=(item["probabilidad_local"], item["probabilidad_empate"], item["probabilidad_visitante"]),
                meta=meta,
                extra=insignia(item),
            )
        )
