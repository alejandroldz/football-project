"""Historial de predicciones: lo que dijo el modelo y lo que pasó en cada partido."""

from __future__ import annotations

import html

import streamlit as st

from common import (
    OUTCOME_LABELS,
    error_banner,
    goals_detail_html,
    hero,
    load_history,
    match_card,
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
    "Las predicciones,",
    "partido a partido",
    "Cada predicción 1X2 queda guardada y se completa con el resultado real "
    "en cuanto se juega el partido.",
    chips=[
        ("Predicciones", resumen["total"]),
        ("Jugados", resumen["resueltos"]),
        ("Pendientes", resumen["pendientes"]),
    ],
)

st.write("")


section("Partidos", "Predicción y resultado real")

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
        lineas = [("Pendiente", "#94a89a")]
    elif item["acierto"]:
        lineas = [("✔ Acierto", "#a3d99e")]
    else:
        lineas = [("✘ Fallo", "#fc8181")]
    if item.get("acierto_goles") is not None:
        lineas.append(
            ("Goles ✔", "#a3d99e") if item["acierto_goles"] else ("Goles ✘", "#fc8181")
        )
    filas = "".join(
        f'<div style="color:{color};">{html.escape(texto)}</div>' for texto, color in lineas
    )
    return f'<div style="margin-top:.6rem;text-align:right;font-weight:700;">{filas}</div>'


GOLES_LABELS = {"MAS_2_5": "Más de 2.5", "MENOS_2_5": "Menos de 2.5"}


columnas = st.columns(2, gap="small")
for indice, item in enumerate(filtrados):
    real = (
        f"{OUTCOME_LABELS[item['resultado']]} "
        f"({int(item['goles_local'])}-{int(item['goles_visitante'])})"
        if item["resultado"] and item["goles_local"] is not None
        else "—"
    )
    meta = [("Predicción", OUTCOME_LABELS[item["prediction"]]), ("Resultado", real)]
    if item.get("prediction_goles"):
        esperados = ""
        gl, gv = item.get("goles_esperados_local"), item.get("goles_esperados_visitante")
        if gl is not None and gv is not None:
            esperados = f" · esperados {gl:.1f}-{gv:.1f}"
        meta.append(("Goles", GOLES_LABELS.get(item["prediction_goles"], item["prediction_goles"]) + esperados))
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
        if item.get("goles_detalle"):
            titulo = GOLES_LABELS.get(item.get("prediction_goles"), "Predicción de goles")
            with st.expander(f"Goles: {titulo}"):
                st.html(goals_detail_html(item))
