"""Simulador de temporada: Montecarlo de lo que queda de liga."""

from __future__ import annotations

import html

import streamlit as st

from common import (
    footer,
    BLUE,
    MUTED,
    PRIMARY,
    RED,
    TEXT,
    YELLOW,
    _axis,
    _base,
    _render_chart,
    anim_cls,
    chart_sim_boxplot,
    crest,
    error_banner,
    load_simulacion,
    mark_seen,
    mobile_nav,
    page_header,
    pct,
    section,
    team,
    thousands,
    topbar,
)

PAGE = "simulador"
ANIM = anim_cls(PAGE)

topbar()
mobile_nav(PAGE)

NEUTRO = "rgba(255,255,255,0.14)"
ZONAS = [("Título", YELLOW), ("Champions", PRIMARY), ("Europa", BLUE), ("Zona media", NEUTRO), ("Descenso", RED)]

CSS = """
<style>
.sm-cards { display:grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap:.8rem; }
.sm-card { position:relative; overflow:hidden; border-radius:20px; padding:1.1rem 1.2rem;
  border:1px solid var(--border-accent);
  background: linear-gradient(160deg, rgba(18,28,21,0.9), rgba(9,14,10,0.95)); }
.sm-card::before { content:""; position:absolute; inset:0 0 auto 0; height:3px; background:var(--c); }
.sm-card .k { min-height:2.3em; font-size:0.8rem; letter-spacing:.14em; text-transform:uppercase; color:var(--text-2); font-weight:700; }
.sm-card .who { display:flex; align-items:center; gap:.7rem; margin:.7rem 0 .5rem; }
.sm-card .nm { font-weight:800; color:var(--text-1); font-size:1.02rem; line-height:1.15; overflow-wrap:anywhere; }
.sm-card .big { font-size:2.3rem; font-weight:800; line-height:1; color:var(--c); }
.sm-card .sub { font-size:0.8rem; color:var(--text-2); margin-top:.35rem; }
.sm-legend { display:flex; flex-wrap:wrap; gap:.9rem; margin:.2rem 0 .8rem; font-size:0.8rem; color:var(--text-2); }
.sm-legend i { display:inline-block; width:10px; height:10px; border-radius:3px; margin-right:.4rem; }
.sm-table { display:grid; gap:.35rem; }
.sm-row { display:grid; grid-template-columns: 1.6rem minmax(150px,1.3fr) 4.2rem minmax(200px,3fr) repeat(4, 3.7rem);
  align-items:center; gap:.7rem; padding:.5rem .8rem; border-radius:14px;
  border:1px solid var(--border-1); background:rgba(13,21,16,0.7); font-size:.82rem; color:var(--text-2); }
.sm-row.head { background:none; border:none; font-size:0.8rem; letter-spacing:.1em; text-transform:uppercase; color:var(--text-2); font-weight:700; padding-bottom:0; }
.sm-pos { font-weight:800; color:var(--text-2); text-align:center; }
.sm-team { display:flex; align-items:center; gap:.6rem; min-width:0; font-weight:700; color:var(--text-1); }
.sm-team span:last-child { overflow-wrap:anywhere; }
.sm-pts b { color:var(--text-1); font-size:.95rem; }
.sm-pts small { color:var(--text-2); display:block; font-size:0.8rem; }
.sm-bar { display:flex; height:12px; border-radius:999px; overflow:hidden; background:rgba(255,255,255,.05); }
.sm-bar i { display:block; height:100%; }
.sm-n { text-align:right; font-variant-numeric:tabular-nums; color:var(--text-3); }
.sm-n.on { color:var(--text-1); font-weight:800; }
.sm-n.t.on { color:#F6E05E; } .sm-n.c.on { color:var(--accent); } .sm-n.e.on { color:#63B3ED; } .sm-n.d.on { color:#F87171; }
@media (max-width: 760px) {
  .sm-row { grid-template-columns: 1.4rem 1fr 3.4rem; }
  .sm-row .sm-bar, .sm-row .sm-n { display:none; }
  .sm-row.head { display:none; }
  .sm-row .sm-bar { display:flex; grid-column:1 / -1; }
}
</style>
"""

st.html(CSS)

with st.spinner("Simulando miles de temporadas con el calendario real. La primera vez puede tardar hasta un minuto..."):
    data, error = load_simulacion()
if not data:
    error_banner(error)
    st.stop()

equipos = data["equipos"]
total = len(equipos)

page_header(
    "Simulador",
    "El resto de la",
    data["temporada"],
    "Se juegan miles de veces los partidos que quedan, con el calendario real y los goles "
    "esperados del modelo, y se cuenta cuántas veces acaba cada equipo en cada puesto.",
    chips=[
        ("Simulaciones", thousands(data["simulaciones"])),
        ("Partidos por jugar", thousands(data["partidos_restantes"])),
        ("Equipos", thousands(total)),
    ],
    anim=ANIM,
)

st.write("")


def tarjeta(titulo, fila, clave, color, detalle):
    valor = fila[clave] * 100
    return (
        f'<div class="sm-card" style="--c:{color}"><div class="k">{html.escape(titulo)}</div>'
        f'<div class="who">{crest(fila["equipo"], 42)}<div class="nm">{html.escape(team(fila["equipo"]))}</div></div>'
        f'<div class="big">{pct(valor, 1)}</div><div class="sub">{html.escape(detalle)}</div></div>'
    )


favorito = max(equipos, key=lambda f: f["titulo"])
champions = sorted(equipos, key=lambda f: -f["champions"])
frontera = [f for f in champions if 0.05 < f["champions"] < 0.95]
disputa = min(frontera, key=lambda f: abs(f["champions"] - 0.5)) if frontera else champions[3]
europa = max(equipos, key=lambda f: f["europa"])
peligro = max(equipos, key=lambda f: f["descenso"])
st.html(
    '<div class="sm-cards">'
    + tarjeta("Favorito al título", favorito, "titulo", YELLOW, f"{favorito['puntos_medios']:.0f} puntos medios al final")
    + tarjeta("Más igualado por Champions", disputa, "champions", PRIMARY, "Probabilidad de acabar entre los 4 primeros")
    + tarjeta("Más cerca de Europa League", europa, "europa", BLUE, "Probabilidad de acabar 5.º o 6.º")
    + tarjeta("Más en peligro", peligro, "descenso", RED, "Probabilidad de bajar a Segunda")
    + "</div>"
)

st.write("")
section("Dónde acabará cada equipo", "Reparto de las simulaciones por zona, ordenado por posición media final")
st.html(
    '<div class="sm-legend">'
    + "".join(f'<span><i style="background:{c}"></i>{n}</span>' for n, c in ZONAS)
    + "</div>"
)


def numero(valor, clase):
    activo = " on" if valor >= 0.005 else ""
    texto = "·" if valor < 0.0005 else (f"{valor * 100:.0f}%" if valor >= 0.1 else f"{valor * 100:.1f}%")
    return f'<span class="sm-n {clase}{activo}">{texto}</span>'


filas = [
    '<div class="sm-row head"><span></span><span>Equipo</span><span>Pts</span><span>Reparto de resultados</span>'
    '<span class="sm-n">Título</span><span class="sm-n">Champ.</span><span class="sm-n">Europa</span><span class="sm-n">Desc.</span></div>'
]
for i, f in enumerate(equipos, 1):
    t, ch, eu, de = f["titulo"], f["champions"], f["europa"], f["descenso"]
    partes = [t, ch - t, eu, max(0.0, 1 - ch - eu - de), de]
    barra = "".join(
        f'<i style="width:{p * 100:.2f}%;background:{c}"></i>' for p, (_, c) in zip(partes, ZONAS) if p > 0
    )
    filas.append(
        f'<div class="sm-row"><span class="sm-pos">{i}</span>'
        f'<span class="sm-team">{crest(f["equipo"], 30)}<span>{html.escape(team(f["equipo"]))}</span></span>'
        f'<span class="sm-pts"><b>{f["puntos_medios"]:.0f}</b><small>ahora {f["puntos_actuales"]}</small></span>'
        f'<span class="sm-bar">{barra}</span>'
        f'{numero(t, "t")}{numero(ch, "c")}{numero(eu, "e")}{numero(de, "d")}</div>'
    )
st.html('<div class="sm-table">' + "".join(filas) + "</div>")

st.write("")
section("Rango esperado", "La vela cubre del P25 al P75; los bigotes, del P5 al P95; el punto es la posición media")
chart_sim_boxplot(equipos, height=max(420, 26 * total + 70))

st.write("")
section("Distribución de posiciones", "Probabilidad de cada puesto final")
vista = st.segmented_control(
    "Vista", ["Todos los equipos", "Un equipo"], default="Todos los equipos", required=True, key="sim_vista"
)

if vista == "Un equipo":
    nombre = st.selectbox(
        "Equipo",
        [f["equipo"] for f in equipos],
        format_func=team,
        label_visibility="collapsed",
        key="sim_equipo",
    )
    fila = next(f for f in equipos if f["equipo"] == nombre)
    colores = [YELLOW] + [PRIMARY] * 3 + [BLUE] * 2 + [NEUTRO] * (total - 8) + [RED] * 3
    option = _base(legend=False)
    option["grid"] = {"left": 8, "right": 18, "top": 24, "bottom": 8, "containLabel": True}
    option["tooltip"] = {**option["tooltip"], "formatter": "Puesto {b}: {c}%"}
    option["xAxis"] = {"type": "category", "data": [str(i) for i in range(1, total + 1)], **_axis()}
    option["yAxis"] = {"type": "value", "axisLabel": {"color": MUTED, "formatter": "{value}%"}, **_axis()}
    option["series"] = [
        {
            "type": "bar",
            "barWidth": "62%",
            "data": [
                {"value": round(p * 100, 1), "itemStyle": {"color": colores[i], "borderRadius": [6, 6, 0, 0]},
                 "label": {"show": p >= 0.005}}
                for i, p in enumerate(fila["posiciones"])
            ],
            "label": {"show": True, "position": "top", "color": MUTED, "fontSize": 10,
                      "formatter": "{c}", "hideOverlap": True},
        }
    ]
    _render_chart(option, height=360, alt=f"Probabilidad de cada posición final de {team(nombre)}")
    st.caption(
        f"{team(nombre)}: posición media {fila['posicion_media']:.1f} y {fila['puntos_medios']:.0f} puntos al final."
    )
else:
    option = _base(legend=False, tooltip="item")
    option["grid"] = {"left": 8, "right": 24, "top": 8, "bottom": 56, "containLabel": True}
    option["xAxis"] = {
        "type": "category",
        "data": [str(i) for i in range(1, total + 1)],
        "name": "Posición final",
        "nameLocation": "middle",
        "nameGap": 30,
        "nameTextStyle": {"color": MUTED},
        "splitArea": {"show": False},
        **_axis(),
    }
    option["yAxis"] = {
        "type": "category",
        "inverse": True,
        "data": [team(f["equipo"]) for f in equipos],
        **_axis(TEXT),
    }
    option["visualMap"] = {
        "min": 0, "max": 60, "show": False, "dimension": 2,
        "inRange": {"color": ["rgba(18,35,26,0.55)", "#2a7341", "#74b87a", "#c6f2c1"]},
    }
    option["series"] = [
        {
            "type": "heatmap",
            "data": [
                [j, i, round(p * 100, 1)]
                for i, f in enumerate(equipos)
                for j, p in enumerate(f["posiciones"])
            ],
            "itemStyle": {"borderColor": "#060b08", "borderWidth": 2, "borderRadius": 4},
            "emphasis": {"itemStyle": {"borderColor": PRIMARY}},
        }
    ]
    _render_chart(option, height=max(420, 26 * total + 90), alt="Mapa de probabilidad de posición final por equipo")
    st.caption("Cuanto más claro, más veces acabó el equipo en ese puesto. Los puestos 1-4 son Champions y los tres últimos, descenso.")

st.write("")
st.caption(
    "Es una estimación: la fuerza de cada equipo se mantiene fija durante lo que queda de liga y el desempate "
    "no tiene en cuenta el enfrentamiento directo. Cómo funciona y cómo ha acertado en temporadas pasadas: pestaña Modelo."
)

footer()

mark_seen(PAGE)
