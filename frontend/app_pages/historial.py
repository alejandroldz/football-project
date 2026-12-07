"""Historial de predicciones: lo que dijo el modelo y lo que pasó en cada partido."""

from __future__ import annotations

import html

import streamlit as st

from common import (
    footer,
    OUTCOME_LABELS,
    anim_cls,
    crest,
    error_banner,
    goals_detail_html,
    kpi_row,
    load_history,
    mark_seen,
    mobile_nav,
    match_card,
    page_header,
    page_skeleton,
    team,
    topbar,
)

PAGE = "historial"
ANIM = anim_cls(PAGE)

GOLES_LABELS = {"MAS_2_5": "Más de 2.5", "MENOS_2_5": "Menos de 2.5"}
PAGE_SIZE = 20

topbar()
mobile_nav(PAGE)

_skel = page_skeleton()
data, error = load_history()
_skel.empty()
if not data:
    error_banner(error)
    mark_seen(PAGE)
    st.stop()

partidos = data["partidos"]
resumen = data["resumen"]

page_header(
    "Historial",
    "Las predicciones,",
    "partido a partido",
    "Cada predicción 1X2 queda guardada y se completa con el resultado real "
    "en cuanto se juega el partido.",
    anim=ANIM,
)

st.html(
    f'<div class="{ANIM}" style="--i:1;">'
    + kpi_row(
        [
            ("Predicciones", resumen["total"], "guardadas"),
            ("Jugados", resumen["resueltos"], "con resultado real"),
            ("Pendientes", resumen["pendientes"], "por jugarse"),
        ]
    )
    + "</div>"
)

if not partidos:
    st.info("Todavía no hay predicciones guardadas.")
    mark_seen(PAGE)
    st.stop()

st.write("")


@st.fragment
def lista_partidos() -> None:
    with st.container(horizontal=True, vertical_alignment="bottom"):
        if "historial_search" not in st.session_state:
            qp = st.query_params.get("q")
            if qp:
                st.session_state["historial_search"] = qp
        search = st.text_input(
            "Buscar equipo", placeholder="Buscar equipo…",
            label_visibility="collapsed", key="historial_search",
        )
        estado = st.pills(
            "Estado", ["Todos", "Acertados", "Fallados", "Pendientes"],
            default="Todos",
            label_visibility="collapsed", key="historial_estado",
        )
    with st.container(horizontal=True, vertical_alignment="bottom"):
        meses = sorted({str(item["fecha"])[:7] for item in partidos if item.get("fecha")}, reverse=True)
        mes = st.selectbox(
            "Mes", ["Todos"] + meses,
            label_visibility="collapsed", key="historial_mes",
        )
        vista_tipo = st.segmented_control(
            "Vista", ["Tarjetas", "Compacta"],
            default="Tarjetas",
            label_visibility="collapsed", key="historial_vista",
        )
    if search and st.query_params.get("q") != search:
        st.query_params["q"] = search
    elif not search and "q" in st.query_params:
        del st.query_params["q"]

    def visible(item: dict) -> bool:
        texto = f"{item['local']} {item['visitante']} {team(item['local'])} {team(item['visitante'])}".lower()
        if search and search.lower() not in texto:
            return False
        if mes and mes != "Todos" and str(item.get("fecha", ""))[:7] != mes:
            return False
        return {
            "Todos": True,
            "Acertados": item["acierto"] is True,
            "Fallados": item["acierto"] is False,
            "Pendientes": item["acierto"] is None,
            None: True,
        }[estado]

    filtrados = [item for item in partidos if visible(item)]
    if not filtrados:
        st.info("No hay partidos que coincidan con los filtros.")
        return

    st.caption(f"{len(filtrados)} partidos")

    mostrar = st.session_state.get("historial_mostrar", PAGE_SIZE)
    vista = filtrados[:mostrar]

    def insignia(item: dict) -> str:
        if item["acierto"] is None:
            lineas = [("Pendiente", "#9AA4B2")]
        elif item["acierto"]:
            lineas = [("✔ Acierto", "#4ADE80")]
        else:
            lineas = [("✘ Fallo", "#F87171")]
        if item.get("acierto_goles") is not None:
            lineas.append(
                ("Goles ✔", "#4ADE80") if item["acierto_goles"] else ("Goles ✘", "#F87171")
            )
        filas = "".join(
            f'<div style="color:{color};">{html.escape(texto)}</div>' for texto, color in lineas
        )
        return f'<div style="margin-top:.6rem;text-align:right;font-weight:700;">{filas}</div>'

    if vista_tipo == "Compacta":
        meses_es = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]

        def marca(ok) -> str:
            return "✔" if ok is True else ("✘" if ok is False else "·")

        def color_marca(ok) -> str:
            return "#4ADE80" if ok is True else ("#F87171" if ok is False else "#9AA4B2")

        filas_html = []
        for item in filtrados:
            fecha = str(item.get("fecha", ""))
            fecha_txt = fecha
            try:
                a, m, d = fecha[:4], int(fecha[5:7]), int(fecha[8:10])
                fecha_txt = f"{d} {meses_es[m - 1]} {a}"
            except (ValueError, IndexError):
                pass
            resultado = (
                f"{int(item['goles_local'])}-{int(item['goles_visitante'])}"
                if item.get("goles_local") is not None
                else "—"
            )
            color = color_marca(item["acierto"])
            color_goles = color_marca(item.get("acierto_goles"))
            filas_html.append(
                "<tr>"
                f'<td style="text-align:left;">{html.escape(fecha_txt)}</td>'
                f'<td style="text-align:left;"><span class="eq">{crest(item["local"], 18)}'
                f'{html.escape(team(item["local"]))} – {html.escape(team(item["visitante"]))}'
                f'{crest(item["visitante"], 18)}</span></td>'
                f"<td>{html.escape(OUTCOME_LABELS[item['prediction']])}</td>"
                f"<td>{resultado}</td>"
                f'<td style="color:{color};font-weight:800;">{marca(item["acierto"])}</td>'
                f'<td style="color:{color_goles};">{marca(item.get("acierto_goles"))}</td>'
                "</tr>"
            )
        st.html(
            '<div class="lali-scroll"><table><thead><tr>'
            '<th style="text-align:left;">Fecha</th><th style="text-align:left;">Partido</th>'
            "<th>Predicción</th><th>Resultado</th><th>1X2</th><th>Goles</th>"
            "</tr></thead><tbody>" + "".join(filas_html) + "</tbody></table></div>"
        )
        return

    columnas = st.columns(2, gap="small")
    for indice, item in enumerate(vista):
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
                    anim=(
                        f"{ANIM} hist-win" if item["acierto"] is True
                        else f"{ANIM} hist-fail" if item["acierto"] is False
                        else ANIM
                    ),
                )
            )
            if item.get("goles_detalle"):
                titulo = GOLES_LABELS.get(item.get("prediction_goles"), "Predicción de goles")
                with st.expander(f"Goles: {titulo}"):
                    st.html(goals_detail_html(item))

    if len(filtrados) > mostrar:
        if st.button(
            f"Mostrar más ({len(filtrados) - mostrar} restantes)",
            icon=":material/expand_more:",
            key="historial_mas",
            width="stretch",
        ):
            st.session_state["historial_mostrar"] = mostrar + PAGE_SIZE
            st.rerun(scope="fragment")


lista_partidos()

footer()

mark_seen(PAGE)
