"""Goles: goles esperados, ambos marcan y más/menos goles de los próximos partidos."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from common import (
    chart_grouped_bars,
    hero,
    kv_list,
    load_goles,
    match_card,
    pct,
    section,
    team,
)

partidos, error = load_goles()
if error:
    st.warning("El modelo de goles aún no está disponible. Se activa tras el próximo entrenamiento diario.", icon=":material/hourglass_top:")
    st.stop()
if not partidos:
    st.info("No hay próximos partidos para predecir.", icon=":material/event_busy:")
    st.stop()

# Línea principal: la más cercana a 2.5 entre las que devuelve la API.
LINEA = min(partidos[0]["total_mas"], key=lambda linea: abs(float(linea) - 2.5))

media_local = sum(p["goles_esperados_local"] for p in partidos) / len(partidos)
media_visitante = sum(p["goles_esperados_visitante"] for p in partidos) / len(partidos)
media_btts = sum(p["probabilidad_ambos_marcan"] for p in partidos) / len(partidos)

hero(
    "Goles",
    "Cuántos goles",
    "habrá",
    "Goles esperados de cada equipo en los próximos partidos y, a partir de ellos, "
    "la probabilidad de que ambos marquen o de pasar una línea de goles.",
    chips=[
        ("Partidos", len(partidos)),
        ("Goles esperados", f"{media_local + media_visitante:.2f}"),
        ("Ambos marcan", pct(media_btts * 100)),
    ],
    live=True,
)

st.write("")
section("Próximos partidos", "Goles esperados y mercados más habituales")

columnas = st.columns(2, gap="small")
for indice, item in enumerate(partidos):
    meta = [
        ("Goles esperados", f"{item['goles_esperados_local']:.2f} - {item['goles_esperados_visitante']:.2f}"),
        ("Ambos marcan", pct(item["probabilidad_ambos_marcan"] * 100)),
        (f"Más de {LINEA}", pct(item["total_mas"][LINEA] * 100)),
        (f"Menos de {LINEA}", pct((1 - item["total_mas"][LINEA]) * 100)),
        ("Marcador probable", f"{item['marcador_mas_probable']} ({pct(item['probabilidad_marcador'] * 100)})"),
    ]
    with columnas[indice % 2]:
        st.html(match_card(item["local"], item["visitante"], item["fecha"], meta=meta))

section("Detalle del partido", "Probabilidad de superar cada línea de goles")

elegido = partidos[
    st.selectbox(
        "Partido",
        range(len(partidos)),
        format_func=lambda i: f"{team(partidos[i]['local'])} - {team(partidos[i]['visitante'])} ({partidos[i]['fecha']})",
        label_visibility="collapsed",
    )
]

lineas = pd.DataFrame(
    {
        "Línea": list(elegido["total_mas"]),
        "Más de": [round(p * 100, 1) for p in elegido["total_mas"].values()],
        "Menos de": [round((1 - p) * 100, 1) for p in elegido["total_mas"].values()],
    }
)
izquierda, derecha = st.columns(2, gap="medium")
with izquierda:
    st.caption("Goles totales")
    chart_grouped_bars(lineas, "Línea", ["Más de", "Menos de"], suffix="%", alt="Probabilidad de más y menos goles totales")
with derecha:
    for nombre, clave in ((elegido["local"], "local_mas"), (elegido["visitante"], "visitante_mas")):
        st.caption(team(nombre))
        st.html(kv_list([(f"Más de {linea}", pct(p * 100)) for linea, p in elegido[clave].items()]))
