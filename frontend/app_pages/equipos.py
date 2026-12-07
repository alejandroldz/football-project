"""Explorador de equipos: ficha, comparador radar, splits y evolución."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from common import (
    footer,
    GRAY,
    PRIMARY,
    RED,
    anim_cls,
    chart_grouped_bars,
    chart_elo_history,
    chart_line,
    chart_radar,
    crest,
    crest_bg,
    error_banner,
    form_pills,
    kpi_row,
    load_elo_history,
    load_team,
    load_teams,
    mark_seen,
    mobile_nav,
    results_ribbon,
    num,
    page_header,
    page_skeleton,
    section,
    short_date,
    team,
    team_extras,
    thousands,
    topbar,
)

PAGE = "equipos"
ANIM = anim_cls(PAGE)

topbar()
mobile_nav(PAGE)
st.page_link(
    "app_pages/jornada.py", label="Volver a Partidos", icon=":material/arrow_back:"
)

_skel = page_skeleton()
catalog, error = load_teams()
_skel.empty()
if not catalog:
    error_banner(error)
    mark_seen(PAGE)
    st.stop()

equipos = sorted(catalog["equipos"], key=lambda item: item["equipo"])
if not equipos:
    st.warning("No hay equipos disponibles.")
    mark_seen(PAGE)
    st.stop()

page_header(
    "Equipos",
    "Ficha de",
    "equipo",
    "Perfil de la temporada, comparativa frente a otro equipo y desglose "
    "local / visitante.",
    anim=ANIM,
)

preseleccion = st.session_state.pop("equipos_preselect", None)
nombres = [item["equipo"] for item in equipos]
if preseleccion in nombres:
    st.session_state["team_selector"] = preseleccion
elif "team_selector" not in st.session_state:
    qp = st.query_params.get("equipo")
    if qp in nombres:
        st.session_state["team_selector"] = qp
    elif "barcelona" in nombres:
        st.session_state["team_selector"] = "barcelona"

@st.fragment
def ficha(equipos: list, nombres: list) -> None:
    left, mid, right = st.columns([2, 1.4, 1], vertical_alignment="bottom")
    with left:
        selected = st.selectbox(
            "Equipo",
            nombres,
            format_func=team,
            key="team_selector",
        )
    entry = next(item for item in equipos if item["equipo"] == selected)
    if st.query_params.get("equipo") != selected:
        st.query_params["equipo"] = selected
    with mid:
        rivales = ["Media de la liga"] + [n for n in nombres if n != selected]
        rival = st.selectbox(
            "Comparar con",
            rivales,
            format_func=lambda n: team(n) if n != "Media de la liga" else n,
            key="team_compare",
        )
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
        return

    resumen = profile["resumen"]
    radar = profile["radar"]
    splits = profile["local_visitante"]

    # ---------------------------------------------------------------------------
    # Ficha de cabecera
    # ---------------------------------------------------------------------------

    st.html(
        f"""
        <div class="lali-match {ANIM}" style="--i:1;padding:1.2rem 1.3rem;">
          {crest_bg(profile['equipo'], 300)}
          <div style="display:flex;align-items:center;gap:1rem;flex-wrap:wrap;">
            {crest(profile['equipo'], 64)}
            <div style="min-width:0;flex:1;">
              <div class="lali-micro">Perfil de equipo · {html.escape(str(profile['temporada']))}</div>
              <div style="font-family:var(--font-display);font-size:clamp(1.6rem,3.5vw,2.2rem);font-weight:700;
                   text-transform:uppercase;color:var(--text-1);line-height:1.05;">
                {html.escape(team(profile['equipo']))}
              </div>
              <div class="lali-muted" style="font-size:.82rem;margin:.2rem 0 .5rem;">
                #{resumen['posicion']} en la tabla · racha {html.escape(str(resumen['racha'] or '—'))}
              </div>
              {form_pills(resumen['forma'])}
          <div class="lali-muted" style="font-size:0.8rem;margin-top:.6rem;">Temporada partido a partido</div>
          {results_ribbon(profile.get('historial'))}
            </div>
          </div>
        </div>
        """
    )

    st.write("")

    st.html(
        f'<div class="{ANIM}" style="--i:2;">'
        + kpi_row(
            [
                ("Posición", f"#{resumen['posicion']}", f"{thousands(resumen['partidos'])} partidos"),
                ("Puntos", resumen["puntos"], f"{num(resumen['puntos_por_partido'])} por partido"),
                ("Balance", f"{resumen['ganados']}-{resumen['empatados']}-{resumen['perdidos']}", "V-E-D"),
                ("Goles", f"{resumen['goles_favor']}:{resumen['goles_contra']}", f"{resumen['diferencia']:+d} diferencia"),
                ("Elo", round(float(resumen["elo"] or 0)), "fuerza actual",
                 "Sistema Elo: mide la fuerza del equipo por resultados y nivel de los rivales"),
                ("xG", num(resumen.get("xg_favor")), "goles esperados",
                 "Goles esperados por partido: calidad media de las ocasiones creadas"),
            ]
        )
        + "</div>"
    )

    extras = team_extras(profile.get("historial"))
    historial = profile.get("historial") or []
    records = []
    if historial:
        mejor = max(historial, key=lambda p: (p.get("goles_favor") or 0) - (p.get("goles_contra") or 0))
        peor = min(historial, key=lambda p: (p.get("goles_favor") or 0) - (p.get("goles_contra") or 0))
        locura = max(historial, key=lambda p: (p.get("goles_favor") or 0) + (p.get("goles_contra") or 0))
        mejor_xg = max(historial, key=lambda p: p.get("xg_favor") or 0)
        records = [
            ("Mayor victoria", f"{mejor.get('goles_favor')}-{mejor.get('goles_contra')}",
             f"vs {team(mejor.get('rival'))} · {short_date(mejor.get('fecha'))}"),
            ("Mayor derrota", f"{peor.get('goles_favor')}-{peor.get('goles_contra')}",
             f"vs {team(peor.get('rival'))} · {short_date(peor.get('fecha'))}"),
            ("Partido con más goles", f"{locura.get('goles_favor')}-{locura.get('goles_contra')}",
             f"vs {team(locura.get('rival'))} · {short_date(locura.get('fecha'))}"),
            ("Mejor xG", num(mejor_xg.get("xg_favor")),
             f"vs {team(mejor_xg.get('rival'))} · {short_date(mejor_xg.get('fecha'))}"),
        ]
    st.html(
        kpi_row(
            [
                ("Porterías a cero", extras["porterias_cero"], f"de {extras['partidos']} partidos",
                 "Partidos de la temporada sin encajar gol"),
                ("xG en casa", num(extras["xg_casa"]), "goles esperados por partido",
                 "Goles esperados por partido como local"),
                ("xG fuera", num(extras["xg_fuera"]), "goles esperados por partido",
                 "Goles esperados por partido como visitante"),
                ("Mejor racha", f"{extras['mejor_racha_victorias']}V", "victorias seguidas en la temporada"),
                ("Sin perder", extras["sin_perder"], "partidos consecutivos actuales"),
            ]
        )
    )

    if records:
        section("Récords de la temporada", "Los extremos del año, calculados partido a partido")
        st.html(kpi_row(records))

    st.write("")

    # ---------------------------------------------------------------------------
    # Radar comparador + splits
    # ---------------------------------------------------------------------------

    section("Comparativa", "Radar normalizado (0-100) frente al rival elegido")
    left, right = st.columns(2, gap="large")
    with left:
        series_radar: dict[str, list] = {team(profile["equipo"]): radar["equipo"]}
        colors = [PRIMARY, GRAY]
        if rival == "Media de la liga":
            series_radar["Media de la liga"] = radar["liga"]
        else:
            rival_profile, rival_error = load_team(rival, None, 12)
            if rival_profile and rival_profile.get("radar"):
                series_radar[team(rival)] = rival_profile["radar"]["equipo"]
            else:
                series_radar["Media de la liga"] = radar["liga"]
                st.caption("No se pudo cargar el rival; se compara con la media de la liga.")
        chart_radar(
            radar["etiquetas"],
            series_radar,
            colors=colors,
            height=360,
            alt=f"Radar comparativo de {team(profile['equipo'])}",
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

    st.write("")

    section("Partido a partido", "Goles de la temporada y Elo histórico del equipo")
    left, right = st.columns([1.5, 1], gap="large")
    with left:
        history = pd.DataFrame(profile["historial"])
        if not history.empty:
            history["fecha_corta"] = history["fecha"].apply(short_date)
            history["Goles a favor"] = history["goles_favor"]
            history["Goles contra"] = history["goles_contra"]
            chart_grouped_bars(
                history,
                "fecha_corta",
                ["Goles a favor", "Goles contra"],
                colors=(PRIMARY, RED),
                height=340,
                labels=False,
                alt="Goles a favor y en contra en cada partido de la temporada",
            )
        else:
            st.caption("Sin partidos para esta temporada.")
    with right:
        elo = load_elo_history(selected)
        actual = resumen.get("elo")
        if not elo.empty:
            if actual:
                elo = pd.concat(
                    [elo, pd.DataFrame([{"fecha": "ahora", "elo": float(actual)}])],
                    ignore_index=True,
                )
            chart_elo_history(
                elo,
                height=340,
                alt=f"Elo histórico de {team(selected)} en todas las temporadas",
            )
        else:
            st.caption("Sin serie Elo disponible.")

    st.write("")

    section("Últimos partidos", "Los encuentros más recientes")
    recent = pd.DataFrame(profile["partidos"])
    if not recent.empty:
        tarjetas = []
        for _, row in recent.iterrows():
            resultado = row["resultado"]
            tinte = {"V": "var(--v)", "E": "var(--e)", "D": "var(--d)"}.get(resultado, "var(--e)")
            tarjetas.append(
                f'<div class="lali-match" style="padding:.7rem .9rem;border-left:3px solid {tinte};">'
                f'<div style="display:flex;justify-content:space-between;gap:.5rem;font-size:.8rem;">'
                f'<span class="lali-strong">{html.escape(team(row["rival"]))}</span>'
                f'<b class="lali-num">{int(row["goles_favor"])}-{int(row["goles_contra"])}</b></div>'
                f'<div class="lali-muted" style="font-size:0.8rem;margin-top:.15rem;">'
                f'{html.escape(short_date(row["fecha"]))} · {html.escape(str(row["condicion"]))}'
                + (
                    f' · xG {num(row["xg_favor"])}:{num(row["xg_contra"])}'
                    if pd.notna(row.get("xg_favor")) and pd.notna(row.get("xg_contra"))
                    else ""
                )
                + "</div></div>"
            )
        st.html(
            '<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:.6rem;">'
            + "".join(tarjetas)
            + "</div>"
        )
    else:
        st.caption("No hay partidos recientes para este equipo.")


ficha(equipos, nombres)

footer()

mark_seen(PAGE)
