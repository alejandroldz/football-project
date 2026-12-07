"""Constructores de gráficos ECharts del frontend.

Toda la estética común vive en `_base`/`_axis`: fondo transparente, Inter con
cifras tabulares, rejillas tenues y animaciones suaves. Las páginas importan
estas funciones a través de `common.py`.
"""

from __future__ import annotations

from typing import Any, Sequence

import pandas as pd
import streamlit as st

from components import team
from theme import (
    ACCENT,
    ACCENT_2,
    BLUE,
    BORDER_1,
    GRAY,
    GRID,
    MUTED,
    ORANGE,
    PALETTE,
    PRIMARY,
    RED,
    TEXT,
    TEXT_2,
    team_tint,
)

_HIGHLIGHT = [ACCENT, "#F2F7F3", ACCENT_2]


def _is_ranking(option: dict) -> bool:
    return (
        isinstance(option.get("yAxis"), dict)
        and option["yAxis"].get("type") == "category"
        and len(option.get("series", [])) == 1
        and option["series"][0].get("type") == "bar"
    )


def season_rates(seasons: pd.DataFrame) -> pd.DataFrame:
    """Compare complete and partial seasons using the same per-match unit."""
    valid = seasons.dropna(subset=["partidos", "goles", "xg_total"])
    valid = valid.loc[valid["partidos"] > 0].copy()
    valid["xG por partido"] = (valid["xg_total"] / valid["partidos"]).round(3)
    valid["Goles por partido"] = (valid["goles"] / valid["partidos"]).round(3)
    return valid


def _render_chart(option: dict, *, height: int, alt: str) -> None:
    """Keep labels inside narrow chart containers without changing the data."""
    mobile: dict[str, Any] = {}
    if "legend" in option:
        mobile["legend"] = {
            "type": "scroll",
            "top": "auto" if "bottom" in option["legend"] else 0,
            "bottom": option["legend"].get("bottom", "auto"),
        }
    if "radar" in option:
        mobile["radar"] = {
            "radius": "50%",
            "axisName": {"width": 64, "overflow": "break", "fontSize": 10},
        }
    series = option.get("series", [])
    if not _is_ranking(option) and any(item.get("type") in ("bar", "scatter") for item in series):
        mobile["series"] = [
            {"label": {"show": False}, "emphasis": {"label": {"show": False}}}
            for item in series
        ]
    # An empty fallback restores desktop options when the container grows again.
    responsive = {
        "baseOption": option,
        "media": [{"query": {"maxWidth": 360 if _is_ranking(option) else 480}, "option": mobile}, {"option": {}}],
    }
    st.echarts_chart(responsive, height=height, alt=alt)


def _base(legend: bool = True, tooltip: str = "axis") -> dict:
    option: dict[str, Any] = {
        "backgroundColor": "transparent",
        "textStyle": {"color": TEXT, "fontFamily": "Inter, sans-serif"},
        "animationDuration": 900,
        "animationEasing": "cubicOut",
        "animationDurationUpdate": 550,
        "animationEasingUpdate": "cubicOut",
        "tooltip": {"trigger": tooltip, "backgroundColor": "rgba(10,20,14,0.95)",
                    "borderColor": "rgba(163,217,158,0.25)", "textStyle": {"color": TEXT}},
        "grid": {"left": 8, "right": 18, "top": 46, "bottom": 8, "containLabel": True},
    }
    if legend:
        option["legend"] = {
            "top": 0,
            "textStyle": {"color": MUTED, "fontSize": 11},
            "itemWidth": 10,
            "itemHeight": 10,
            "icon": "roundRect",
        }
    return option


def _axis(label_color: str = MUTED) -> dict:
    return {
        "axisLine": {"lineStyle": {"color": GRID}},
        "axisTick": {"show": False},
        "axisLabel": {
            "color": label_color,
            "fontSize": 11,
            "hideOverlap": True,
            "fontVariantNumeric": "tabular-nums",
        },
        "splitLine": {"lineStyle": {"color": GRID}},
    }


def gradient(color_from: str, color_to: str, horizontal: bool = True) -> dict:
    return {
        "type": "linear",
        "x": 0,
        "y": 0,
        "x2": 1 if horizontal else 0,
        "y2": 0 if horizontal else 1,
        "colorStops": [
            {"offset": 0, "color": color_from},
            {"offset": 1, "color": color_to},
        ],
    }


def chart_ranking(
    df: pd.DataFrame,
    label_col: str,
    value_col: str,
    *,
    color: str = PRIMARY,
    height: int = 380,
    suffix: str = "",
    label_width: int = 140,
    alt: str = "",
) -> None:
    data = df[[label_col, value_col]].dropna().copy()
    option = _base(legend=False)
    option["grid"] = {"left": 8, "right": 52, "top": 12, "bottom": 8, "containLabel": True}
    option["xAxis"] = {"type": "value", **_axis(), "splitLine": {"show": False}}
    option["yAxis"] = {
        "type": "category",
        "inverse": True,
        **_axis(TEXT),
        "axisLabel": {"color": TEXT, "fontSize": 11, "width": label_width, "overflow": "truncate"},
        "splitLine": {"show": False},
    }
    option["dataset"] = {"source": data}
    option["series"] = [
        {
            "type": "bar",
            "name": value_col,
            "encode": {"x": value_col, "y": label_col},
            "barWidth": "58%",
            "itemStyle": {
                "color": gradient(f"{color}33", color),
                "borderRadius": [0, 8, 8, 0],
            },
            "label": {
                "show": True,
                "position": "right",
                "color": TEXT,
                "fontSize": 10,
                "fontWeight": 700,
                "formatter": f"{{@[1]}}{suffix}",
            },
        }
    ]
    _render_chart(option, height=height, alt=alt or f"{value_col} por {label_col}")


def chart_season_goals(df: pd.DataFrame, height: int = 380) -> None:
    option = _base(legend=True)
    option["grid"] = {"left": 8, "right": 8, "top": 52, "bottom": 8, "containLabel": True}
    option["dataset"] = {"source": df}
    option["xAxis"] = {"type": "category", **_axis()}
    option["yAxis"] = [
        {**_axis(), "type": "value", "name": "Goles", "nameTextStyle": {"color": MUTED, "fontSize": 11}},
        {
            **_axis(),
            "type": "value",
            "name": "Media",
            "nameTextStyle": {"color": MUTED, "fontSize": 11},
            "splitLine": {"show": False},
            "axisLabel": {"color": MUTED, "fontSize": 11, "formatter": "{value}"},
        },
    ]
    option["series"] = [
        {
            "type": "bar",
            "name": "Goles",
            "encode": {"x": "temporada", "y": "goles"},
            "barWidth": "52%",
            "itemStyle": {
                "color": gradient("#1e5c34", PRIMARY, horizontal=False),
                "borderRadius": [8, 8, 0, 0],
            },
        },
        {
            "type": "line",
            "name": "Media por partido",
            "yAxisIndex": 1,
            "encode": {"x": "temporada", "y": "media_goles"},
            "smooth": True,
            "symbolSize": 8,
            "lineStyle": {"width": 3, "color": BLUE},
            "itemStyle": {"color": BLUE},
            "areaStyle": {"color": gradient("rgba(99,179,237,0.28)", "rgba(99,179,237,0)", horizontal=False)},
        },
    ]
    _render_chart(option, height=height, alt="Goles totales y media por partido en cada temporada")


def chart_donut(
    labels: Sequence[str],
    values: Sequence[float],
    *,
    colors: Sequence[str] = (PRIMARY, ORANGE, BLUE),
    height: int = 300,
    center_label: str = "",
    alt: str = "",
) -> None:
    option = _base(legend=True, tooltip="item")
    option["legend"] = {
        "orient": "horizontal",
        "bottom": 0,
        "textStyle": {"color": MUTED, "fontSize": 11},
        "icon": "circle",
    }
    option["series"] = [
        {
            "type": "pie",
            "radius": ["58%", "82%"],
            "center": ["50%", "46%"],
            "avoidLabelOverlap": True,
            "itemStyle": {"borderColor": "#070B08", "borderWidth": 4},
            "label": {"show": False},
            "emphasis": {"scale": True, "scaleSize": 6},
            "data": [
                {"value": round(float(value), 1), "name": label, "itemStyle": {"color": color}}
                for label, value, color in zip(labels, values, colors)
            ],
        }
    ]
    if center_label:
        option["graphic"] = [
            {
                "type": "text",
                "left": "center",
                "top": "38%",
                "style": {
                    "text": center_label,
                    "fill": TEXT,
                    "fontSize": 22,
                    "fontWeight": 700,
                    "fontFamily": "Saira Condensed, Inter",
                },
            }
        ]
    _render_chart(option, height=height, alt=alt or "Distribución")


def chart_line(
    df: pd.DataFrame,
    x: str,
    ys: Sequence[str],
    *,
    colors: Sequence[str] = PALETTE,
    height: int = 320,
    area: bool = False,
    suffix: str = "",
    y_name: str = "",
    scale: bool = False,
    alt: str = "",
) -> None:
    option = _base(legend=len(ys) > 1)
    option["dataset"] = {"source": df}
    option["xAxis"] = {"type": "category", "boundaryGap": False, **_axis()}
    option["yAxis"] = {
        "type": "value",
        "scale": scale,
        "name": y_name,
        "nameTextStyle": {"color": MUTED, "fontSize": 11},
        **_axis(),
    }
    series = []
    for index, column in enumerate(ys):
        color = colors[index % len(colors)]
        item: dict[str, Any] = {
            "type": "line",
            "name": column,
            "encode": {"x": x, "y": column},
            "smooth": True,
            "showSymbol": False,
            "lineStyle": {"width": 3, "color": color},
            "itemStyle": {"color": color},
            "emphasis": {"focus": "series"},
        }
        if area:
            item["areaStyle"] = {
                "color": gradient(f"{color}40", f"{color}00", horizontal=False)
            }
        series.append(item)
    option["series"] = series
    _render_chart(
        option,
        height=height,
        alt=alt or f"Evolución de {', '.join(ys)}",
    )


def chart_gauge(value: float | None, label: str, color: str, height: int = 190) -> None:
    share = max(0.0, min(100.0, float(value or 0)))
    option = {
        "backgroundColor": "transparent",
        "animationDuration": 900,
        "animationEasing": "cubicOut",
        "series": [
            {
                "type": "gauge",
                "startAngle": 215,
                "endAngle": -35,
                "min": 0,
                "max": 100,
                "radius": "96%",
                "center": ["50%", "62%"],
                "progress": {"show": True, "width": 12, "roundCap": True,
                             "itemStyle": {"color": gradient(color, f"{color}88")}},
                "axisLine": {"lineStyle": {"width": 12, "color": [[1, "rgba(255,255,255,0.07)"]]}},
                "pointer": {"show": False},
                "axisTick": {"show": False},
                "splitLine": {"show": False},
                "axisLabel": {"show": False},
                "anchor": {"show": False},
                "detail": {
                    "valueAnimation": True,
                    "fontSize": 30,
                    "fontWeight": 700,
                    "color": TEXT,
                    "fontFamily": "Saira Condensed, Inter",
                    "offsetCenter": [0, "-2%"],
                    "formatter": "{value}%",
                },
                "title": {
                    "offsetCenter": [0, "48%"],
                    "color": MUTED,
                    "fontSize": 12,
                    "fontWeight": 600,
                },
                "data": [{"value": round(share, 1), "name": label}],
            }
        ],
    }
    _render_chart(option, height=height, alt=f"{label}: {share:.0f}%")


def chart_radar(
    labels: Sequence[str],
    series: dict[str, Sequence[float]],
    *,
    colors: Sequence[str] = (PRIMARY, BLUE),
    height: int = 360,
    alt: str = "",
) -> None:
    option = {
        "backgroundColor": "transparent",
        "textStyle": {"color": TEXT, "fontFamily": "Inter"},
        "animationDuration": 900,
        "animationEasing": "cubicOut",
        "animationDurationUpdate": 550,
        "tooltip": {
            "trigger": "item",
            "backgroundColor": "rgba(10,20,14,0.95)",
            "borderColor": "rgba(163,217,158,0.25)",
            "textStyle": {"color": TEXT},
        },
        "legend": {
            "bottom": 0,
            "textStyle": {"color": MUTED, "fontSize": 11},
            "icon": "circle",
        },
        "radar": {
            "indicator": [{"name": label, "max": 100} for label in labels],
            "radius": "66%",
            "center": ["50%", "46%"],
            "axisName": {"color": MUTED, "fontSize": 11},
            "splitLine": {"lineStyle": {"color": "rgba(163,217,158,0.14)"}},
            "splitArea": {
                "areaStyle": {"color": ["rgba(163,217,158,0.03)", "rgba(163,217,158,0.06)"]}
            },
            "axisLine": {"lineStyle": {"color": "rgba(163,217,158,0.14)"}},
        },
        "series": [
            {
                "type": "radar",
                "symbolSize": 5,
                "data": [
                    {
                        "value": [round(float(value), 1) for value in values],
                        "name": name,
                        "lineStyle": {"width": 2.5, "color": colors[index % len(colors)]},
                        "itemStyle": {"color": colors[index % len(colors)]},
                        "areaStyle": {"color": f"{colors[index % len(colors)]}33"},
                    }
                    for index, (name, values) in enumerate(series.items())
                ],
            }
        ],
    }
    _render_chart(option, height=height, alt=alt or "Comparativa radar")


def chart_scatter(
    df: pd.DataFrame,
    x: str,
    y: str,
    label: str,
    *,
    color: str = PRIMARY,
    height: int = 380,
    x_name: str = "",
    y_name: str = "",
    scale: bool = False,
    alt: str = "",
) -> None:
    data = df[[x, y, label]].dropna().copy()
    option = _base(legend=False, tooltip="item")
    option["grid"] = {"left": 8, "right": 24, "top": 34, "bottom": 36, "containLabel": True}
    option["dataset"] = {"source": data}
    option["xAxis"] = {
        "type": "value",
        "name": x_name,
        "scale": scale,
        "nameLocation": "middle",
        "nameGap": 26,
        "nameTextStyle": {"color": MUTED, "fontSize": 11, "align": "left"},
        **_axis(),
    }
    option["yAxis"] = {
        "type": "value",
        "name": y_name,
        "scale": scale,
        "nameTextStyle": {"color": MUTED, "fontSize": 11, "align": "left"},
        **_axis(),
    }
    if scale:
        option["xAxis"]["boundaryGap"] = ["8%", "8%"]
        option["yAxis"]["boundaryGap"] = ["12%", "12%"]
    option["series"] = [
        {
            "type": "scatter",
            "encode": {"x": x, "y": y, "tooltip": [label, x, y]},
            "symbolSize": 14,
            "itemStyle": {
                "color": color,
                "shadowBlur": 12,
                "shadowColor": f"{color}66",
                "borderColor": "#04120a",
                "borderWidth": 2,
            },
            "label": {
                "show": True,
                "position": "top",
                "color": MUTED,
                "fontSize": 10,
                "formatter": "{@[2]}",
            },
            "labelLayout": {"hideOverlap": True},
        }
    ]
    _render_chart(option, height=height, alt=alt or f"{y} frente a {x}")


def chart_grouped_bars(
    df: pd.DataFrame,
    x: str,
    ys: Sequence[str],
    *,
    colors: Sequence[str] = (PRIMARY, RED),
    height: int = 320,
    suffix: str = "",
    labels: bool = True,
    alt: str = "",
) -> None:
    option = _base(legend=len(ys) > 1)
    option["dataset"] = {"source": df}
    option["xAxis"] = {"type": "category", **_axis()}
    option["yAxis"] = {"type": "value", **_axis()}
    option["series"] = [
        {
            "type": "bar",
            "name": column,
            "encode": {"x": x, "y": column},
            "barGap": "12%",
            "itemStyle": {
                "color": gradient(f"{colors[index % len(colors)]}55", colors[index % len(colors)], horizontal=False),
                "borderRadius": [7, 7, 0, 0],
            },
            "label": {
                "show": labels,
                "position": "top",
                "color": MUTED,
                "fontSize": 10,
                "formatter": f"{{@{column}}}{suffix}",
            },
        }
        for index, column in enumerate(ys)
    ]
    _render_chart(option, height=height, alt=alt or f"{', '.join(ys)} por {x}")


def chart_stacked_bars(
    df: pd.DataFrame,
    x: str,
    ys: Sequence[str],
    *,
    colors: Sequence[str] = (PRIMARY, ORANGE, BLUE),
    height: int = 320,
    suffix: str = "%",
    alt: str = "",
) -> None:
    """Barras 100% apiladas (porcentajes por categoría)."""
    option = _base(legend=True)
    data = df.copy()
    for index, column in enumerate(ys):
        data[f"label_{index}"] = data[column].round(0)
    option["dataset"] = {"source": data}
    option["xAxis"] = {"type": "category", **_axis()}
    option["yAxis"] = {
        "type": "value",
        "max": 100,
        "axisLabel": {"color": MUTED, "fontSize": 11, "formatter": "{value}%"},
        **_axis(),
    }
    option["series"] = [
        {
            "type": "bar",
            "name": column,
            "stack": "total",
            "encode": {"x": x, "y": column},
            "barWidth": "54%",
            "itemStyle": {
                "color": colors[index % len(colors)],
                "borderColor": "#070B08",
                "borderWidth": 1,
            },
            "label": {
                "show": True,
                "color": "#06120a",
                "fontSize": 10,
                "fontWeight": 700,
                "formatter": f"{{@label_{index}}}{suffix}",
            },
            "emphasis": {"focus": "series"},
        }
        for index, column in enumerate(ys)
    ]
    _render_chart(
        option, height=height, alt=alt or f"Composición porcentual de {', '.join(ys)}"
    )


def chart_evolution(
    series: list[dict], jornadas: int, height: int = 420, equipos_total: int | None = None
) -> None:
    """Bump chart: todas las líneas grises y el top-3 actual destacado.

    Eje Y invertido (1 arriba), bandas de Champions y descenso, sin leyenda y
    etiquetas al final solo para los tres primeros. El eje cubre todas las
    posiciones alcanzadas por las líneas mostradas para no recortarlas;
    `equipos_total` (tamaño de la liga) fija la banda de descenso.
    """
    if not series:
        st.caption("Sin datos de evolución.")
        return

    def last_position(item: dict) -> float:
        for pos in reversed(item["posiciones"]):
            if pos:
                return float(pos)
        return 99.0

    ordered = sorted(series, key=last_position)
    leaders = {item["equipo"] for item in ordered[:3]}

    lineas = []
    for item in series:
        nombre = team(item["equipo"])
        destacado = item["equipo"] in leaders
        rank = ordered.index(item) if destacado else -1
        color = _HIGHLIGHT[rank] if destacado else "rgba(154,164,178,0.55)"
        linea: dict[str, Any] = {
            "type": "line",
            "name": nombre,
            "data": item["posiciones"],
            "smooth": True,
            "showSymbol": False,
            "lineStyle": {"width": 3 if destacado else 1.5, "color": color},
            "itemStyle": {"color": color},
            "emphasis": {"focus": "series", "lineStyle": {"width": 4}},
            "z": 3 if destacado else 1,
        }
        if destacado:
            linea["endLabel"] = {
                "show": True,
                "formatter": nombre if len(nombre) <= 12 else nombre[:11].rstrip() + "…",
                "color": color,
                "fontSize": 11,
                "fontWeight": 700,
                "distance": 6,
            }
            linea["labelLayout"] = {"moveOverlap": "shiftY"}
            linea["lineStyle"]["width"] = 3
        lineas.append(linea)

    liga = max(equipos_total or 0, len(series), 2)
    max_pos = max(
        (int(pos) for item in series for pos in item["posiciones"] if pos),
        default=liga,
    )
    option = {
        "backgroundColor": "transparent",
        "textStyle": {"color": TEXT, "fontFamily": "Inter"},
        "animationDuration": 900,
        "animationEasing": "cubicOut",
        "animationDurationUpdate": 550,
        "tooltip": {
            "trigger": "axis",
            "backgroundColor": "rgba(10,20,14,0.95)",
            "borderColor": "rgba(163,217,158,0.25)",
            "textStyle": {"color": TEXT},
        },
        "grid": {"left": 8, "right": 90, "top": 34, "bottom": 8, "containLabel": True},
        "xAxis": {
            "type": "category",
            "data": [str(i) for i in range(1, jornadas + 1)],
            "boundaryGap": False,
            **_axis(),
        },
        "yAxis": {
            "type": "value",
            "inverse": True,
            "min": 1,
            "max": max(max_pos, 2),
            "name": "Posición",
            "nameLocation": "start",
            "nameTextStyle": {"color": MUTED, "fontSize": 11},
            **_axis(),
        },
        "series": lineas
        + [
            {
                "type": "line",
                "data": [],
                "markArea": {
                    "silent": True,
                    "itemStyle": {"color": "rgba(99,179,237,0.06)"},
                    "label": {"show": False},
                    "data": [[{"yAxis": 1}, {"yAxis": 4}]],
                },
            },
            {
                "type": "line",
                "data": [],
                "markArea": {
                    "silent": True,
                    "itemStyle": {"color": "rgba(248,113,113,0.07)"},
                    "label": {"show": False},
                    "data": [[{"yAxis": liga - 2}, {"yAxis": liga}]],
                },
            },
        ],
    }
    _render_chart(option, height=height, alt="Evolución de la posición de cada equipo por jornada")


def chart_leader_bands(series: list[dict], height: int = 360) -> None:
    """Puntos del líder frente a las bandas de Champions (4.º) y descenso.

    Se agrega en el front desde los puntos acumulados por jornada que
    devuelve la API de evolución: en cada jornada, el máximo, el puntaje
    del 4.º y el del primer equipo en puestos de descenso.
    """
    equipos = [s for s in series if s.get("puntos")]
    if not equipos:
        st.caption("Sin datos de puntos por jornada.")
        return
    total = len(equipos)
    n = min(len(s["puntos"]) for s in equipos)
    lider, banda_champions, banda_descenso = [], [], []
    for i in range(n):
        puntos = sorted((s["puntos"][i] for s in equipos), reverse=True)
        lider.append(puntos[0])
        banda_champions.append(puntos[min(3, total - 1)])
        banda_descenso.append(puntos[min(total - 3, total - 1)])
    jornadas = [f"J{i}" for i in range(1, n + 1)]

    def linea(nombre, datos, color, area=False):
        serie = {
            "name": nombre,
            "type": "line",
            "smooth": 0.35,
            "symbol": "circle",
            "symbolSize": 5,
            "data": datos,
            "lineStyle": {"width": 2.2, "color": color},
            "itemStyle": {"color": color},
        }
        if area:
            serie["areaStyle"] = {"color": gradient(f"{color}22", f"{color}05")}
        return serie

    option = _base(legend=True)
    option["grid"] = {"left": 8, "right": 18, "top": 34, "bottom": 8, "containLabel": True}
    option["xAxis"] = {"type": "category", "boundaryGap": False, "data": jornadas, **_axis()}
    option["yAxis"] = {"type": "value", "name": "Puntos", "nameTextStyle": {"color": MUTED}, **_axis()}
    option["series"] = [
        linea("Líder", lider, ACCENT, area=True),
        linea("Banda Champions (4.º)", banda_champions, BLUE),
        linea("Banda descenso", banda_descenso, RED),
    ]
    _render_chart(option, height=height, alt="Puntos del líder frente a las bandas de Champions y descenso")


def chart_sim_boxplot(equipos: list[dict], height: int = 560) -> None:
    """Velas P5-P95 de la posición final simulada de cada equipo.

    Los percentiles salen de la distribución de posiciones que devuelve la
    API; la vela marca P25-P75, los bigotes P5-P95 y el punto la media.
    """
    if not equipos:
        return

    def q(dist: list[float], quantil: float) -> int:
        cum = 0.0
        for i, p in enumerate(dist, 1):
            cum += p
            if cum >= quantil - 1e-12:
                return i
        return len(dist)

    filas = [
        (
            team(f["equipo"]),
            [q(f["posiciones"], p) for p in (0.05, 0.25, 0.5, 0.75, 0.95)],
            round(f["posicion_media"], 1),
        )
        for f in equipos
    ]
    option = _base(legend=False, tooltip="item")
    option["grid"] = {"left": 8, "right": 30, "top": 16, "bottom": 34, "containLabel": True}
    option["xAxis"] = {
        "type": "value",
        "min": 0.5,
        "max": len(filas) + 0.5,
        "interval": 1,
        "name": "Posición final",
        "nameLocation": "middle",
        "nameGap": 28,
        "nameTextStyle": {"color": MUTED},
        **_axis(),
    }
    option["yAxis"] = {
        "type": "category",
        "inverse": True,
        "data": [nombre for nombre, _, _ in filas],
        **_axis(TEXT),
        "axisLabel": {"color": TEXT, "fontSize": 11},
    }
    option["series"] = [
        {
            "name": "Rango P5-P95",
            "type": "boxplot",
            "data": [
                {
                    "value": velas,
                    "itemStyle": {
                        "color": "rgba(163,217,158,0.14)",
                        "borderColor": ACCENT,
                        "borderWidth": 1.6,
                    },
                }
                for _, velas, _ in filas
            ],
            "boxWidth": [8, 16],
        },
        {
            "name": "Posición media",
            "type": "scatter",
            "symbolSize": 7,
            "data": [[media, i] for i, (_, _, media) in enumerate(filas)],
            "itemStyle": {"color": "#F6E05E", "borderColor": "#06120a", "borderWidth": 1},
        },
    ]
    _render_chart(option, height=height, alt="Rango P5-P95 de la posición final simulada")


def chart_race(series: list[dict], height: int = 520) -> None:
    """Carrera de barras animada: la clasificación jornada a jornada.

    Timeline ECharts con autoplay: cada paso es una jornada. La barra vale
    (equipos + 1 - posición): cuanto más larga, mejor clasificado. El
    tooltip se oculta porque el valor codificado no es un dato real.
    """
    if not series:
        st.caption("Sin datos de evolución para esta temporada.")
        return
    total = len(series)
    n_jornadas = max(len(s["posiciones"]) for s in series)
    base = _base(legend=False, tooltip="item")
    base["tooltip"] = {"show": False}
    base["grid"] = {"left": 8, "right": 24, "top": 38, "bottom": 64, "containLabel": True}
    base["xAxis"] = {"type": "value", "show": False, "max": total + 1}
    base["yAxis"] = {
        "type": "category",
        "inverse": True,
        **_axis(TEXT),
        "axisLabel": {"color": TEXT, "fontSize": 11},
        "splitLine": {"show": False},
    }
    base["series"] = [{"type": "bar", "barWidth": "60%", "label": {"show": False}}]
    base["timeline"] = {
        "axisType": "category",
        "data": [f"J{i}" for i in range(1, n_jornadas + 1)],
        "autoPlay": True,
        "playInterval": 1300,
        "loop": False,
        "currentIndex": 0,
        "bottom": 8,
        "left": 24,
        "right": 24,
        "label": {"color": TEXT_2, "fontSize": 10},
        "lineStyle": {"color": BORDER_1},
        "itemStyle": {"color": GRAY},
        "checkpointStyle": {"color": ACCENT, "borderColor": ACCENT},
        "controlStyle": {"color": ACCENT, "borderColor": ACCENT},
        "progress": {"lineStyle": {"color": ACCENT}, "itemStyle": {"color": ACCENT}, "label": {"color": ACCENT}},
        "emphasis": {"label": {"color": ACCENT}},
    }
    pasos = []
    for idx in range(n_jornadas):
        filas = []
        for item in series:
            posiciones = item["posiciones"]
            if idx >= len(posiciones) or not posiciones[idx]:
                continue
            pos = int(posiciones[idx])
            puntos = item.get("puntos", [])
            pts = puntos[idx] if idx < len(puntos) else None
            filas.append((team(item["equipo"]), pos, total + 1 - pos, team_tint(item["equipo"]), pts))
        filas.sort(key=lambda fila: fila[1])
        pasos.append(
            {
                "title": {"text": f"Jornada {idx + 1}", "textStyle": {"color": TEXT_2, "fontSize": 12}},
                "yAxis": {
                    "data": [
                        f"{pos}. {nombre}" + (f" · {pts} pts" if pts is not None else "")
                        for nombre, pos, _, _, pts in filas
                    ]
                },
                "series": [
                    {
                        "data": [
                            {
                                "value": valor,
                                "itemStyle": {
                                    "color": gradient(f"{tint}55", tint),
                                    "borderRadius": [0, 8, 8, 0],
                                },
                            }
                            for nombre, pos, valor, tint, _ in filas
                        ]
                    }
                ],
            }
        )
    # Timeline: baseOption + options no puede pasar por _render_chart (que
    # envuelve en su propio baseOption para el modo responsive).
    st.echarts_chart(
        {"baseOption": base, "options": pasos},
        height=height,
        alt="Carrera de la clasificación jornada a jornada",
    )

def chart_probabilities(
    df: pd.DataFrame,
    label: str,
    columns: Sequence[str] = ("Local", "Empate", "Visitante"),
    *,
    colors: Sequence[str] = (PRIMARY, ORANGE, BLUE),
    height: int = 380,
    alt: str = "",
) -> None:
    """Barras horizontales apiladas al 100% para probabilidades 1X2."""
    option = _base(legend=True, tooltip="axis")
    option["grid"] = {"left": 8, "right": 28, "top": 44, "bottom": 8, "containLabel": True}
    option["dataset"] = {"source": df}
    option["xAxis"] = {
        "type": "value",
        "max": 100,
        "axisLabel": {"color": MUTED, "fontSize": 11, "formatter": "{value}%"},
        **_axis(),
    }
    option["yAxis"] = {
        "type": "category",
        "inverse": True,
        "axisLabel": {"color": TEXT, "fontSize": 11},
        "axisLine": {"lineStyle": {"color": GRID}},
        "axisTick": {"show": False},
        "splitLine": {"show": False},
    }
    option["series"] = [
        {
            "type": "bar",
            "name": column,
            "stack": "prob",
            "encode": {"x": column, "y": label},
            "barWidth": "56%",
            "itemStyle": {
                "color": colors[index % len(colors)],
                "borderColor": "#070B08",
                "borderWidth": 1,
            },
            "emphasis": {"focus": "series"},
        }
        for index, column in enumerate(columns)
    ]
    _render_chart(
        option, height=height, alt=alt or "Probabilidades 1X2 por partido"
    )


def chart_score_heatmap(
    local: str,
    visitante: str,
    lam_local: float,
    lam_visitante: float,
    *,
    height: int = 340,
    alt: str = "",
) -> None:
    """Mapa de calor 6x6 de marcadores exactos (Poisson independiente)."""
    import math

    def pmf(k: int, lam: float) -> float:
        return math.exp(-lam) * lam**k / math.factorial(k)

    data = [
        [j, i, round(pmf(i, lam_local) * pmf(j, lam_visitante) * 100, 1)]
        for i in range(6)
        for j in range(6)
    ]
    tope = max(p[2] for p in data) or 1.0
    option = _base(legend=False, tooltip="item")
    option["grid"] = {"left": 8, "right": 18, "top": 34, "bottom": 8, "containLabel": True}
    option["xAxis"] = {
        "type": "category",
        "data": [str(i) for i in range(6)],
        "name": f"Goles {team(visitante)}",
        "nameLocation": "middle",
        "nameGap": 26,
        "nameTextStyle": {"color": MUTED, "fontSize": 11},
        "axisLine": {"show": False},
        "axisTick": {"show": False},
        "axisLabel": {"color": MUTED},
        "splitArea": {"show": False},
    }
    option["yAxis"] = {
        "type": "category",
        "data": [str(i) for i in range(6)],
        "name": f"Goles {team(local)}",
        "nameLocation": "middle",
        "nameGap": 34,
        "nameTextStyle": {"color": MUTED, "fontSize": 11},
        "axisLine": {"show": False},
        "axisTick": {"show": False},
        "axisLabel": {"color": MUTED},
        "splitArea": {"show": False},
    }
    option["visualMap"] = {
        "min": 0,
        "max": tope,
        "show": False,
        "inRange": {"color": ["#0D1510", "#1E4D2B", ACCENT]},
    }
    option["series"] = [
        {
            "type": "heatmap",
            "data": data,
            "label": {"show": True, "color": TEXT, "fontSize": 10},
            "itemStyle": {"borderColor": "#070B08", "borderWidth": 3, "borderRadius": 6},
            "emphasis": {"itemStyle": {"borderColor": ACCENT, "borderWidth": 1}},
        }
    ]
    _render_chart(
        option,
        height=height,
        alt=alt or f"Probabilidad de cada marcador exacto entre {team(local)} y {team(visitante)}",
    )


def chart_elo_history(df: pd.DataFrame, *, height: int = 340, alt: str = "") -> None:
    """Línea de Elo histórico con área y marcadores de máximo y mínimo."""
    option = _base(legend=False)
    option["dataset"] = {"source": df}
    option["xAxis"] = {"type": "category", "boundaryGap": False, **_axis()}
    option["yAxis"] = {
        "type": "value",
        "scale": True,
        "name": "Elo",
        "nameTextStyle": {"color": MUTED, "fontSize": 11},
        **_axis(),
    }
    option["series"] = [
        {
            "type": "line",
            "name": "Elo",
            "encode": {"x": "fecha", "y": "elo"},
            "smooth": True,
            "showSymbol": False,
            "lineStyle": {"width": 3, "color": PRIMARY},
            "itemStyle": {"color": PRIMARY},
            "areaStyle": {"color": gradient(f"{PRIMARY}40", f"{PRIMARY}00", horizontal=False)},
            "markPoint": {
                "symbolSize": 46,
                "label": {"fontSize": 10, "color": "#0A0F0C", "fontWeight": 700},
                "itemStyle": {"color": ACCENT},
                "data": [
                    {"type": "max", "name": "Máx"},
                    {"type": "min", "name": "Mín", "label": {"position": "bottom", "distance": 8}},
                ],
            },
        }
    ]
    _render_chart(option, height=height, alt=alt or "Elo histórico del equipo")
