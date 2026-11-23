"""Clasificación de una temporada con evolución jornada a jornada."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from common import (
    PRIMARY,
    chart_evolution,
    chart_scatter,
    crest,
    error_banner,
    form_pills,
    form_text,
    hero,
    load_evolution,
    load_seasons,
    load_standings,
    section,
    team,
    thousands,
)

catalog, error = load_seasons()
if not catalog:
    error_banner(error)
    st.stop()

temporadas = [item["temporada"] for item in catalog["temporadas"]]
temporadas.reverse()

if not temporadas:
    st.warning("No hay temporadas disponibles en el dataset.")
    st.stop()

header_left, header_right = st.columns([3, 1], vertical_alignment="bottom")
with header_left:
    st.caption("Clasificación reconstruida partido a partido")
with header_right:
    season = st.selectbox(
        "Temporada",
        temporadas,
        label_visibility="collapsed",
        key="standings_season",
    )

data, error = load_standings(season)
if not data:
    error_banner(error)
    st.stop()

tabla = pd.DataFrame(data["tabla"])
leader = tabla.iloc[0] if not tabla.empty else None

hero(
    "Clasificación",
    "La temporada",
    season,
    (
        f"{data['partidos']} partidos disputados y {data['equipos']} equipos. "
        "Puntos, diferencia de goles, forma reciente y fuerza Elo calculados "
        "con el histórico completo del campeonato."
    ),
    chips=[
        ("Líder", team(leader["equipo"]) if leader is not None else "—"),
        ("Puntos", thousands(leader["puntos"]) if leader is not None else "—"),
        ("Partidos", thousands(data["partidos"])),
        ("Equipos", thousands(data["equipos"])),
    ],
)

st.write("")

if not tabla.empty:
    podium = tabla.head(3).reset_index(drop=True)
    columns = st.columns(3, gap="small")
    for index, column in enumerate(columns):
        if index >= len(podium):
            continue
        row = podium.iloc[index]
        with column:
            st.html(
                f"""
                <div class="lali-match" style="text-align:center;padding:1.2rem 1rem;">
                  <div style="display:flex;justify-content:center;margin-bottom:.6rem;">
                    {crest(row['equipo'], 56)}
                  </div>
                  <div class="lali-muted" style="font-size:.72rem;letter-spacing:.16em;
                       text-transform:uppercase;">#{int(row['posicion'])}</div>
                  <div class="lali-strong" style="font-size:1.05rem;margin:.15rem 0 .45rem;">
                    {team(row['equipo'])}
                  </div>
                  <div style="font-size:1.9rem;font-weight:800;color:#a3d99e;line-height:1;">
                    {int(row['puntos'])}
                  </div>
                  <div class="lali-muted" style="font-size:.72rem;margin-bottom:.55rem;">puntos</div>
                  {form_pills(row['forma'])}
                </div>
                """
            )

st.write("")

section("Tabla completa", "Ordenada por puntos, diferencia de goles y goles a favor")
display = pd.DataFrame(
    {
        "Pos": tabla["posicion"],
        "Equipo": tabla["equipo"].apply(team),
        "PJ": tabla["partidos"],
        "G": tabla["ganados"],
        "E": tabla["empatados"],
        "P": tabla["perdidos"],
        "GF": tabla["goles_favor"],
        "GC": tabla["goles_contra"],
        "DG": tabla["diferencia"],
        "Pts": tabla["puntos"],
        "Pts/P": tabla["puntos_por_partido"],
        "Forma": tabla["forma"].apply(form_text),
        "Racha": tabla["racha"],
        "Elo": tabla["elo"],
        "xG": tabla["xg_favor"],
        "xGA": tabla["xg_contra"],
    }
)
st.dataframe(
    display,
    hide_index=True,
    width="stretch",
    height=min(720, 42 + len(display) * 35),
    column_config={
        "Pos": st.column_config.NumberColumn(width="small"),
        "Equipo": st.column_config.TextColumn(width="medium"),
        "Pts": st.column_config.ProgressColumn(
            "Pts",
            min_value=0,
            max_value=int(max(display["Pts"].max(), 1)),
            format="%d",
        ),
        "Pts/P": st.column_config.NumberColumn("Pts/P", format="%.2f"),
        "Forma": st.column_config.TextColumn(width="small"),
        "Elo": st.column_config.NumberColumn(format="%d"),
        "xG": st.column_config.NumberColumn("xG", format="%.2f"),
        "xGA": st.column_config.NumberColumn("xGA", format="%.2f"),
    },
)

st.write("")

section("Evolución de la clasificación", "Posición jornada a jornada")
evolution, ev_error = load_evolution(season)
if evolution and evolution.get("series"):
    limit = st.segmented_control(
        "Equipos a mostrar",
        ["Top 6", "Top 10", "Todos"],
        default="Top 10",
        key="standings_evolution_limit",
        label_visibility="collapsed",
    )
    take = {"Top 6": 6, "Top 10": 10, "Todos": None}.get(limit or "Top 10", 10)
    chart_evolution(evolution["series"][:take], evolution["jornadas"], height=430)
else:
    st.caption("No se pudo cargar la evolución de esta temporada.")

st.write("")

section("Puntos frente a Elo", "Rendimiento real contra la fuerza del modelo")
scatter = tabla.dropna(subset=["elo", "puntos"]).copy()
if not scatter.empty:
    scatter["nombre"] = scatter["equipo"].apply(team)
    chart_scatter(
        scatter,
        "elo",
        "puntos",
        "nombre",
        color=PRIMARY,
        height=400,
        x_name="Elo previo",
        y_name="Puntos",
        alt="Puntos obtenidos frente a Elo de cada equipo",
    )
    st.caption(
        "Los equipos por encima de la nube de puntos rinden por encima de su "
        "fuerza Elo; los de debajo, por debajo."
    )
else:
    st.caption("Sin datos Elo suficientes para esta temporada.")

with st.expander("Detalle de la temporada", icon=":material/calendar_month:"):
    detalle = catalog["temporadas"]
    for item in detalle:
        if item["temporada"] == season:
            st.markdown(
                f"- **Inicio:** {item['fecha_inicio']}\n"
                f"- **Fin:** {item['fecha_fin']}\n"
                f"- **Partidos:** {item['partidos']}\n"
                f"- **Equipos:** {item['equipos']}"
            )
            break
