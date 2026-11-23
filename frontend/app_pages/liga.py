"""Panel general de la liga: KPIs, goles, resultados y Elo."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from common import (
    BLUE,
    ORANGE,
    PRIMARY,
    chart_donut,
    chart_evolution,
    chart_ranking,
    chart_scatter,
    chart_season_goals,
    chart_stacked_bars,
    error_banner,
    hero,
    load_evolution,
    load_overview,
    pct,
    section,
    season_rates,
    team,
    thousands,
)

overview, error = load_overview()
if not overview:
    error_banner(error)
    st.stop()

kpis = overview["kpis"]
seasons = pd.DataFrame(overview["por_temporada"])
if not seasons.empty:
    seasons["temporada"] = seasons["temporada"].astype(str)

span = ""
if kpis.get("fecha_inicio") and kpis.get("fecha_fin"):
    span = f"{kpis['fecha_inicio'][:4]} – {kpis['fecha_fin'][:4]}"

hero(
    "Panel de liga",
    "LaLiga, en",
    "datos",
    (
        "Toda la historia reciente del campeonato en una sola vista: goles, "
        "resultados, fuerza Elo y la evolución temporada a temporada. "
        "Calculado en directo desde el dataset histórico de la API."
    ),
    chips=[
        ("Partidos", thousands(kpis["partidos"])),
        ("Equipos", thousands(kpis["equipos"])),
        ("Temporadas", thousands(kpis["temporadas"])),
        ("Goles", thousands(kpis["goles"])),
        ("xG total", thousands(kpis["xg_total"]) if kpis.get("xg_total") else "—"),
    ],
    live=True,
)

st.write("")

c1, c2, c3, c4 = st.columns(4, gap="small")
with c1:
    st.metric(
        "Partidos jugados",
        thousands(kpis["partidos"]),
        f"{kpis['temporadas']} temporadas",
        border=True,
        delta_color="off",
    )
with c2:
    st.metric(
        "Goles totales",
        thousands(kpis["goles"]),
        f"{kpis['media_goles']:.2f} por partido" if kpis.get("media_goles") else None,
        border=True,
        delta_color="off",
    )
with c3:
    st.metric(
        "Victoria local",
        pct(kpis["pct_local"], 1),
        f"empate {pct(kpis['pct_empate'], 1)}",
        border=True,
        delta_color="off",
    )
with c4:
    st.metric(
        "Victoria visitante",
        pct(kpis["pct_visitante"], 1),
        span or None,
        border=True,
        delta_color="off",
    )

st.write("")

section("Evolución del gol", "Goles totales y media por partido en cada temporada")
left, right = st.columns([1.6, 1], gap="large")
with left:
    if not seasons.empty:
        chart_season_goals(seasons, height=360)
with right:
    chart_donut(
        ["Victoria local", "Empate", "Victoria visitante"],
        [kpis["pct_local"] or 0, kpis["pct_empate"] or 0, kpis["pct_visitante"] or 0],
        colors=(PRIMARY, ORANGE, BLUE),
        center_label=(
            f"{kpis['media_goles']:.2f}" if kpis.get("media_goles") else "—"
        ),
        height=300,
        alt="Reparto porcentual de resultados y media de goles",
    )
    st.caption("Media de goles por partido en el centro · reparto 1X2 en el anillo.")

st.write("")

section("Reparto de resultados", "Porcentaje de 1X2 temporada a temporada")
left, right = st.columns([1.6, 1], gap="large")
with left:
    if not seasons.empty:
        share = seasons.rename(
            columns={
                "pct_local": "Local",
                "pct_empate": "Empate",
                "pct_visitante": "Visitante",
            }
        )
        chart_stacked_bars(
            share,
            "temporada",
            ["Local", "Empate", "Visitante"],
            height=360,
            alt="Porcentaje de victorias locales, empates y victorias visitantes por temporada",
        )
with right:
    elo = pd.DataFrame(overview.get("elo_top", []))
    if not elo.empty:
        elo["nombre"] = elo["equipo"].apply(team)
        chart_ranking(
            elo,
            "nombre",
            "elo",
            height=360,
            color=PRIMARY,
            alt="Ranking Elo actual de los equipos",
        )
    else:
        st.caption("Sin datos Elo disponibles.")

st.write("")

section("Goles frente a goles esperados", "Por partido y temporada · ejes ampliados al rango de datos")
left, right = st.columns(2, gap="large")
with left:
    scatter = season_rates(seasons) if not seasons.empty else seasons
    if not scatter.empty:
        chart_scatter(
            scatter,
            "xG por partido",
            "Goles por partido",
            "temporada",
            color=BLUE,
            height=360,
            x_name="xG por partido",
            y_name="Goles/partido",
            scale=True,
            alt="Goles por partido frente a xG por partido, por temporada",
        )
    else:
        st.caption("No hay datos de xG para comparar.")
    st.caption("Cada punto es una temporada. Goles y xG se dividen por sus partidos jugados; la temporada en curso también se compara por partido.")
with right:
    evolution, ev_error = load_evolution()
    if evolution and evolution.get("series"):
        limit = st.segmented_control(
            "Equipos a mostrar",
            ["Top 6", "Top 10", "Todos"],
            default="Top 6",
            key="liga_evolution_limit",
            label_visibility="collapsed",
        )
        take = {"Top 6": 6, "Top 10": 10, "Todos": None}.get(limit or "Top 6", 6)
        series = evolution["series"][:take]
        chart_evolution(series, evolution["jornadas"], height=330)
    else:
        st.caption("No se pudo cargar la evolución de la clasificación.")

with st.expander("Cómo se calculan estos datos", icon=":material/info:"):
    st.markdown(
        """
        - **Clasificaciones y rachas** se reconstruyen partido a partido a partir
          del histórico (`data/processed/laliga_features.csv`), con 3 puntos por
          victoria y 1 por empate.
        - **Elo** es el valor previo al partido registrado en el dataset; el
          ranking muestra el último valor conocido de cada equipo.
        - **xG** proviene de los modelos de goles esperados del dataset y se
          agrega por temporada.
        - Todo se sirve desde la API FastAPI, de solo lectura, y el frontend
          únicamente pinta los resultados.
        """
    )
