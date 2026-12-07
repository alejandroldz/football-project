"""Clasificación de una temporada: tabla propia, carrera por jornada y bump."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from common import (
    footer,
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
    mobile_nav,
    page_header,
    page_skeleton,
    section,
    sparkline,
    team,
    topbar,
)

PAGE = "clasificacion"
ANIM = anim_cls(PAGE)

topbar()
mobile_nav(PAGE)

_skel = page_skeleton()
catalog, error = load_seasons()
_skel.empty()
if not catalog:
    error_banner(error)
    mark_seen(PAGE)
    st.stop()

temporadas = [item["temporada"] for item in catalog["temporadas"]]
temporadas.reverse()

if not temporadas:
    st.warning("No hay temporadas disponibles.")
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
    if "standings_season" not in st.session_state:
        qp = st.query_params.get("temporada")
        if qp in temporadas:
            st.session_state["standings_season"] = qp
    season = st.selectbox(
        "Temporada",
        temporadas,
        label_visibility="collapsed",
        key="standings_season",
    )
if st.query_params.get("temporada") != season:
    st.query_params["temporada"] = season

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
      grid-template-columns: 2rem minmax(140px,1.6fr) 2.6rem minmax(90px,1fr) 3rem 6.4rem 5.5rem;
      align-items:center; gap:.6rem;
      padding:.42rem .8rem; border-radius:12px;
      border:1px solid var(--border-1);
      border-left:3px solid transparent;
      background:rgba(13,21,16,0.55);
      font-size:.84rem; color:var(--text-2);
    }
    .cl-row.head { background:none; border:none; font-size:0.8rem; letter-spacing:.14em;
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
    .cl-spark { display:block; margin-left:auto; opacity:.9; }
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

@st.fragment
def tabla_y_carrera(tabla: pd.DataFrame, season: str) -> None:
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

    evolution, ev_error = load_evolution(season)
    evo_posiciones = (
        {item["equipo"]: item["posiciones"] for item in evolution.get("series", [])}
        if evolution
        else {}
    )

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
        '<span class="hide-m">Forma</span><span class="cl-num hide-m">Tendencia</span></div>'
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
            f'<span class="hide-m">{sparkline(evo_posiciones.get(row["equipo"]), menor_mejor=True)}</span>'
            "</div>"
        )
    st.html(
        f'<div class="{ANIM}" style="--i:1;"><div class="cl-table">' + "".join(filas) + "</div></div>"
    )
    st.caption(
        "Borde izquierdo: Champions (1-4), Europa (5-6), Conference (7) y descenso "
        "(últimos 3). PJ puede diferir entre equipos porque la jornada en curso no ha terminado."
    )

    if vista == "Completa":
        st.write("")
        columnas = [
            ("PJ", "partidos"), ("G", "ganados"), ("E", "empatados"), ("P", "perdidos"),
            ("GF", "goles_favor"), ("GC", "goles_contra"), ("DG", "diferencia"),
            ("xG", "xg_favor"), ("xGA", "xg_contra"), ("Pts", "puntos"), ("Elo", "elo"),
        ]

        def celda(clave: str, valor) -> str:
            if clave in ("xg_favor", "xg_contra"):
                return "—" if pd.isna(valor) else f"{float(valor):.2f}"
            return str(int(valor))

        head = (
            '<tr><th class="stk">#</th><th class="stk2">Equipo</th>'
            + "".join(f"<th>{etiqueta}</th>" for etiqueta, _ in columnas)
            + "</tr>"
        )
        cuerpo = []
        for _, row in tabla.iterrows():
            celdas = "".join(
                f'<td class="{"pts" if clave == "puntos" else ""}">{celda(clave, row[clave])}</td>'
                for _, clave in columnas
            )
            cuerpo.append(
                f'<tr><td class="stk">{int(row["posicion"])}</td>'
                f'<td class="stk2"><span class="eq">{crest(row["equipo"], 22)}'
                f'{html.escape(team(row["equipo"]))}</span></td>{celdas}</tr>'
            )
        st.html(
            '<div class="lali-scroll"><table><thead>'
            + head
            + "</thead><tbody>"
            + "".join(cuerpo)
            + "</tbody></table></div>"
        )

    st.write("")

    # ------------------------------------------------------------------
    # Carrera de la clasificación + bump chart
    # ------------------------------------------------------------------

    if evolution and evolution.get("series"):
        section("Carrera de la clasificación", "Dale al play y mira quién mandaba en cada jornada")
        chart_race(evolution["series"], height=max(420, 24 * len(evolution["series"]) + 80))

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
        chart_evolution(evolution["series"][:take], evolution["jornadas"], height=430, equipos_total=total_equipos)
    else:
        st.caption("No se pudo cargar la evolución de esta temporada.")


tabla_y_carrera(tabla, season)

footer()

mark_seen(PAGE)
