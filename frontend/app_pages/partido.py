"""Centro de partido: cabecera grande, cara a cara, H2H, forma y analista IA."""

from __future__ import annotations

import html
from urllib.parse import quote

import pandas as pd
import streamlit as st

from common import (
    footer,
    BLUE,
    OUTCOME_LABELS,
    PRIMARY,
    analyze_match,
    anim_cls,
    bets_match,
    chart_donut,
    chart_line,
    chart_radar,
    claves_partido,
    crest,
    crest_bg,
    error_banner,
    form_pills,
    kv_list,
    load_goles,
    load_h2h,
    load_jornada,
    load_team,
    mark_seen,
    match_key_of,
    match_pill,
    mobile_nav,
    num,
    page_skeleton,
    pct,
    results_ribbon,
    section,
    stream_out,
    short_date,
    team,
    topbar,
    tri_bar,
    weekday,
)

PAGE = "partido"
ANIM = anim_cls(PAGE)

st.session_state.setdefault("analysis", {})
st.session_state.setdefault("bets", {})

topbar()
mobile_nav(PAGE)
st.page_link(
    "app_pages/jornada.py", label="Volver a Jornada", icon=":material/arrow_back:"
)

_skel = page_skeleton()
data, error = load_jornada()
_skel.empty()
if not data:
    error_banner(error)
    mark_seen(PAGE)
    st.stop()

partidos = data["partidos"]
if not partidos:
    st.info("No hay próximos partidos disponibles.")
    mark_seen(PAGE)
    st.stop()

options = {match_pill(item): item for item in partidos}
by_key = {match_key_of(item): label for label, item in options.items()}
labels = list(options)

preseleccion = st.session_state.pop("match_center_preselect", None)
if preseleccion in by_key:
    st.session_state["match_center_pills"] = by_key[preseleccion]
elif "match_center_pills" not in st.session_state:
    qp = st.query_params.get("partido")
    if qp in by_key:
        st.session_state["match_center_pills"] = by_key[qp]

with st.container(key="lali-pills"):
    selected = st.pills(
        "Partido",
        labels,
        key="match_center_pills",
        label_visibility="collapsed",
    )
if not selected:
    selected = labels[0]
item = options[selected]

local = item["local"]
visitante = item["visitante"]
fecha = str(item["fecha"])[:10]
key = match_key_of(item)
if st.query_params.get("partido") != key:
    st.query_params["partido"] = key

prob_local = float(item.get("prob_local") or 0)
prob_empate = float(item.get("prob_empate") or 0)
prob_visitante = float(item.get("prob_visitante") or 0)
best = max(prob_local, prob_empate, prob_visitante)

local_profile, local_error = load_team(local, None, 12)
visitante_profile, visitante_error = load_team(visitante, None, 12)
h2h, h2h_error = load_h2h(local, visitante)

# ---------------------------------------------------------------------------
# Cabecera grande
# ---------------------------------------------------------------------------

hora = f" · {html.escape(str(item['hora']))}" if item.get("hora") else ""
st.html(
    f"""
    <div class="lali-hero {ANIM}" style="padding:1.8rem 2rem;">
      {crest_bg(local, 380, side="left", half=True)}
      {crest_bg(visitante, 380, side="right", half=True)}
      <div class="lali-eyebrow">Centro de partido</div>
      <div class="lali-versus">
        <div style="display:flex;align-items:center;gap:.8rem;min-width:0;">
          {crest(local, 72)}
          <div class="lali-versus-name">
            {html.escape(team(local))}
          </div>
        </div>
        <div class="lali-versus-date">
          {html.escape(weekday(fecha))}<br>
          <b style="color:var(--text-1);font-size:1rem;">{html.escape(short_date(fecha))}</b>{hora}
        </div>
        <div style="display:flex;align-items:center;gap:.8rem;flex-direction:row-reverse;min-width:0;">
          {crest(visitante, 72)}
          <div class="lali-versus-name" style="text-align:right;">
            {html.escape(team(visitante))}
          </div>
        </div>
      </div>
      <div style="position:relative;margin-top:1rem;">
        {tri_bar(prob_local, prob_empate, prob_visitante)}
      </div>
      <div class="lali-chips" style="margin-top:.9rem;">
        <span class="lali-chip">Pronóstico <b>{html.escape(OUTCOME_LABELS.get(str(item.get('pronostico')), '—'))}</b></span>
        <span class="lali-chip">Confianza <b>{best * 100:.0f}%</b></span>
        <span class="lali-chip">Elo <b>{num(item.get('elo_local'), 0)} · {num(item.get('elo_visitante'), 0)}</b></span>
      </div>
    </div>
    """
)

claves = claves_partido(item, local_profile, visitante_profile)
if claves:
    pregunta = quote(
        f"¿Cómo llega el {team(local)} frente al {team(visitante)} del {short_date(fecha)}?"
    )
    st.html(
        f'<div class="lali-claves {ANIM}">'
        + "".join(f'<span class="lali-clave">{html.escape(clave)}</span>' for clave in claves)
        + f'<a class="lali-clave lali-clave-link" href="/chat?pregunta={pregunta}">'
        "Preguntar sobre este partido →</a></div>"
    )

st.write("")

# ---------------------------------------------------------------------------
# Cara a cara
# ---------------------------------------------------------------------------

section("Cara a cara", "Radar comparativo y números de cada equipo")
left, right = st.columns([1.25, 1], gap="large")
with left:
    if (
        local_profile
        and visitante_profile
        and local_profile.get("radar")
        and visitante_profile.get("radar")
    ):
        radar = local_profile["radar"]
        chart_radar(
            radar["etiquetas"],
            {
                team(local): local_profile["radar"]["equipo"],
                team(visitante): visitante_profile["radar"]["equipo"],
            },
            colors=(PRIMARY, "#C9D4CC"),
            height=400,
            alt=f"Radar comparativo de {team(local)} y {team(visitante)}",
        )
    else:
        st.caption("No se pudieron cargar los perfiles de ambos equipos.")
with right:
    def comp_kv(profile, elo, racha, xg):
        return kv_list(
            [
                ("Posición", f"#{profile['resumen']['posicion']}" if profile else "—"),
                ("Puntos", profile["resumen"]["puntos"] if profile else "—"),
                ("Pts/partido", num(profile["resumen"]["puntos_por_partido"]) if profile else "—"),
                ("Elo", num(elo, 0)),
                ("xG (5)", num(xg)),
                ("Racha", racha or "—"),
            ]
        )

    c1, c2 = st.columns(2)
    with c1:
        st.html(
            f'<div class="lali-match"><div style="display:flex;align-items:center;gap:.5rem;'
            f'margin-bottom:.4rem;">{crest(local, 32)}<span class="lali-strong">'
            f"{team(local)}</span></div>{comp_kv(local_profile, item.get('elo_local'), item.get('racha_local'), item.get('xg_local'))}"
            + (
                f'<div style="margin-top:.55rem;">{form_pills(local_profile["forma"])}</div>'
                f'<div style="margin-top:.4rem;">{results_ribbon(local_profile["historial"])}</div>'
                if local_profile
                else ""
            )
            + "</div>"
        )
    with c2:
        st.html(
            f'<div class="lali-match"><div style="display:flex;align-items:center;gap:.5rem;'
            f'margin-bottom:.4rem;">{crest(visitante, 32)}<span class="lali-strong">'
            f"{team(visitante)}</span></div>{comp_kv(visitante_profile, item.get('elo_visitante'), item.get('racha_visitante'), item.get('xg_visitante'))}"
            + (
                f'<div style="margin-top:.55rem;">{form_pills(visitante_profile["forma"])}</div>'
                f'<div style="margin-top:.4rem;">{results_ribbon(visitante_profile["historial"])}</div>'
                if visitante_profile
                else ""
            )
            + "</div>"
        )

st.write("")

# ---------------------------------------------------------------------------
# Marcadores probables (del modelo de goles, si está disponible)
# ---------------------------------------------------------------------------

goles, _ = load_goles()
marcadores = {}
if isinstance(goles, list):
    for g in goles:
        if g["local"] == local and g["visitante"] == visitante:
            marcadores = g.get("marcadores_probables") or {}
            break
if marcadores:
    section("Marcadores más probables", "Según el modelo de goles")
    chips = "".join(
        f'<div class="lali-match" style="padding:.8rem 1rem;text-align:center;'
        f'{"border-color:var(--border-accent);" if i == 0 else ""}">'
        f'<div class="lali-num" style="font-family:var(--font-display);font-size:1.8rem;font-weight:700;'
        f'color:var(--text-1);">{html.escape(m)}</div>'
        f'<div class="lali-muted" style="font-size:.74rem;">{pct(p * 100, 1)}</div></div>'
        for i, (m, p) in enumerate(marcadores.items())
    )
    st.html(
        '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:.6rem;">'
        + chips
        + "</div>"
    )
    st.write("")

# ---------------------------------------------------------------------------
# Historial directo
# ---------------------------------------------------------------------------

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
            center_label=str(h2h["partidos"]),
            height=300,
            alt="Reparto de victorias y empates en el historial directo",
        )
        st.caption(
            f"{h2h['partidos']} partidos · {h2h['media_goles']} goles por partido · "
            f"ambos marcan {pct(h2h['ambos_marcan'], 0)}"
        )
        # Datos extra calculados de los últimos cruces: racha y mayor goleada.
        cruces = sorted(h2h.get("ultimos") or [], key=lambda c: str(c.get("fecha")))
        notas = []
        if cruces:
            imbatido = 0
            for cruce in reversed(cruces):
                ganador = cruce.get("ganador")
                if ganador == "Empate" or (ganador == "Local") == (cruce.get("local") == local):
                    imbatido += 1
                else:
                    break
            if imbatido >= 2:
                notas.append(f"{team(local)} no pierde este cruce desde hace {imbatido} partidos")
            goleada = max(
                cruces,
                key=lambda c: abs((c.get("goles_local") or 0) - (c.get("goles_visitante") or 0)),
            )
            dif_gol = abs((goleada.get("goles_local") or 0) - (goleada.get("goles_visitante") or 0))
            if dif_gol >= 3:
                notas.append(
                    f"Mayor goleada reciente: {team(goleada['local'])} {goleada['goles_local']}-"
                    f"{goleada['goles_visitante']} {team(goleada['visitante'])} "
                    f"({short_date(goleada.get('fecha'))})"
                )
        if notas:
            st.html(
                '<div class="lali-claves" style="margin-top:.5rem;">'
                + "".join(f'<span class="lali-clave">{html.escape(nota)}</span>' for nota in notas)
                + "</div>"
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

section("Forma", "Trayectoria Elo reciente de cada equipo")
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

# ---------------------------------------------------------------------------
# Analista IA
# ---------------------------------------------------------------------------

section("Lectura del analista", "Informe táctico y estrategia de mercados")


@st.dialog("Análisis táctico", icon=":material/insights:")
def analysis_dialog() -> None:
    fresh = key not in st.session_state.analysis
    if fresh:
        with st.spinner("El analista está preparando el informe…"):
            result, failure = analyze_match(local, visitante, fecha)
        if result:
            st.session_state.analysis[key] = result.get("analisis", "")
        else:
            st.error(f"No se pudo generar el análisis: {failure}")
            return
    st.html(
        '<div class="ai-head">'
        + crest(local, 30)
        + f"<span>{team(local)} vs {team(visitante)}</span>"
        + crest(visitante, 30)
        + "</div>"
    )
    if fresh:
        stream_out(st.session_state.analysis[key])
        st.toast("Análisis listo", icon=":material/check_circle:")
    else:
        st.markdown(st.session_state.analysis[key])


@st.dialog("Estrategia de apuestas", icon=":material/attach_money:")
def bets_dialog() -> None:
    fresh = key not in st.session_state.bets
    if fresh:
        with st.spinner("Evaluando mercados…"):
            result, failure = bets_match(local, visitante, fecha)
        if result:
            st.session_state.bets[key] = result.get("analisis", "")
        else:
            st.error(f"No se pudo generar la estrategia: {failure}")
            return
    st.html(
        '<div class="ai-head">'
        + crest(local, 30)
        + f"<span>{team(local)} vs {team(visitante)}</span>"
        + crest(visitante, 30)
        + "</div>"
    )
    if fresh:
        stream_out(st.session_state.bets[key])
        st.toast("Estrategia lista", icon=":material/check_circle:")
    else:
        st.markdown(st.session_state.bets[key])


b1, b2 = st.columns(2)
with b1:
    if st.button(
        "Generar análisis táctico",
        key=f"center_an_{key}",
        type="primary",
        width="stretch",
        icon=":material/insights:",
    ):
        analysis_dialog()
with b2:
    if st.button(
        "Generar estrategia de apuestas",
        key=f"center_be_{key}",
        width="stretch",
        icon=":material/attach_money:",
    ):
        bets_dialog()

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
