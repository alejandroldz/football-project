"""Próxima jornada: fixtures, probabilidades 1X2 y accesos al analista."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from common import (
    BLUE,
    ORANGE,
    OUTCOME_LABELS,
    PRIMARY,
    analyze_match,
    bets_match,
    chart_donut,
    chart_grouped_bars,
    chart_probabilities,
    chart_ranking,
    error_banner,
    hero,
    initials,
    load_jornada,
    match_card,
    num,
    pct,
    section,
    team,
)

st.session_state.setdefault("analysis", {})
st.session_state.setdefault("bets", {})

data, error = load_jornada()
if not data:
    error_banner(error)
    st.stop()

partidos = data["partidos"]
kpis = data["kpis"]

if not partidos:
    st.info("No hay próximos partidos disponibles en este momento.")
    st.stop()

hero(
    "Jornada",
    "El próximo",
    "asalto",
    (
        "Los diez siguientes partidos de LaLiga con la predicción 1X2 del "
        "modelo XGBoost, el contexto de cada equipo y acceso directo al "
        "análisis táctico y a la estrategia de apuestas del analista IA."
    ),
    chips=[
        ("Partidos", kpis["total"]),
        ("Predicciones", kpis["predicciones"]),
        ("Confianza media", pct(kpis["confianza_media"], 1)),
        ("Favoritos local", kpis["favoritos_local"]),
    ],
    live=True,
)

st.write("")

m1, m2, m3, m4 = st.columns(4, gap="small")
with m1:
    st.metric(
        "Partidos",
        kpis["total"],
        "en la jornada",
        border=True,
        delta_color="off",
    )
with m2:
    st.metric(
        "Confianza media",
        pct(kpis["confianza_media"], 1),
        "del pronóstico más probable",
        border=True,
        delta_color="off",
    )
with m3:
    st.metric(
        "Favoritos locales",
        kpis["favoritos_local"],
        f"empates {kpis['favoritos_empate']}",
        border=True,
        delta_color="off",
    )
with m4:
    st.metric(
        "Favoritos visitantes",
        kpis["favoritos_visitante"],
        "victorias a domicilio",
        border=True,
        delta_color="off",
    )

st.write("")

with st.container(horizontal=True, vertical_alignment="bottom"):
    search = st.text_input(
        "Buscar equipo",
        placeholder="Buscar equipo…",
        label_visibility="collapsed",
        key="jornada_search",
    )
    fechas = sorted({str(item["fecha"])[:10] for item in partidos})
    date_filter = st.selectbox(
        "Fecha",
        ["Todas las fechas"] + fechas,
        label_visibility="collapsed",
        key="jornada_date",
    )

filtered = []
for item in partidos:
    text = f"{item['local']} {item['visitante']}".lower()
    if search and search.lower() not in text:
        continue
    if date_filter != "Todas las fechas" and str(item["fecha"])[:10] != date_filter:
        continue
    filtered.append(item)

if not filtered:
    st.info("No hay partidos que coincidan con los filtros.")
    st.stop()


def match_label(item: dict) -> str:
    return f"{team(item['local'])} – {team(item['visitante'])}"


prob_rows = []
conf_rows = []
xg_rows = []
for item in filtered:
    prob_rows.append(
        {
            "partido": match_label(item),
            "Local": round(float(item.get("prob_local") or 0) * 100, 1),
            "Empate": round(float(item.get("prob_empate") or 0) * 100, 1),
            "Visitante": round(float(item.get("prob_visitante") or 0) * 100, 1),
        }
    )
    best = max(
        float(item.get("prob_local") or 0),
        float(item.get("prob_empate") or 0),
        float(item.get("prob_visitante") or 0),
    )
    conf_rows.append({"partido": match_label(item), "confianza": round(best * 100, 1)})
    xg_rows.append(
        {
            "partido": f"{initials(item['local'])}–{initials(item['visitante'])}",
            "xG local": item.get("xg_local") or 0,
            "xG visitante": item.get("xg_visitante") or 0,
        }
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
        colors=(PRIMARY, ORANGE, BLUE),
        center_label=str(kpis["total"]),
        height=300,
        alt="Reparto de pronósticos favoritos de la jornada",
    )
    st.caption("Número de partidos en los que el modelo favorece a cada resultado.")

st.write("")

section("Confianza y contexto", "Qué partidos son más predecibles")
left, right = st.columns(2, gap="large")
with left:
    chart_ranking(
        pd.DataFrame(conf_rows),
        "partido",
        "confianza",
        color=PRIMARY,
        height=min(460, 90 + len(conf_rows) * 36),
        suffix="%",
        alt="Confianza del pronóstico en cada partido",
    )
with right:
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

st.write("")

section("Todos los partidos", "Tarjetas con pronóstico, Elo, xG y rachas")
columns = st.columns(2, gap="large")
for index, item in enumerate(filtered):
    key = f"{item['local']}|{item['visitante']}|{str(item['fecha'])[:10]}"
    prob_local = float(item.get("prob_local") or 0)
    prob_empate = float(item.get("prob_empate") or 0)
    prob_visitante = float(item.get("prob_visitante") or 0)
    best = max(prob_local, prob_empate, prob_visitante)
    pronostico = item.get("pronostico")
    badge = OUTCOME_LABELS.get(str(pronostico), "Sin pronóstico")
    extra = (
        '<div style="margin-top:.7rem;display:flex;justify-content:space-between;'
        'align-items:center;gap:.5rem;">'
        f'<span class="lali-badge" style="background:rgba(163,217,158,.14);'
        f'color:#a3d99e;">Pronóstico · {badge}</span>'
        f'<span class="lali-muted" style="font-size:.75rem;">Confianza '
        f"{best * 100:.0f}%</span></div>"
    )
    with columns[index % 2]:
        st.html(
            match_card(
                item["local"],
                item["visitante"],
                item["fecha"],
                probs=(prob_local, prob_empate, prob_visitante),
                meta=[
                    (
                        "Elo",
                        f"{num(item.get('elo_local'), 0)} · {num(item.get('elo_visitante'), 0)}",
                    ),
                    (
                        "xG últimos 5",
                        f"{num(item.get('xg_local'))} · {num(item.get('xg_visitante'))}",
                    ),
                    (
                        "Racha",
                        f"{item.get('racha_local') or '—'} · {item.get('racha_visitante') or '—'}",
                    ),
                ],
                extra=extra,
            )
        )
        b1, b2 = st.columns(2)
        with b1:
            if st.button(
                "Análisis IA",
                key=f"an_{key}",
                width="stretch",
                icon=":material/insights:",
            ):
                with st.spinner("El analista está escribiendo…"):
                    result, failure = analyze_match(
                        item["local"], item["visitante"], str(item["fecha"])[:10]
                    )
                if result:
                    st.session_state.analysis[key] = result.get("analisis", "")
                else:
                    st.error(f"No se pudo generar el análisis: {failure}")
        with b2:
            if st.button(
                "Apuestas",
                key=f"be_{key}",
                width="stretch",
                icon=":material/attach_money:",
            ):
                with st.spinner("Evaluando mercados…"):
                    result, failure = bets_match(
                        item["local"], item["visitante"], str(item["fecha"])[:10]
                    )
                if result:
                    st.session_state.bets[key] = result.get("analisis", "")
                else:
                    st.error(f"No se pudo generar la estrategia: {failure}")
        if key in st.session_state.analysis:
            with st.expander("Análisis táctico", icon=":material/insights:"):
                st.write(st.session_state.analysis[key])
        if key in st.session_state.bets:
            with st.expander("Estrategia de apuestas", icon=":material/attach_money:"):
                st.write(st.session_state.bets[key])
        st.write("")

with st.expander("Cómo leer las probabilidades", icon=":material/info:"):
    st.markdown(
        """
        - **Local / Empate / Visitante** son las probabilidades 1X2 que devuelve
          el modelo XGBoost entrenado con 161 features de contexto.
        - **Confianza** es la probabilidad del resultado más probable; no es una
          medida de acierto garantizado, sino de separación entre clases.
        - **xG** resume la calidad de las ocasiones recientes de cada equipo
          (media de los últimos 5 partidos).
        - El modelo acierta aproximadamente **1 de cada 2** partidos en test, muy
          por encima de una elección aleatoria, pero el fútbol conserva una parte
          importante de azar.
        """
    )
