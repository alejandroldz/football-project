"""Panel general de la liga: bento con próximos partidos, líder, KPIs y gráficos."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from common import (
    footer,
    PRIMARY,
    anim_cls,
    chart_donut,
    chart_evolution,
    chart_leader_bands,
    chart_ranking,
    chart_scatter,
    chart_season_goals,
    chart_stacked_bars,
    crest,
    crest_bg,
    error_banner,
    form_pills,
    kpi_row,
    load_evolution,
    load_jornada,
    load_overview,
    load_standings,
    mark_seen,
    mobile_nav,
    page_header,
    page_skeleton,
    pct,
    section,
    season_rates,
    short_date,
    team,
    topbar,
    tri_bar,
    thousands,
    weekday,
)

PAGE = "liga"
ANIM = anim_cls(PAGE)

topbar()
mobile_nav(PAGE)

_skel = page_skeleton()
overview, error = load_overview()
_skel.empty()
if not overview:
    error_banner(error)
    mark_seen(PAGE)
    st.stop()

kpis = overview["kpis"]
seasons = pd.DataFrame(overview["por_temporada"])
if not seasons.empty:
    seasons["temporada"] = seasons["temporada"].astype(str)

span = ""
if kpis.get("fecha_inicio") and kpis.get("fecha_fin"):
    span = f"{kpis['fecha_inicio'][:4]} – {kpis['fecha_fin'][:4]}"

page_header(
    "Panel de liga",
    "LaLiga, en",
    "datos",
    "Goles, resultados, fuerza Elo y la evolución temporada a temporada, "
    "calculado en directo a partir del histórico completo de partidos.",
    anim=ANIM,
)

# ---------------------------------------------------------------------------
# Bento: próximos partidos (2/3) + líder (1/3)
# ---------------------------------------------------------------------------

jornada, _ = load_jornada()
standings, _ = load_standings()

left, right = st.columns([1.9, 1], gap="medium")

with left:
    partidos = (jornada or {}).get("partidos", [])
    if partidos:
        # Partido destacado: el de mayor Elo combinado; la cuenta atrás
        # mira al primer partido por fecha.
        destacado = max(
            partidos,
            key=lambda p: (p.get("elo_local") or 0) + (p.get("elo_visitante") or 0),
        )
        otros = [p for p in partidos if p is not destacado][:3]
        primero = min(partidos, key=lambda p: str(p.get("fecha") or "9999"))
        hora_primero = str(primero.get("hora") or "21:00")
        components.html(
            f"""
            <div id="cd" style="font:600 .8rem Inter,sans-serif;color:#A7B8AC;
                 letter-spacing:.06em;padding:.1rem 0 .45rem;">
              El próximo partido empieza en…</div>
            <script>
              const objetivo = new Date("{primero['fecha']}T{hora_primero}:00");
              const el = document.getElementById("cd");
              function tick() {{
                let s = Math.floor((objetivo - new Date()) / 1000);
                if (s <= 0) {{ el.textContent = "El próximo partido ya está en marcha"; return; }}
                const d = Math.floor(s / 86400); s -= d * 86400;
                const h = Math.floor(s / 3600); s -= h * 3600;
                const m = Math.floor(s / 60); s -= m * 60;
                el.textContent = "El próximo partido empieza en " +
                  (d ? d + "d " : "") + h + "h " + m + "m " + s + "s";
              }}
              tick(); setInterval(tick, 1000);
            </script>
            """,
            height=30,
        )
        otros_html = "".join(
            f'<div style="display:flex;justify-content:space-between;gap:.6rem;font-size:.8rem;'
            f'padding:.3rem 0;border-top:1px dashed rgba(163,230,53,.10);">'
            f'<span class="lali-strong" style="font-weight:700;">{html.escape(team(p["local"]))} – {html.escape(team(p["visitante"]))}</span>'
            f'<span class="lali-muted">{html.escape(short_date(p["fecha"]))}</span></div>'
            for p in otros
        )
        st.html(
            f"""
            <div class="lali-match {ANIM}" style="--i:1;padding:1.2rem 1.3rem;height:100%;">
              <div class="lali-micro">Partido destacado</div>
              <div class="lali-feat-row" style="display:flex;align-items:center;justify-content:space-between;gap:.8rem;margin:.7rem 0 .2rem;">
                <div class="lali-feat-team" style="display:flex;align-items:center;gap:.55rem;min-width:0;">
                  {crest(destacado['local'], 40)}
                  <span class="lali-strong" style="font-size:1.02rem;">{html.escape(team(destacado['local']))}</span>
                </div>
                <div class="lali-feat-date" style="text-align:center;color:var(--text-2);font-size:.74rem;flex:0 0 auto;">
                  {html.escape(weekday(destacado['fecha']))}<br>
                  <b class="lali-strong">{html.escape(short_date(destacado['fecha']))}</b>
                </div>
                <div class="lali-feat-team lali-feat-away" style="display:flex;align-items:center;gap:.55rem;flex-direction:row-reverse;min-width:0;">
                  {crest(destacado['visitante'], 40)}
                  <span class="lali-strong" style="font-size:1.02rem;">{html.escape(team(destacado['visitante']))}</span>
                </div>
              </div>
              {tri_bar(destacado.get('prob_local'), destacado.get('prob_empate'), destacado.get('prob_visitante'))}
              <div style="margin-top:.8rem;">{otros_html}</div>
            </div>
            """
        )
        if st.button(
            "Ver todos los partidos",
            icon=":material/calendar_month:",
            key="panel_go_jornada",
        ):
            st.switch_page("app_pages/jornada.py")
    else:
        st.html(
            f'<div class="lali-match {ANIM}" style="--i:1;padding:1.2rem;">'
            '<div class="lali-micro">Próximos partidos</div>'
            '<p class="lali-muted" style="margin-top:.6rem;">No hay próximos partidos disponibles ahora mismo.</p></div>'
        )

with right:
    tabla = pd.DataFrame((standings or {}).get("tabla", []))
    if not tabla.empty:
        leader = tabla.iloc[0]
        st.html(
            f"""
            <div class="lali-match {ANIM}" style="--i:2;padding:1.2rem;text-align:center;height:100%;">
              {crest_bg(leader['equipo'], 300)}
              <div class="lali-micro">Líder</div>
              <div style="display:flex;justify-content:center;margin:.8rem 0 .5rem;">{crest(leader['equipo'], 60)}</div>
              <div class="lali-strong" style="font-size:1.05rem;">{html.escape(team(leader['equipo']))}</div>
              <div class="lali-num" style="font-family:var(--font-display);font-size:2.2rem;font-weight:700;
                   color:var(--accent);line-height:1.1;">{int(leader['puntos'])}</div>
              <div class="lali-muted" style="font-size:.72rem;margin-bottom:.55rem;">puntos</div>
              {form_pills(leader['forma'])}
            </div>
            """
        )
    else:
        st.html(
            f'<div class="lali-match {ANIM}" style="--i:2;padding:1.2rem;">'
            '<div class="lali-micro">Líder</div>'
            '<p class="lali-muted" style="margin-top:.6rem;">Clasificación no disponible.</p></div>'
        )

st.write("")

# ---------------------------------------------------------------------------
# KPIs
# ---------------------------------------------------------------------------

st.html(
    f'<div class="{ANIM}" style="--i:3;">'
    + kpi_row(
        [
            ("Partidos", kpis["partidos"], f"{kpis['temporadas']} temporadas"),
            ("Goles", kpis["goles"], f"{kpis['media_goles']:.2f} por partido" if kpis.get("media_goles") else ""),
            ("Victoria local", f"{kpis['pct_local']:.1f}%", f"empate {pct(kpis['pct_empate'], 1)}"),
            ("Victoria visitante", f"{kpis['pct_visitante']:.1f}%", span),
            ("xG total", thousands(kpis["xg_total"]) if kpis.get("xg_total") else "—", "goles esperados"),
        ]
    )
    + "</div>"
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
        center_label=(
            f"{kpis['media_goles']:.2f}" if kpis.get("media_goles") else "—"
        ),
        height=300,
        alt="Reparto porcentual de resultados y media de goles",
    )
    st.caption("Media de goles por partido en el centro · reparto 1X2 en el anillo.")

st.write("")

section("Goles frente a goles esperados", "Por partido y temporada")
if not seasons.empty:
    scatter = season_rates(seasons)
    if not scatter.empty:
        chart_scatter(
            scatter,
            "xG por partido",
            "Goles por partido",
            "temporada",
            color=PRIMARY,
            height=340,
            x_name="xG por partido",
            y_name="Goles/partido",
            scale=True,
            alt="Goles por partido frente a xG por partido, por temporada",
        )
    else:
        st.caption("No hay datos de xG para comparar.")
    st.caption(
        "Cada punto es una temporada. Goles y xG se dividen por sus partidos "
        "jugados; la temporada en curso también se compara por partido."
    )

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

with st.expander("Evolución de la clasificación", icon=":material/trending_up:"):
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
        chart_evolution(series, evolution["jornadas"], height=360, equipos_total=len(evolution["series"]))
        st.write("")
        chart_leader_bands(evolution["series"], height=340)
    else:
        st.caption("No se pudo cargar la evolución de la clasificación.")

footer()

mark_seen(PAGE)
