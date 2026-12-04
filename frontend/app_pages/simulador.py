"""Simulador de temporada: Montecarlo de lo que queda de liga."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from common import error_banner, hero, load_simulacion, section, team, thousands

with st.spinner("Simulando el resto de la temporada..."):
    data, error = load_simulacion()
if not data:
    error_banner(error)
    st.stop()

tabla = pd.DataFrame(data["equipos"])

hero(
    "Simulador",
    "Resto de la",
    data["temporada"],
    (
        "Se juegan miles de veces los partidos que quedan, con el calendario real "
        "y los goles esperados del modelo. Desempate por diferencia de goles y goles a favor."
    ),
    chips=[
        ("Simulaciones", thousands(data["simulaciones"])),
        ("Partidos por jugar", thousands(data["partidos_restantes"])),
    ],
)

st.write("")
section("Probabilidades por equipo", "Ordenado por posición media final")
display = pd.DataFrame(
    {
        "Equipo": tabla["equipo"].apply(team),
        "Pts": tabla["puntos_actuales"],
        "Pts finales": tabla["puntos_medios"],
        "Pos. media": tabla["posicion_media"],
        "Título": tabla["titulo"] * 100,
        "Champions": tabla["champions"] * 100,
        "Europa": tabla["europa"] * 100,
        "Descenso": tabla["descenso"] * 100,
    }
)
barra = lambda titulo: st.column_config.ProgressColumn(
    titulo, min_value=0, max_value=100, format="%.1f%%"
)
st.dataframe(
    display,
    hide_index=True,
    width="stretch",
    height=min(780, 42 + len(display) * 35),
    column_config={
        "Pts finales": st.column_config.NumberColumn(format="%.1f"),
        "Pos. media": st.column_config.NumberColumn(format="%.1f"),
        "Título": barra("Título"),
        "Champions": barra("Champions (1-4)"),
        "Europa": barra("Europa (5-6)"),
        "Descenso": barra("Descenso (18-20)"),
    },
)
st.caption("Es una estimación: la fuerza de cada equipo se mantiene fija durante lo que queda de liga.")
