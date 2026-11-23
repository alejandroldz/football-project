"""Explorador de equipos: perfil, radar, splits y evolución."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from common import (
    BLUE,
    ORANGE,
    PRIMARY,
    RED,
    chart_grouped_bars,
    chart_line,
    chart_radar,
    error_banner,
    form_pills,
    hero,
    load_team,
    load_teams,
    num,
    section,
    short_date,
    team,
    thousands,
)

catalog, error = load_teams()
if not catalog:
    error_banner(error)
    st.stop()

equipos = sorted(catalog["equipos"], key=lambda item: item["equipo"])
if not equipos:
    st.warning("No hay equipos en el dataset.")
    st.stop()

left, right = st.columns([2, 1], vertical_alignment="bottom")
with left:
    selected = st.selectbox(
        "Equipo",
        [item["equipo"] for item in equipos],
        format_func=team,
        key="team_selector",
    )
entry = next(item for item in equipos if item["equipo"] == selected)
with right:
    temporadas = list(reversed(entry["temporadas"]))
    season = st.selectbox(
        "Temporada",
        ["Última disponible"] + temporadas,
        key="team_season",
    )

profile, error = load_team(
    selected, None if season == "Última disponible" else season, 12
)
if not profile:
    error_banner(error)
    st.stop()

resumen = profile["resumen"]
radar = profile["radar"]
splits = profile["local_visitante"]

hero(
    "Perfil de equipo",
    team(profile["equipo"]),
    f"· {profile['temporada']}",
    (
        f"{thousands(resumen['partidos'])} partidos en la temporada, "
        f"{thousands(resumen['puntos'])} puntos y {resumen['racha']} como racha actual. "
        "Comparativa contra la media de la liga y desglose local / visitante."
    ),
    chips=[
        ("Posición", f"#{resumen['posicion']}"),
        ("Puntos", thousands(resumen["puntos"])),
        ("Pts/partido", num(resumen["puntos_por_partido"])),
        ("Elo", num(resumen["elo"], 0)),
        ("xG", num(resumen["xg_favor"])),
    ],
)

st.write("")

m1, m2, m3, m4, m5 = st.columns(5, gap="small")
with m1:
    st.metric(
        "Posición",
        f"#{resumen['posicion']}",
        f"{thousands(resumen['partidos'])} partidos",
        border=True,
        delta_color="off",
    )
with m2:
    st.metric(
        "Puntos",
        thousands(resumen["puntos"]),
        f"{num(resumen['puntos_por_partido'])} por partido",
        border=True,
        delta_color="off",
    )
with m3:
    st.metric(
        "Balance",
        f"{resumen['ganados']}-{resumen['empatados']}-{resumen['perdidos']}",
        "V-E-D",
        border=True,
        delta_color="off",
    )
with m4:
    st.metric(
        "Goles",
        f"{resumen['goles_favor']}:{resumen['goles_contra']}",
        f"{resumen['diferencia']:+d} diferencia",
        border=True,
        delta_color="off",
    )
with m5:
    st.metric(
        "Racha",
        resumen["racha"] or "—",
        f"última: {' '.join(resumen['forma'])}",
        border=True,
        delta_color="off",
    )

st.write("")

section("Rendimiento", "Radar normalizado frente a la media de la liga")
left, right = st.columns(2, gap="large")
with left:
    chart_radar(
        radar["etiquetas"],
        {team(profile["equipo"]): radar["equipo"], "Media de la liga": radar["liga"]},
        colors=(PRIMARY, BLUE),
        height=360,
        alt=f"Radar de rendimiento de {team(profile['equipo'])} frente a la media",
    )
with right:
    split_df = pd.DataFrame(
        {
            "condicion": ["Local", "Visitante"],
            "Goles a favor": [
                splits["local"]["media_goles_favor"] or 0,
                splits["visitante"]["media_goles_favor"] or 0,
            ],
            "Goles contra": [
                splits["local"]["media_goles_contra"] or 0,
                splits["visitante"]["media_goles_contra"] or 0,
            ],
        }
    )
    chart_grouped_bars(
        split_df,
        "condicion",
        ["Goles a favor", "Goles contra"],
        colors=(PRIMARY, RED),
        height=270,
        alt="Goles a favor y en contra según condición de local o visitante",
    )
    st.caption(
        f"Pts/partido como local: **{num(splits['local']['puntos_por_partido'])}** · "
        f"como visitante: **{num(splits['visitante']['puntos_por_partido'])}**"
    )
    st.html(
        f'<div style="display:flex;gap:.5rem;align-items:center;margin-top:.4rem;">'
        f'<span class="lali-muted" style="font-size:.78rem;">Últimos 5:</span>'
        f"{form_pills(resumen['forma'])}</div>"
    )

st.write("")

section("Partido a partido", "Goles y Elo en los encuentros de la temporada")
left, right = st.columns([1.5, 1], gap="large")
with left:
    history = pd.DataFrame(profile["historial"])
    if not history.empty:
        history["fecha_corta"] = history["fecha"].apply(short_date)
        chart_grouped_bars(
            history,
            "fecha_corta",
            ["goles_favor", "goles_contra"],
            colors=(PRIMARY, RED),
            height=340,
            labels=False,
            alt="Goles a favor y en contra en cada partido de la temporada",
        )
    else:
        st.caption("Sin partidos para esta temporada.")
with right:
    elo = pd.DataFrame(profile.get("elo_serie", []))
    if not elo.empty:
        elo["fecha_corta"] = elo["fecha"].apply(short_date)
        chart_line(
            elo,
            "fecha_corta",
            ["elo"],
            colors=(ORANGE,),
            height=340,
            area=True,
            y_name="Elo",
            alt="Evolución del Elo del equipo durante la temporada",
        )
    else:
        st.caption("Sin serie Elo disponible.")

st.write("")

section("Últimos partidos", "Resultados y xG de los encuentros más recientes")
recent = pd.DataFrame(profile["partidos"])
if not recent.empty:
    recent["Rival"] = recent["rival"].apply(team)
    recent["Marcador"] = recent.apply(
        lambda row: f"{row['goles_favor']}-{row['goles_contra']}", axis=1
    )
    recent["Resultado"] = recent["resultado"].map(
        {"V": "Victoria", "E": "Empate", "D": "Derrota"}
    )
    recent["xG"] = recent["xg_favor"]
    recent["xGA"] = recent["xg_contra"]
    recent["Elo"] = recent["elo"]
    st.dataframe(
        recent[
            [
                "fecha",
                "Rival",
                "condicion",
                "Marcador",
                "Resultado",
                "xG",
                "xGA",
                "Elo",
            ]
        ].rename(
            columns={
                "fecha": "Fecha",
                "condicion": "Condición",
            }
        ),
        hide_index=True,
        width="stretch",
        column_config={
            "xG": st.column_config.NumberColumn("xG", format="%.2f"),
            "xGA": st.column_config.NumberColumn("xGA", format="%.2f"),
            "Elo": st.column_config.NumberColumn(format="%d"),
        },
    )
else:
    st.caption("No hay partidos recientes para este equipo.")
