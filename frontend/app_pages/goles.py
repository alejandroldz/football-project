"""Goles: centro de partido con goles esperados, marcadores probables y más/menos goles."""

from __future__ import annotations

import html

import streamlit as st

from common import BLUE, PRIMARY, crest, load_goles, load_jornada, pct, section, short_date, team, weekday

CSS = """
<style>
.gc-head { display:grid; grid-template-columns: 1fr auto 1fr; align-items:center; gap:1rem;
  padding:1.6rem 1.4rem; border-radius:22px; border:1px solid rgba(163,217,158,0.18);
  background: radial-gradient(120% 140% at 0% 0%, rgba(163,217,158,0.16), rgba(163,217,158,0) 55%),
              linear-gradient(135deg,#0a1410,#0d1b13 55%,#081009); }
.gc-team { display:flex; align-items:center; gap:.9rem; min-width:0; }
.gc-team.right { flex-direction:row-reverse; text-align:right; }
.gc-name { font-size:1.35rem; font-weight:800; color:#f3faf4; overflow-wrap:anywhere; }
.gc-role { font-size:.75rem; color:#94a89a; }
.gc-mid { text-align:center; }
.gc-date { font-size:.78rem; color:#94a89a; margin-bottom:.3rem; }
.gc-xg { font-size:2.4rem; font-weight:800; color:#f3faf4; letter-spacing:.02em; white-space:nowrap; }
.gc-xg i { color:#94a89a; font-style:normal; margin:0 .35rem; }
.gc-cap { font-size:.72rem; color:#94a89a; text-transform:uppercase; letter-spacing:.08em; }
.gc-card { border:1px solid rgba(163,217,158,0.14); border-radius:18px; padding:1rem 1.1rem;
  background: linear-gradient(160deg, rgba(18,35,26,0.85), rgba(8,16,11,0.92)); height:100%; }
.gc-card h4 { margin:0 0 .7rem; font-size:.95rem; color:#f3faf4; }
.gc-split { margin-bottom:.7rem; }
.gc-split-top { display:flex; justify-content:space-between; font-size:.78rem; color:#b9c9bd; margin-bottom:.25rem; }
.gc-split-top b { color:#f3faf4; }
.gc-bar { display:flex; height:9px; border-radius:999px; overflow:hidden; background:rgba(255,255,255,.06); }
.gc-bar i { display:block; height:100%; }
.gc-1x2 { display:grid; grid-template-columns: repeat(3,1fr); gap:.6rem; margin-top:.8rem; }
.gc-1x2 div { text-align:center; border-radius:14px; padding:.6rem; background:rgba(255,255,255,.04); }
.gc-1x2 b { display:block; font-size:1.25rem; color:#f3faf4; }
.gc-1x2 span { font-size:.72rem; color:#94a89a; }
.gc-chips { display:flex; flex-wrap:wrap; gap:.6rem; }
.gc-score { border-radius:16px; padding:.7rem 1.1rem; text-align:center; background:rgba(255,255,255,.05);
  border:1px solid rgba(163,217,158,0.16); }
.gc-score.top { background:rgba(163,217,158,0.16); border-color:rgba(163,217,158,0.5); }
.gc-score b { display:block; font-size:1.5rem; color:#f3faf4; }
.gc-score span { font-size:.75rem; color:#94a89a; }
.gc-list { display:grid; grid-template-columns: repeat(auto-fill,minmax(230px,1fr)); gap:.7rem; }
.gc-mini { border:1px solid rgba(163,217,158,0.12); border-radius:14px; padding:.7rem .9rem;
  background:rgba(13,22,17,.9); }
.gc-mini.sel { border-color:rgba(163,217,158,0.6); }
.gc-mini .t { color:#f3faf4; font-weight:700; font-size:.88rem; }
.gc-mini .m { color:#94a89a; font-size:.74rem; margin-top:.2rem; }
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
        f'<i style="width:{mas * 100:.1f}%;background:{PRIMARY}"></i></div></div>'
    )


def card(title: str, body: str) -> str:
    return f'<div class="gc-card"><h4>{html.escape(title)}</h4>{body}</div>'


def lineas(datos: dict | None, prefijo: str) -> str:
    return "".join(split(f"{prefijo} {linea}", p) for linea, p in (datos or {}).items())


def mas_probable(item: dict) -> str:
    return next(iter(item.get("marcadores_probables") or {}), "—")


partidos, error = load_goles()
if error:
    st.warning("El modelo de goles aún no está disponible. Se activa tras el próximo entrenamiento diario.", icon=":material/hourglass_top:")
    st.stop()
if not partidos:
    st.info("No hay próximos partidos para predecir.", icon=":material/event_busy:")
    st.stop()

# Probabilidades 1X2 del mismo partido (opcionales: si no llegan, se omiten).
jornada, _ = load_jornada()
x12 = {
    (p["local"], p["visitante"], str(p["fecha"])[:10]): p
    for p in (jornada.get("partidos", []) if isinstance(jornada, dict) else [])
}

st.html(CSS)
section("Centro de partido", "Goles esperados, marcadores y más/menos goles")

indice = st.selectbox(
    "Partido",
    range(len(partidos)),
    format_func=lambda i: f"{team(partidos[i]['local'])} - {team(partidos[i]['visitante'])} ({short_date(partidos[i]['fecha'])})",
    label_visibility="collapsed",
)
elegido = partidos[indice]
local, visitante, fecha = elegido["local"], elegido["visitante"], str(elegido["fecha"])[:10]
extra = x12.get((local, visitante, fecha), {})
hora = f" · {html.escape(str(extra['hora']))}" if extra.get("hora") else ""

st.html(
    f"""
    <div class="gc-head">
      <div class="gc-team">{crest(local, 64)}<div><div class="gc-name">{html.escape(team(local))}</div><div class="gc-role">local</div></div></div>
      <div class="gc-mid">
        <div class="gc-date">{html.escape(weekday(fecha))} {html.escape(short_date(fecha))}{hora}</div>
        <div class="gc-xg">{elegido['goles_esperados_local']:.2f}<i>-</i>{elegido['goles_esperados_visitante']:.2f}</div>
        <div class="gc-cap">Goles esperados</div>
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
    st.html(card("Más o menos goles", lineas(elegido.get("total_mas"), "Total")))
with derecha:
    chips = "".join(
        f'<div class="gc-score{" top" if i == 0 else ""}"><b>{html.escape(m)}</b><span>{pct(p * 100, 1)}</span></div>'
        for i, (m, p) in enumerate((elegido.get("marcadores_probables") or {}).items())
    )
    st.html(card("Marcadores más probables", f'<div class="gc-chips">{chips}</div>'))

st.write("")
a, b = st.columns(2, gap="medium")
with a:
    st.html(card(f"Goles de {team(local)}", lineas(elegido.get("local_mas"), "Goles")))
with b:
    st.html(card(f"Goles de {team(visitante)}", lineas(elegido.get("visitante_mas"), "Goles")))

st.write("")
section("Más partidos", "Goles esperados y marcador más probable")
st.html(
    '<div class="gc-list">'
    + "".join(
        f'<div class="gc-mini{" sel" if i == indice else ""}"><div class="t">{html.escape(team(p["local"]))} - {html.escape(team(p["visitante"]))}</div>'
        f'<div class="m">{html.escape(short_date(p["fecha"]))} · {p["goles_esperados_local"]:.2f}-{p["goles_esperados_visitante"]:.2f} · prob. {html.escape(mas_probable(p))}</div></div>'
        for i, p in enumerate(partidos)
    )
    + "</div>"
)
