"""Próxima jornada: tarjetas con pronóstico, acceso al centro de partido e IA."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from common import (
    footer,
    BLUE,
    OUTCOME_LABELS,
    PRIMARY,
    analyze_match,
    anim_cls,
    best_probability,
    bets_match,
    chart_donut,
    chart_grouped_bars,
    chart_probabilities,
    chart_ranking,
    crest,
    error_banner,
    initials,
    kpi_row,
    kv_list,
    load_jornada,
    mark_seen,
    mobile_nav,
    match_card,
    match_key_of,
    num,
    page_header,
    page_skeleton,
    section,
    stream_out,
    short_date,
    team,
    topbar,
)

PAGE = "jornada"
ANIM = anim_cls(PAGE)

st.session_state.setdefault("analysis", {})
st.session_state.setdefault("bets", {})

topbar()
mobile_nav(PAGE)

_skel = page_skeleton()
data, error = load_jornada()
_skel.empty()
if not data:
    error_banner(error)
    mark_seen(PAGE)
    st.stop()

partidos = data["partidos"]
kpis = data["kpis"]

if not partidos:
    st.info("No hay próximos partidos disponibles en este momento.")
    mark_seen(PAGE)
    st.stop()

page_header(
    "Jornada",
    "El próximo",
    "asalto",
    "Los diez siguientes partidos con el pronóstico 1X2, el contexto de cada "
    "equipo y la lectura del analista IA.",
    anim=ANIM,
)


def match_key(item: dict) -> str:
    return match_key_of(item)


@st.dialog("Análisis táctico", icon=":material/insights:")
def analysis_dialog(item: dict) -> None:
    key = match_key(item)
    fresh = key not in st.session_state.analysis
    if fresh:
        with st.spinner("El analista está escribiendo…"):
            result, failure = analyze_match(
                item["local"], item["visitante"], str(item["fecha"])[:10]
            )
        if result:
            st.session_state.analysis[key] = result.get("analisis", "")
        else:
            st.error(f"No se pudo generar el análisis: {failure}")
            return
    st.html(
        '<div class="ai-head">'
        + crest(item["local"], 30)
        + f"<span>{team(item['local'])} vs {team(item['visitante'])}</span>"
        + crest(item["visitante"], 30)
        + "</div>"
    )
    if fresh:
        stream_out(st.session_state.analysis[key])
        st.toast("Análisis listo", icon=":material/check_circle:")
    else:
        st.markdown(st.session_state.analysis[key])


@st.dialog("Estrategia de apuestas", icon=":material/attach_money:")
def bets_dialog(item: dict) -> None:
    key = match_key(item)
    fresh = key not in st.session_state.bets
    if fresh:
        with st.spinner("Evaluando mercados…"):
            result, failure = bets_match(
                item["local"], item["visitante"], str(item["fecha"])[:10]
            )
        if result:
            st.session_state.bets[key] = result.get("analisis", "")
        else:
            st.error(f"No se pudo generar la estrategia: {failure}")
            return
    st.html(
        '<div class="ai-head">'
        + crest(item["local"], 30)
        + f"<span>{team(item['local'])} vs {team(item['visitante'])}</span>"
        + crest(item["visitante"], 30)
        + "</div>"
    )
    if fresh:
        stream_out(st.session_state.bets[key])
        st.toast("Estrategia lista", icon=":material/check_circle:")
    else:
        st.markdown(st.session_state.bets[key])


# ---------------------------------------------------------------------------
# Tarjetas primero: lo importante en el primer viewport
# ---------------------------------------------------------------------------

columns = st.columns(2, gap="large")
for index, item in enumerate(partidos):
    key = match_key(item)
    prob_local = float(item.get("prob_local") or 0)
    prob_empate = float(item.get("prob_empate") or 0)
    prob_visitante = float(item.get("prob_visitante") or 0)
    best = max(prob_local, prob_empate, prob_visitante)
    pronostico = item.get("pronostico")
    badge = OUTCOME_LABELS.get(str(pronostico), "Sin pronóstico")
    extra = (
        '<div class="lali-jornada-veredicto" style="margin-top:.7rem;display:flex;justify-content:space-between;'
        'align-items:center;gap:.5rem;">'
        '<span class="lali-badge" style="background:var(--accent-soft);'
        'color:var(--accent);">Pronóstico · '
        f"{badge}</span>"
        f'<span class="lali-muted" style="font-size:.75rem;">Confianza '
        f"{best * 100:.0f}%</span></div>"
    )
    meta = [
        (
            "Elo",
            f"{num(item.get('elo_local'), 0)} · {num(item.get('elo_visitante'), 0)}",
        ),
        (
            "Racha",
            f"{item.get('racha_local') or '—'} · {item.get('racha_visitante') or '—'}",
        ),
        (
            "xG últimos 5",
            f"{num(item.get('xg_local'))} · {num(item.get('xg_visitante'))}",
        ),
    ]
    with columns[index % 2]:
        st.html(
            match_card(
                item["local"],
                item["visitante"],
                item["fecha"],
                probs=(prob_local, prob_empate, prob_visitante),
                meta=meta,
                extra=extra,
                i=index,
                anim=ANIM,
            )
        )
        b1, b2, b3 = st.columns(3)
        with b1:
            if st.button(
                "Ver partido",
                key=f"go_{key}",
                width="stretch",
                icon=":material/stadium:",
                type="primary",
            ):
                st.session_state["match_center_preselect"] = key
                st.switch_page("app_pages/partido.py")
        with b2:
            if st.button(
                "Análisis IA",
                key=f"an_{key}",
                width="stretch",
                icon=":material/insights:",
            ):
                analysis_dialog(item)
        with b3:
            if st.button(
                "Apuestas",
                key=f"be_{key}",
                width="stretch",
                icon=":material/attach_money:",
            ):
                bets_dialog(item)
        st.html(
            '<details class="lali-jornada-contexto"><summary>Contexto del partido</summary>'
            + kv_list(meta)
            + '</details>'
        )

st.write("")

# ---------------------------------------------------------------------------
# Vista de la jornada: lo secundario, plegado
# ---------------------------------------------------------------------------

with st.expander("Vista de la jornada", icon=":material/bar_chart:"):
    st.html(
        kpi_row(
            [
                ("Partidos", kpis["total"], "en la jornada"),
                ("Confianza media", f"{kpis['confianza_media']:.1f}%", "del pronóstico más probable"),
                ("Favoritos locales", kpis["favoritos_local"], f"empates {kpis['favoritos_empate']}"),
                ("Favoritos visitantes", kpis["favoritos_visitante"], "victorias a domicilio"),
            ]
        )
    )

    st.write("")

    prob_rows = []
    conf_rows = []
    for item in partidos:
        prob_rows.append(
            {
                "partido": f"{team(item['local'])} – {team(item['visitante'])}",
                "Local": round(float(item.get("prob_local") or 0) * 100, 1),
                "Empate": round(float(item.get("prob_empate") or 0) * 100, 1),
                "Visitante": round(float(item.get("prob_visitante") or 0) * 100, 1),
            }
        )
        conf_rows.append(
            {"partido": f"{team(item['local'])} – {team(item['visitante'])}", "confianza": round(best_probability(item) * 100, 1)}
        )

    section("Probabilidades por partido", "Reparto 1X2 del modelo para cada encuentro")
    left, right = st.columns([1.65, 1], gap="large")
    with left:
        chart_probabilities(
            pd.DataFrame(prob_rows),
            "partido",
            height=min(520, 90 + len(prob_rows) * 38),
            alt="Probabilidad de victoria local, empate y victoria visitante en cada partido",
        )
    with right:
        chart_donut(
            ["Local", "Empate", "Visitante"],
            [
                kpis["favoritos_local"],
                kpis["favoritos_empate"],
                kpis["favoritos_visitante"],
            ],
            center_label=str(kpis["total"]),
            height=300,
            alt="Reparto de pronósticos favoritos de la jornada",
        )
        st.caption("Número de partidos en los que el modelo favorece a cada resultado.")

    st.write("")

    section("Confianza", "Qué partidos son más predecibles")
    chart_ranking(
        pd.DataFrame(conf_rows),
        "partido",
        "confianza",
        color=PRIMARY,
        height=min(460, 90 + len(conf_rows) * 36),
        suffix="%",
        alt="Confianza del pronóstico en cada partido",
    )
    st.caption(
        "Confianza: probabilidad del resultado más probable; no es una medida "
        "de acierto garantizado, sino de separación entre clases."
    )

    st.write("")

    xg_rows = [
        {
            "partido": f"{initials(item['local'])}–{initials(item['visitante'])}",
            "xG local": item.get("xg_local") or 0,
            "xG visitante": item.get("xg_visitante") or 0,
        }
        for item in partidos
    ]
    if xg_rows:
        section("xG de la jornada", "Goles esperados (últimos 5) de local y visitante")
        chart_grouped_bars(
            pd.DataFrame(xg_rows),
            "partido",
            ["xG local", "xG visitante"],
            colors=(PRIMARY, BLUE),
            height=min(460, 90 + len(xg_rows) * 36),
            suffix="",
            labels=False,
            alt="xG de local y visitante en cada partido de la jornada",
        )
        st.caption("Códigos del eje X: iniciales del equipo local y del visitante.")

# Auto-refresh: solo si hoy hay partido (en curso o por empezar), cada 2 min.
from datetime import date as _date

_hoy = _date.today().isoformat()
_hay_partido_hoy = False
for _p in (data or {}).get("partidos", []):
    if str(_p.get("fecha")) == _hoy:
        _hay_partido_hoy = True
        break
if _hay_partido_hoy:

    @st.fragment(run_every=120)
    def _tick():
        st.caption("Hay fútbol hoy: los marcadores se actualizan solos durante los partidos.")

    _tick()

footer()

mark_seen(PAGE)
