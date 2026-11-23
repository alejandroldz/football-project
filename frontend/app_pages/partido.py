"""Centro de partido: probabilidades, radar, H2H y análisis IA."""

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
    chart_gauge,
    chart_line,
    chart_radar,
    crest,
    error_banner,
    form_pills,
    hero,
    kv_list,
    load_h2h,
    load_jornada,
    load_team,
    num,
    pct,
    section,
    short_date,
    team,
)

st.session_state.setdefault("analysis", {})
st.session_state.setdefault("bets", {})

data, error = load_jornada()
if not data:
    error_banner(error)
    st.stop()

partidos = data["partidos"]
if not partidos:
    st.info("No hay próximos partidos disponibles.")
    st.stop()

options = {
    f"{team(item['local'])} vs {team(item['visitante'])} · {short_date(item['fecha'])}": item
    for item in partidos
}
selected = st.selectbox(
    "Partido",
    list(options),
    key="match_center_select",
    label_visibility="collapsed",
)
item = options[selected]

local = item["local"]
visitante = item["visitante"]
fecha = str(item["fecha"])[:10]
key = f"{local}|{visitante}|{fecha}"

prob_local = float(item.get("prob_local") or 0)
prob_empate = float(item.get("prob_empate") or 0)
prob_visitante = float(item.get("prob_visitante") or 0)
best = max(prob_local, prob_empate, prob_visitante)

local_profile, local_error = load_team(local, None, 12)
visitante_profile, visitante_error = load_team(visitante, None, 12)
h2h, h2h_error = load_h2h(local, visitante)

hero(
    "Centro de partido",
    team(local),
    f"vs {team(visitante)}",
    (
        f"{short_date(fecha)} · Pronóstico del modelo: "
        f"{OUTCOME_LABELS.get(str(item.get('pronostico')), 'sin pronóstico')} "
        f"con una confianza del {best * 100:.0f}%. Comparativa de perfiles, "
        "historial directo y lectura del analista IA."
    ),
    chips=[
        ("Pronóstico", OUTCOME_LABELS.get(str(item.get("pronostico")), "—")),
        ("Confianza", pct(best * 100, 1)),
        ("Elo local", num(item.get("elo_local"), 0)),
        ("Elo visitante", num(item.get("elo_visitante"), 0)),
    ],
)

st.write("")

section("Probabilidades 1X2", "Salida calibrada del modelo XGBoost")
g1, g2, g3 = st.columns(3, gap="small")
with g1:
    chart_gauge(prob_local * 100, "Victoria local", PRIMARY)
with g2:
    chart_gauge(prob_empate * 100, "Empate", ORANGE)
with g3:
    chart_gauge(prob_visitante * 100, "Victoria visitante", BLUE)

st.write("")

section("Duelo de perfiles", "Radar normalizado frente a la media de la liga")
left, right = st.columns([1.25, 1], gap="large")
with left:
    if (
        local_profile
        and visitante_profile
        and local_profile.get("radar")
        and visitante_profile.get("radar")
    ):
        chart_radar(
            local_profile["radar"]["etiquetas"],
            {
                team(local): local_profile["radar"]["equipo"],
                team(visitante): visitante_profile["radar"]["equipo"],
            },
            colors=(PRIMARY, BLUE),
            height=400,
            alt=f"Radar comparativo de {team(local)} y {team(visitante)}",
        )
    else:
        st.caption("No se pudieron cargar los perfiles de ambos equipos.")
with right:
    comp_local = kv_list(
        [
            ("Posición", f"#{local_profile['resumen']['posicion']}" if local_profile else "—"),
            ("Puntos", local_profile["resumen"]["puntos"] if local_profile else "—"),
            ("Pts/partido", num(local_profile["resumen"]["puntos_por_partido"]) if local_profile else "—"),
            ("Elo", num(item.get("elo_local"), 0)),
            ("xG (5)", num(item.get("xg_local"))),
            ("Goles (5)", num(item.get("goles_local"))),
            ("Racha", item.get("racha_local") or "—"),
        ]
    )
    comp_visitante = kv_list(
        [
            ("Posición", f"#{visitante_profile['resumen']['posicion']}" if visitante_profile else "—"),
            ("Puntos", visitante_profile["resumen"]["puntos"] if visitante_profile else "—"),
            ("Pts/partido", num(visitante_profile["resumen"]["puntos_por_partido"]) if visitante_profile else "—"),
            ("Elo", num(item.get("elo_visitante"), 0)),
            ("xG (5)", num(item.get("xg_visitante"))),
            ("Goles (5)", num(item.get("goles_visitante"))),
            ("Racha", item.get("racha_visitante") or "—"),
        ]
    )
    c1, c2 = st.columns(2)
    with c1:
        st.html(
            f'<div class="lali-match"><div style="display:flex;align-items:center;gap:.5rem;'
            f'margin-bottom:.4rem;">{crest(local, 32)}<span class="lali-strong">'
            f"{team(local)}</span></div>{comp_local}"
            + (
                f'<div style="margin-top:.55rem;">{form_pills(local_profile["forma"])}</div>'
                if local_profile
                else ""
            )
            + "</div>"
        )
    with c2:
        st.html(
            f'<div class="lali-match"><div style="display:flex;align-items:center;gap:.5rem;'
            f'margin-bottom:.4rem;">{crest(visitante, 32)}<span class="lali-strong">'
            f"{team(visitante)}</span></div>{comp_visitante}"
            + (
                f'<div style="margin-top:.55rem;">{form_pills(visitante_profile["forma"])}</div>'
                if visitante_profile
                else ""
            )
            + "</div>"
        )

st.write("")

section("Historial directo", "Enfrentamientos entre ambos equipos")
if h2h and h2h.get("partidos"):
    left, right = st.columns([1, 1.4], gap="large")
    with left:
        chart_donut(
            [team(local), "Empates", team(visitante)],
            [
                h2h["victorias_local"],
                h2h["empates"],
                h2h["victorias_visitante"],
            ],
            colors=(PRIMARY, ORANGE, BLUE),
            center_label=str(h2h["partidos"]),
            height=300,
            alt="Reparto de victorias y empates en el historial directo",
        )
        st.caption(
            f"{h2h['partidos']} partidos · {h2h['media_goles']} goles por partido · "
            f"ambos marcan {pct(h2h['ambos_marcan'], 0)}"
        )
    with right:
        recent = pd.DataFrame(h2h["ultimos"])
        if not recent.empty:
            recent["Partido"] = recent.apply(
                lambda row: f"{team(row['local'])} {row['goles_local']}-{row['goles_visitante']} {team(row['visitante'])}",
                axis=1,
            )
            st.dataframe(
                recent[["fecha", "Partido", "ganador"]].rename(
                    columns={"fecha": "Fecha", "ganador": "Ganador"}
                ),
                hide_index=True,
                width="stretch",
            )
else:
    st.caption("Sin enfrentamientos directos registrados entre estos equipos.")

st.write("")

section("Evolución Elo", "Trayectoria reciente de cada equipo")
left, right = st.columns(2, gap="large")
for column, profile, name, color in (
    (left, local_profile, local, PRIMARY),
    (right, visitante_profile, visitante, BLUE),
):
    with column:
        st.markdown(f"**{team(name)}**")
        series = pd.DataFrame(profile.get("elo_serie", [])) if profile else pd.DataFrame()
        if not series.empty:
            series["fecha_corta"] = series["fecha"].apply(short_date)
            chart_line(
                series,
                "fecha_corta",
                ["elo"],
                colors=(color,),
                height=280,
                area=True,
                y_name="Elo",
                alt=f"Evolución del Elo de {team(name)}",
            )
        else:
            st.caption("Sin serie Elo disponible.")

st.write("")

section("Lectura del analista", "Informe táctico y estrategia de mercados")
b1, b2 = st.columns(2)
with b1:
    if st.button(
        "Generar análisis táctico",
        key=f"center_an_{key}",
        type="primary",
        width="stretch",
        icon=":material/insights:",
    ):
        with st.spinner("El analista está preparando el informe…"):
            result, failure = analyze_match(local, visitante, fecha)
        if result:
            st.session_state.analysis[key] = result.get("analisis", "")
        else:
            st.error(f"No se pudo generar el análisis: {failure}")
with b2:
    if st.button(
        "Generar estrategia de apuestas",
        key=f"center_be_{key}",
        width="stretch",
        icon=":material/attach_money:",
    ):
        with st.spinner("Evaluando mercados…"):
            result, failure = bets_match(local, visitante, fecha)
        if result:
            st.session_state.bets[key] = result.get("analisis", "")
        else:
            st.error(f"No se pudo generar la estrategia: {failure}")

if key in st.session_state.analysis:
    with st.expander("Análisis táctico", icon=":material/insights:", expanded=True):
        st.write(st.session_state.analysis[key])
if key in st.session_state.bets:
    with st.expander("Estrategia de apuestas", icon=":material/attach_money:", expanded=True):
        st.write(st.session_state.bets[key])
