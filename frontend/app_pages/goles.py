"""Goles: marcadores probables y más/menos goles."""

from __future__ import annotations

import html

import streamlit as st

from common import (
    footer,
    ACCENT,
    BLUE,
    MUTED,
    TEXT,
    _axis,
    _base,
    _render_chart,
    anim_cls,
    chart_score_heatmap,
    crest,
    load_goles,
    load_jornada,
    mark_seen,
    match_key_of,
    match_pill,
    mobile_nav,
    page_header,
    page_skeleton,
    pct,
    section,
    short_date,
    team,
    topbar,
    weekday,
)

PAGE = "goles"
ANIM = anim_cls(PAGE)

CSS = """
<style>
.gc-head { display:grid; grid-template-columns: 1fr auto 1fr; align-items:center; gap:1rem;
  padding:1.6rem 1.4rem; border-radius:22px; border:1px solid var(--border-accent);
  background: radial-gradient(120% 140% at 0% 0%, rgba(163,230,53,0.14), rgba(163,230,53,0) 55%),
              linear-gradient(135deg,#0a1410,#0d1b13 55%,#081009); }
.gc-team { display:flex; align-items:center; gap:.9rem; min-width:0; }
.gc-team.right { flex-direction:row-reverse; text-align:right; }
.gc-name { font-family:var(--font-display); font-weight:700; text-transform:uppercase;
  font-size:clamp(1.2rem,3vw,1.7rem); color:var(--text-1); overflow-wrap:anywhere; line-height:1.05; }
.gc-role { font-size:.75rem; color:var(--text-2); }
.gc-mid { text-align:center; }
.gc-date { font-size:1rem; font-weight:600; color:var(--text-2); }
.gc-card { border:1px solid var(--border-1); border-radius:18px; padding:1rem 1.1rem;
  background: linear-gradient(160deg, rgba(18,28,21,.62), rgba(9,14,10,.68));
  backdrop-filter: blur(14px) saturate(1.25); height:100%; }
.gc-card h4 { margin:0 0 .7rem; font-size:.95rem; color:var(--text-1); font-family:var(--font-display);
  text-transform:uppercase; letter-spacing:.03em; }
.gc-split { margin-bottom:.7rem; }
.gc-split-top { display:flex; justify-content:space-between; font-size:.78rem; color:var(--text-2); margin-bottom:.25rem; }
.gc-split-top b { color:var(--text-1); }
.gc-bar { display:flex; height:9px; border-radius:999px; overflow:hidden; background:rgba(255,255,255,.06); }
.gc-bar i { display:block; height:100%; }
.gc-1x2 { display:grid; grid-template-columns: repeat(3,1fr); gap:.6rem; margin-top:.8rem; }
.gc-1x2 div { text-align:center; border-radius:14px; padding:.6rem; background:rgba(255,255,255,.04); }
.gc-1x2 b { display:block; font-family:var(--font-display); font-weight:700; font-size:1.4rem; color:var(--text-1); }
.gc-1x2 span { font-size:.72rem; color:var(--text-2); }
.gc-chips { display:flex; flex-wrap:wrap; gap:.6rem; }
.gc-score { border-radius:16px; padding:.7rem 1.1rem; text-align:center; background:rgba(255,255,255,.05);
  border:1px solid var(--border-1); }
.gc-score.top { background:var(--accent-soft); border-color:var(--border-accent); }
.gc-score b { display:block; font-family:var(--font-display); font-weight:700; font-size:1.6rem; color:var(--text-1); }
.gc-score span { font-size:.75rem; color:var(--text-2); }
@media (max-width: 760px) {
  .gc-head { grid-template-columns: 1fr; }
  .gc-team.right { flex-direction:row; text-align:left; }
}
</style>
"""


def split(label: str, mas: float) -> str:
    """Barra enfrentada: menos de (izquierda) frente a más de (derecha)."""
    mas = max(0.0, min(1.0, float(mas)))
    return (
        f'<div class="gc-split"><div class="gc-split-top"><span>Menos <b>{pct((1 - mas) * 100)}</b></span>'
        f"<span>{html.escape(label)}</span><span>Más <b>{pct(mas * 100)}</b></span></div>"
        f'<div class="gc-bar"><i style="width:{(1 - mas) * 100:.1f}%;background:{BLUE}"></i>'
        f'<i style="width:{mas * 100:.1f}%;background:{ACCENT}"></i></div></div>'
    )


def card(title: str, body: str) -> str:
    return f'<div class="gc-card"><h4>{html.escape(title)}</h4>{body}</div>'


def lineas(datos: dict | None, prefijo: str) -> str:
    return "".join(split(f"{prefijo} {linea}", p) for linea, p in (datos or {}).items())


def chart_over_under(datos: dict | None, titulo: str) -> None:
    """Barras horizontales de probabilidad de 'más de' con marca en el 50%."""
    filas = [(f"Más de {linea}", round(float(p) * 100, 1)) for linea, p in (datos or {}).items()]
    if not filas:
        st.caption("Sin líneas disponibles.")
        return
    option = _base(legend=False, tooltip="item")
    option["grid"] = {"left": 8, "right": 40, "top": 12, "bottom": 8, "containLabel": True}
    option["xAxis"] = {
        "type": "value",
        "max": 100,
        "axisLabel": {"color": MUTED, "fontSize": 11, "formatter": "{value}%"},
        **_axis(),
    }
    option["yAxis"] = {
        "type": "category",
        "inverse": True,
        "data": [nombre for nombre, _ in filas],
        **_axis(TEXT),
        "splitLine": {"show": False},
    }
    option["series"] = [
        {
            "type": "bar",
            "data": [valor for _, valor in filas],
            "barWidth": "58%",
            "itemStyle": {
                "color": {
                    "type": "linear", "x": 0, "y": 0, "x2": 1, "y2": 0,
                    "colorStops": [
                        {"offset": 0, "color": f"{ACCENT}55"},
                        {"offset": 1, "color": ACCENT},
                    ],
                },
                "borderRadius": [0, 8, 8, 0],
            },
            "label": {"show": True, "position": "right", "color": MUTED, "fontSize": 10, "formatter": "{c}%"},
            "markLine": {
                "silent": True,
                "symbol": "none",
                "lineStyle": {"color": "rgba(255,255,255,0.45)", "type": "dashed"},
                "label": {"show": True, "formatter": "50%", "color": MUTED, "fontSize": 10},
                "data": [{"xAxis": 50}],
            },
        }
    ]
    _render_chart(option, height=60 + 44 * len(filas), alt=f"Probabilidad de superar cada línea de goles: {titulo}")


topbar()
mobile_nav(PAGE)
st.page_link(
    "app_pages/jornada.py", label="Volver a Jornada", icon=":material/arrow_back:"
)

_skel = page_skeleton()
partidos, error = load_goles()
_skel.empty()
if error:
    st.warning("El modelo de goles aún no está disponible. Se activa tras el próximo entrenamiento diario.", icon=":material/hourglass_top:")
    mark_seen(PAGE)
    st.stop()
if not partidos:
    st.info("No hay próximos partidos para predecir.", icon=":material/event_busy:")
    mark_seen(PAGE)
    st.stop()

st.html(CSS)
page_header(
    "Goles",
    "Marcadores y",
    "líneas de gol",
    "Los marcadores más probables y la probabilidad de más o menos goles en "
    "cada partido de la jornada.",
    anim=ANIM,
)

# Probabilidades 1X2 del mismo partido (opcionales: si no llegan, se omiten).
jornada, _ = load_jornada()
x12 = {
    (p["local"], p["visitante"], str(p["fecha"])[:10]): p
    for p in (jornada.get("partidos", []) if isinstance(jornada, dict) else [])
}

etiquetas = [match_pill(p) for p in partidos]
by_key = {match_key_of(p): etiquetas[i] for i, p in enumerate(partidos)}
preseleccion = st.session_state.pop("goles_preselect", None)
if preseleccion in by_key:
    st.session_state["goles_pills"] = by_key[preseleccion]
elif "goles_pills" not in st.session_state:
    qp = st.query_params.get("partido")
    if qp in by_key:
        st.session_state["goles_pills"] = by_key[qp]
with st.container(key="lali-pills"):
    elegida = st.pills("Partido", etiquetas, key="goles_pills", label_visibility="collapsed")
if not elegida:
    elegida = etiquetas[0]
indice = etiquetas.index(elegida)

elegido = partidos[indice]
if st.query_params.get("partido") != match_key_of(elegido):
    st.query_params["partido"] = match_key_of(elegido)
local, visitante, fecha = elegido["local"], elegido["visitante"], str(elegido["fecha"])[:10]
extra = x12.get((local, visitante, fecha), {})
hora = f" · {html.escape(str(extra['hora']))}" if extra.get("hora") else ""

st.html(
    f"""
    <div class="gc-head {ANIM}" style="--i:1;">
      <div class="gc-team">{crest(local, 64)}<div><div class="gc-name">{html.escape(team(local))}</div><div class="gc-role">local</div></div></div>
      <div class="gc-mid">
        <div class="gc-date">{html.escape(weekday(fecha))} {html.escape(short_date(fecha))}{hora}</div>
      </div>
      <div class="gc-team right">{crest(visitante, 64)}<div><div class="gc-name">{html.escape(team(visitante))}</div><div class="gc-role">visitante</div></div></div>
    </div>
    """
)

if extra.get("prob_local") is not None:
    st.html(
        '<div class="gc-1x2">'
        + "".join(
            f"<div><b>{pct(float(extra[clave]) * 100)}</b><span>{html.escape(etiqueta)}</span></div>"
            for clave, etiqueta in (
                ("prob_local", f"Gana {team(local)}"),
                ("prob_empate", "Empate"),
                ("prob_visitante", f"Gana {team(visitante)}"),
            )
        )
        + "</div>"
    )

st.write("")
izquierda, derecha = st.columns([1.3, 1], gap="medium")
with izquierda:
    section("Más o menos goles", "Probabilidad de superar cada línea de total")
    chart_over_under(elegido.get("total_mas"), "total del partido")
with derecha:
    chips = "".join(
        f'<div class="gc-score{" top" if i == 0 else ""}"><b>{html.escape(m)}</b><span>{pct(p * 100, 1)}</span></div>'
        for i, (m, p) in enumerate((elegido.get("marcadores_probables") or {}).items())
    )
    st.html(card("Marcadores más probables", f'<div class="gc-chips">{chips}</div>'))

st.write("")
section("Mapa de marcadores", "Probabilidad (%) de cada resultado exacto")
chart_score_heatmap(
    local,
    visitante,
    float(elegido.get("goles_esperados_local") or 0),
    float(elegido.get("goles_esperados_visitante") or 0),
)

st.write("")
a, b = st.columns(2, gap="medium")
with a:
    st.html(card(f"Goles de {team(local)}", lineas(elegido.get("local_mas"), "Goles")))
with b:
    st.html(card(f"Goles de {team(visitante)}", lineas(elegido.get("visitante_mas"), "Goles")))

footer()

mark_seen(PAGE)
