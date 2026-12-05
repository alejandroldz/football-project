"""Clasificación de una temporada: tabla propia, carrera por jornada y bump."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from common import (
    anim_cls,
    chart_evolution,
    chart_race,
    crest,
    error_banner,
    form_pills,
    load_evolution,
    load_seasons,
    load_standings,
    mark_seen,
    page_header,
    section,
    team,
    topbar,
)

PAGE = "clasificacion"
ANIM = anim_cls(PAGE)

topbar()

catalog, error = load_seasons()
if not catalog:
    error_banner(error)
    mark_seen(PAGE)
    st.stop()

temporadas = [item["temporada"] for item in catalog["temporadas"]]
temporadas.reverse()

if not temporadas:
    st.warning("No hay temporadas disponibles en el dataset.")
    mark_seen(PAGE)
    st.stop()

page_header(
    "Clasificación",
    "La tabla,",
    "jornada a jornada",
    "Reconstruida partido a partido: puntos, diferencia de goles, forma "
    "reciente y la carrera completa de la temporada.",
    anim=ANIM,
)

header_left, header_right = st.columns([3, 1], vertical_alignment="bottom")
with header_left:
    st.caption("Elige la temporada y cambia entre vista compacta y completa.")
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
    mark_seen(PAGE)
    st.stop()

tabla = pd.DataFrame(data["tabla"])

if tabla.empty:
    st.info("Esta temporada todavía no tiene partidos.")
    mark_seen(PAGE)
    st.stop()

# ---------------------------------------------------------------------------
# Tabla HTML propia (patrón sm-table) con zonas y forma
# ---------------------------------------------------------------------------

st.html(
    """
    <style>
    .cl-table { display:grid; gap:.3rem; }
    .cl-row {
      display:grid;
      grid-template-columns: 2rem minmax(140px,1.6fr) 2.6rem minmax(90px,1fr) 3rem 6.4rem;
      align-items:center; gap:.6rem;
      padding:.42rem .8rem; border-radius:12px;
      border:1px solid var(--border-1);
      border-left:3px solid transparent;
      background:rgba(13,21,16,0.55);
      font-size:.84rem; color:var(--text-2);
    }
    .cl-row.head { background:none; border:none; font-size:.66rem; letter-spacing:.14em;
      text-transform:uppercase; color:var(--text-3); font-weight:700; padding-bottom:0; }
    .cl-row:not(.head) { transition: border-color 160ms ease, transform 160ms ease; }
    @media (hover:hover) { .cl-row:not(.head):hover { border-color:var(--border-accent); } }
    .cl-pos { font-weight:800; color:var(--text-3); text-align:center; font-variant-numeric:tabular-nums; }
    .cl-team { display:flex; align-items:center; gap:.55rem; min-width:0; font-weight:700; color:var(--text-1); }
    .cl-team span:last-child { overflow-wrap:anywhere; }
    .cl-num { text-align:right; font-variant-numeric:tabular-nums; }
    .cl-pts { display:flex; align-items:center; gap:.5rem; }
    .cl-pts b { color:var(--text-1); font-size:.92rem; min-width:1.6rem; text-align:right; font-variant-numeric:tabular-nums; }
    .cl-pts .bar { flex:1; height:6px; border-radius:999px; background:rgba(255,255,255,.06); overflow:hidden; }
    .cl-pts .bar i { display:block; height:100%; border-radius:999px; background:linear-gradient(90deg, rgba(163,230,53,.5), var(--accent)); }
    .cl-z1 { border-left-color: #63B3ED; }
    .cl-z2 { border-left-color: #F6AD55; }
    .cl-z3 { border-left-color: #B794F4; }
    .cl-z4 { border-left-color: #F87171; }
    @media (max-width: 760px) {
      .cl-row { grid-template-columns: 1.6rem minmax(0,1fr) 2.6rem auto; }
      .cl-row .hide-m { display:none; }
    }
    </style>
    """
)

total_equipos = len(tabla)
max_pts = max(int(tabla["puntos"].max()), 1)


def zona(pos: int) -> str:
    if pos <= 4:
        return "cl-z1"
    if pos <= 6:
        return "cl-z2"
    if pos == 7:
        return "cl-z3"
    if pos > total_equipos - 3:
        return "cl-z4"
    return ""


vista = st.segmented_control(
    "Vista de la tabla",
    ["Compacta", "Completa"],
    default="Compacta",
    key="standings_view",
    label_visibility="collapsed",
)

filas = [
    '<div class="cl-row head"><span></span><span>Equipo</span>'
    '<span class="cl-num">PJ</span><span>Pts</span><span class="cl-num hide-m">DG</span>'
    '<span class="hide-m">Forma</span></div>'
]
for _, row in tabla.iterrows():
    pos = int(row["posicion"])
    dg = int(row["diferencia"])
    dg_txt = f"+{dg}" if dg > 0 else str(dg)
    pts = int(row["puntos"])
    filas.append(
        f'<div class="cl-row {zona(pos)}">'
        f'<span class="cl-pos">{pos}</span>'
        f'<span class="cl-team">{crest(row["equipo"], 26)}<span>{html.escape(team(row["equipo"]))}</span></span>'
        f'<span class="cl-num">{int(row["partidos"])}</span>'
        f'<span class="cl-pts"><b>{pts}</b><span class="bar"><i style="width:{pts / max_pts * 100:.1f}%"></i></span></span>'
        f'<span class="cl-num hide-m">{dg_txt}</span>'
        f'<span class="hide-m">{form_pills(row["forma"])}</span>'
        "</div>"
    )
st.html(
    f'<div class="{ANIM}" style="--i:1;"><div class="cl-table">' + "".join(filas) + "</div></div>"
)
st.caption(
    "Borde izquierdo: Champions (1-4), Europa (5-6), Conference (7) y descenso "
    "(últimos 3)."
)

if vista == "Completa":
    st.write("")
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
            "xG": tabla["xg_favor"],
            "xGA": tabla["xg_contra"],
            "Pts": tabla["puntos"],
            "Elo": tabla["elo"],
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
            "xG": st.column_config.NumberColumn(format="%.2f"),
            "xGA": st.column_config.NumberColumn(format="%.2f"),
            "Elo": st.column_config.NumberColumn(format="%d"),
        },
    )

st.write("")

# ---------------------------------------------------------------------------
# Carrera de la clasificación + bump chart
# ---------------------------------------------------------------------------

evolution, ev_error = load_evolution(season)
if evolution and evolution.get("series"):
    section("Carrera de la clasificación", "Mueve la jornada y mira quién mandaba")
    jornada_sel = st.slider(
        "Jornada",
        1,
        int(evolution["jornadas"]),
        int(evolution["jornadas"]),
        key="standings_race_round",
        label_visibility="collapsed",
    )
    chart_race(evolution["series"], jornada_sel, height=max(420, 24 * len(evolution["series"]) + 80))

    st.write("")
    section("El gusano", "Posición jornada a jornada; arriba se está mejor")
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

mark_seen(PAGE)
