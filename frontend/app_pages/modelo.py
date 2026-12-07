"""Ficha de los modelos: métricas, hiperparámetros e importancias.

Las tres vistas (1X2, Goles y Simulador) siguen la misma estructura visual:
cabecera con chips, tira de KPIs, contenido en gráficos y tarjetas, ficha
técnica en tarjetas kv y un desplegable de interpretación.
"""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from common import (
    GRAY,
    PRIMARY,
    VIOLET,
    anim_cls,
    chart_gauge,
    chart_grouped_bars,
    chart_ranking,
    error_banner,
    footer,
    kpi_row,
    load_goals_model_info,
    load_model_info,
    mark_seen,
    mobile_nav,
    num,
    page_header,
    pct,
    section,
    thousands,
    topbar,
)

PAGE = "modelo"
ANIM = anim_cls(PAGE)

topbar()
mobile_nav(PAGE)

# ---------------------------------------------------------------------------
# Piezas visuales comunes a las tres vistas
# ---------------------------------------------------------------------------


_CLASES = {"H": "1", "D": "X", "A": "2"}
_HIPERPARAMETROS = {
    "colsample_bytree": "Columnas por árbol",
    "learning_rate": "Tasa de aprendizaje",
    "max_depth": "Profundidad máxima",
    "n_estimators": "Nº de árboles",
    "subsample": "Submuestra",
    "min_child_weight": "Peso mínimo por hoja",
    "reg_lambda": "Regularización L2",
    "reg_alpha": "Regularización L1",
    "gamma": "Gamma",
}


def _hp_name(key: str) -> str:
    return _HIPERPARAMETROS.get(key, key.replace("_", " ").capitalize())


def _tiles(items: list[tuple[str, object]]) -> None:
    """Rejilla de tarjetas pequeñas etiqueta-valor (hiperparámetros, etc.)."""
    cells = "".join(
        f'<div class="lali-tile"><span class="k">{html.escape(str(label))}</span>'
        f"<b>{html.escape(str(value))}</b></div>"
        for label, value in items
    )
    st.html(f'<div class="lali-tiles">{cells}</div>')


def _facts(*cards: list[tuple[str, object]]) -> None:
    """Tarjetas de ficha técnica con filas etiqueta-valor (misma carta que partidos)."""
    rendered = []
    for rows in cards:
        body = "".join(
            f"<div><span>{html.escape(str(label))}</span><b>{html.escape(str(value))}</b></div>"
            for label, value in rows
        )
        rendered.append(
            f'<div class="lali-match"><div class="lali-kv" style="margin-top:0;">{body}</div></div>'
        )
    st.html(f'<div class="lali-facts">{"".join(rendered)}</div>')


def _steps(items: list[tuple[str, str]]) -> None:
    """Pasos numerados en tarjetas (cómo funciona un modelo)."""
    cells = "".join(
        f'<div class="lali-step"><span class="n">{index}</span>'
        f"<b>{html.escape(title)}</b><p>{html.escape(text)}</p></div>"
        for index, (title, text) in enumerate(items, 1)
    )
    st.html(f'<div class="lali-steps">{cells}</div>')


def _notes(items: list[str]) -> None:
    """Lista de notas dentro de una tarjeta, con marcadores de acento."""
    rows = "".join(
        '<div style="display:flex;gap:.6rem;align-items:flex-start;font-size:.84rem;'
        'color:var(--text-2);padding:.3rem 0;">'
        '<span style="color:var(--accent);font-weight:800;line-height:1.35;">•</span>'
        f"<span>{html.escape(text)}</span></div>"
        for text in items
    )
    st.html(f'<div class="lali-match">{rows}</div>')


def _figure(label: str, value: str, color: str = PRIMARY, margin: str = ".6rem") -> None:
    """Cifra grande suelta en tarjeta (como el log loss de la vista 1X2)."""
    st.html(
        f'<div class="lali-match" style="margin-top:{margin};">'
        f'<div class="lali-muted" style="font-size:0.8rem;">{html.escape(label)}</div>'
        f'<div style="font-size:1.9rem;font-weight:800;color:{color};line-height:1.1;">'
        f"{html.escape(str(value))}</div></div>"
    )


# ---------------------------------------------------------------------------
# Vista 1X2
# ---------------------------------------------------------------------------


def mostrar_modelo_1x2():
    info, error = load_model_info()
    if not info:
        error_banner(error)
        st.stop()

    metrics = info.get("metricas", {})
    training = info.get("entrenamiento", {})
    importances = pd.DataFrame(info.get("importancias", []))
    best_params = training.get("best_params", {}) if isinstance(training, dict) else {}

    test_accuracy = metrics.get("test_accuracy")
    cv_accuracy = metrics.get("cv_accuracy")
    log_loss = metrics.get("test_log_loss")

    page_header(
        "Inteligencia",
        "Dentro del",
        "modelo",
        (
            "Un XGBoost de clasificación 1X2 entrenado con validación temporal. "
            "Aquí se muestran sus métricas honestas de test, los hiperparámetros "
            "elegidos y las features que más pesan en cada pronóstico."
        ),
        chips=[
            ("Algoritmo", info.get("tipo") or "—"),
        ],
        anim=ANIM,
    )

    st.write("")

    st.html(
        kpi_row(
            [
                ("Accuracy test", pct((test_accuracy or 0) * 100, 1), "split temporal 80/20"),
                ("Accuracy CV", pct((cv_accuracy or 0) * 100, 1), "TimeSeriesSplit · 5 folds"),
                ("Log loss", num(log_loss, 3), "cuanto más bajo, mejor"),
                (
                    "Features",
                    thousands(info.get("features")),
                    f"clases {' / '.join(_CLASES.get(c, c) for c in info.get('clases', []))}",
                ),
            ]
        )
    )

    st.write("")

    section("Qué mira el modelo", "Importancia relativa de las 20 features principales")
    left, right = st.columns([1.6, 1], gap="large")
    with left:
        if not importances.empty:
            chart_ranking(
                importances.head(20),
                "etiqueta",
                "importancia",
                color=PRIMARY,
                height=560,
                suffix="%",
                label_width=230,
                alt="Importancia de las features del modelo",
            )
        else:
            st.caption("No hay importancias disponibles.")
    with right:
        chart_gauge(
            (test_accuracy or 0) * 100,
            "Accuracy en test",
            PRIMARY,
            height=210,
        )
        st.caption(
            "Referencia: elegir siempre al local acierta ~46% en el histórico; "
            "elegir al azar, ~33%. El modelo añade contexto de Elo, forma, xG y H2H."
        )
        _figure("Log loss", num(log_loss, 3), VIOLET)

    st.write("")

    section("Hiperparámetros", "Configuración ganadora de la búsqueda")
    if best_params:
        _tiles(
            [
                (_hp_name(str(key).replace("classifier__", "")), value)
                for key, value in best_params.items()
            ]
        )
    else:
        st.caption("No hay hiperparámetros disponibles.")

    st.write("")

    section("Ficha técnica", "Validación y métricas")
    _facts(
        [
            ("Algoritmo", info.get("tipo") or "—"),
            ("Clases", ", ".join(_CLASES.get(c, c) for c in info.get("clases", []))),
            ("Nº de features", info.get("features")),
        ],
        [
            ("Validación", training.get("cross_validation", "—")),
            ("Métrica de búsqueda", training.get("scoring", "—")),
            ("Accuracy CV", pct((cv_accuracy or 0) * 100, 2)),
            ("Accuracy test", pct((test_accuracy or 0) * 100, 2)),
            ("Log loss test", num(log_loss, 3)),
        ],
    )

    with st.expander("Cómo interpretar las métricas", icon=":material/info:"):
        st.markdown(
            """
            - **Accuracy** es el porcentaje de partidos cuyo resultado 1X2 se acierta.
              En fútbol, superar el 50% con validación temporal es un resultado sólido.
            - **Log loss** mide la calidad de las probabilidades, no solo del acierto.
              Un modelo que acierta pero con confianza mal calibrada recibe penalización.
            - **TimeSeriesSplit** entrena con el pasado y valida con el futuro, evitando
              fugas de información entre jornadas.
            - Las importancias son relativas: indican cuánto contribuye cada feature a
              las decisiones del árbol, no causalidad.
            """
        )


# ---------------------------------------------------------------------------
# Vista Goles
# ---------------------------------------------------------------------------

# (clave, nombre corto para gráficos, nombre largo para la ficha)
METRICAS_GOLES = [
    ("mae_goles_local", "MAE goles local", "Error medio absoluto de goles locales"),
    ("mae_goles_visitante", "MAE goles visitante", "Error medio absoluto de goles visitantes"),
    ("log_score_marcador", "Log score marcador", "Log score del marcador"),
    ("log_loss_mas_2_5", "Log loss +2,5", "Log loss de más de 2,5 goles"),
    ("ece_mas_2_5", "ECE +2,5", "Error de calibración de más de 2,5 goles"),
    ("deviance_goles_local", "Desviación goles local", "Desviación de goles locales"),
    ("deviance_goles_visitante", "Desviación goles visitante", "Desviación de goles visitantes"),
]


def mostrar_modelo_goles():
    info, error = load_goals_model_info()
    if not info:
        error_banner(error)
        return

    metrics = info.get("metrics", {})
    baseline = info.get("baseline", {})
    features = info.get("feature_columns", [])
    split = info.get("split", {})

    page_header(
        "Inteligencia",
        "Modelo de",
        "goles",
        "Estima los goles de cada equipo para calcular probabilidades de marcadores y líneas de goles.",
        chips=[
            ("Algoritmo", info.get("model_type") or "—"),
            ("Features", thousands(len(features))),
        ],
        anim=ANIM,
    )

    st.write("")

    def _ref(key: str) -> str:
        value = baseline.get(key)
        return f"referencia {num(value, 3)}" if value is not None else ""

    st.html(
        kpi_row(
            [
                ("MAE goles local", num(metrics.get("mae_goles_local"), 3), _ref("mae_goles_local")),
                ("MAE goles visitante", num(metrics.get("mae_goles_visitante"), 3), _ref("mae_goles_visitante")),
                ("Log score marcador", num(metrics.get("log_score_marcador"), 3), _ref("log_score_marcador")),
                ("ECE +2,5", num(metrics.get("ece_mas_2_5"), 3), _ref("ece_mas_2_5")),
            ]
        )
    )

    st.write("")

    mejora_rows = []
    for key, short, _long in METRICAS_GOLES:
        value, base = metrics.get(key), baseline.get(key)
        if value is None or base in (None, 0):
            continue
        mejora_rows.append(
            {"Métrica": short, "Mejora": round((base - value) / abs(base) * 100, 1)}
        )
    mejora = pd.DataFrame(mejora_rows)
    total = len(mejora_rows)
    mejores = sum(1 for row in mejora_rows if row["Mejora"] > 0)

    section("Modelo vs referencia", "Mejora porcentual frente al modelo de referencia. Mayor es mejor.")
    left, right = st.columns([1.6, 1], gap="large")
    with left:
        if not mejora.empty:
            chart_ranking(
                mejora.sort_values("Mejora", ascending=False),
                "Métrica",
                "Mejora",
                color=PRIMARY,
                height=340,
                suffix="%",
                alt="Mejora porcentual del modelo de goles frente a la referencia",
            )
        else:
            st.caption("No hay métricas de test disponibles.")
    with right:
        _figure("Métricas mejores que la referencia", f"{mejores} de {total}", PRIMARY, margin="0")
        st.caption(
            "La referencia es un modelo simple que sirve de listón: todas las "
            "métricas se miden en el mismo conjunto de test, con validación temporal."
        )
        _figure("Error de calibración +2,5", num(metrics.get("ece_mas_2_5"), 3), VIOLET)

    st.write("")

    section("Ficha técnica", "Validación y métricas")
    _facts(
        [
            ("Algoritmo", info.get("model_type") or "—"),
            ("Versión", info.get("version", "—")),
            ("Nº de features", len(features)),
        ],
        [
            (
                "Proporción de test",
                pct(split["test_size"] * 100, 0) if split.get("test_size") is not None else "—",
            ),
            ("Métricas evaluadas", total),
            ("Mejores que la referencia", f"{mejores} de {total}"),
        ],
    )

    if features:
        with st.expander(f"Variables de entrada ({len(features)})", icon=":material/list:"):
            chips = "".join(
                f'<span class="lali-chip">{html.escape(str(feature))}</span>'
                for feature in features
            )
            st.html(f'<div class="lali-chips">{chips}</div>')

    with st.expander("Cómo interpretar las métricas", icon=":material/info:"):
        st.markdown(
            f"""
            - **MAE** es el error medio en goles: un 0,90 significa que el modelo se
              equivoca en algo menos de un gol por equipo y partido.
            - **Log score del marcador** y **log loss +2,5** miden la calidad de las
              probabilidades de marcadores y de la línea de 2,5 goles; más bajo es mejor.
            - **ECE** es el error de calibración: cuánto se separan las probabilidades
              anunciadas de lo que acaba pasando. Cerca de 0 es muy buena señal. El de
              este modelo es {num(metrics.get('ece_mas_2_5'), 3)} (referencia {num(baseline.get('ece_mas_2_5'), 3)}).
            - La **desviación** compara lo bien que el modelo explica los goles reales
              frente a una distribución perfecta; más bajo es mejor.
            """
        )


# ---------------------------------------------------------------------------
# Vista Simulador
# ---------------------------------------------------------------------------

BACKTEST_ACIERTOS = pd.DataFrame(
    {
        "Zona": ["Título", "Descenso"],
        "Desde jornada 14": [round(8 / 9 * 100, 1), round(19 / 27 * 100, 1)],
        "Desde jornada 25": [round(8 / 9 * 100, 1), round(21 / 27 * 100, 1)],
    }
)
BACKTEST_BRIER = pd.DataFrame(
    {
        "Zona": ["Champions", "Europa", "Descenso"],
        "Desde jornada 14": [0.030, 0.071, 0.067],
        "Desde jornada 25": [0.019, 0.042, 0.053],
    }
)


def mostrar_simulador():
    page_header(
        "Inteligencia",
        "Simulador de",
        "temporada",
        "Montecarlo sobre el calendario real que queda: cada simulación juega todos los partidos pendientes y cuenta quién acaba dónde.",
        chips=[("Simulaciones", "100.000"), ("Método", "Montecarlo + Poisson")],
        anim=ANIM,
    )

    st.write("")

    st.html(
        kpi_row(
            [
                ("Campeón acertado", "8 de 9", "desde jornada 14 y 25"),
                ("Descensos acertados", "21 de 27", "desde jornada 25"),
                ("Error medio de puntos", "3,7", "5,1 desde jornada 14"),
                ("Brier descenso", "0,053", "0,067 desde jornada 14"),
            ]
        )
    )

    st.write("")

    section("Cómo funciona", "De los goles esperados a la clasificación final")
    _steps(
        [
            ("Calendario", "Se toman los partidos que aún no se han jugado de la temporada actual."),
            ("Goles esperados", "El modelo de goles estima cuántos marcará cada equipo en cada partido pendiente."),
            ("Una temporada simulada", "Los goles de cada partido se sortean con una distribución de Poisson y se suman puntos y goles a la clasificación actual."),
            ("Repetir", "Se repite 100.000 veces. El porcentaje de cada equipo es la fracción de temporadas en que acabó en ese puesto o zona."),
        ]
    )

    section("Supuestos", "Lo que el simulador no hace")
    _notes(
        [
            "La fuerza de cada equipo se mantiene fija durante lo que queda de liga (no sube ni baja con los resultados simulados).",
            "No conoce lesiones, sanciones, fichajes ni cambios de entrenador.",
            "Desempate por puntos, diferencia de goles y goles a favor; no usa el enfrentamiento directo.",
            "Zonas: Champions 1-4, Europa League 5-6, descenso 18-20.",
        ]
    )

    section("Backtest", "Temporadas 2017/18 a 2025/26, simulando desde la jornada 14 y la jornada 25")
    st.caption(
        "Cada prueba usa solo lo que se sabía en ese momento: modelo entrenado con partidos anteriores y el "
        "calendario real de esa temporada, comparado con la clasificación final real."
    )
    left, right = st.columns(2, gap="large")
    with left:
        chart_grouped_bars(
            BACKTEST_ACIERTOS,
            "Zona",
            ["Desde jornada 14", "Desde jornada 25"],
            colors=(GRAY, PRIMARY),
            height=300,
            suffix="%",
            alt="Aciertos del simulador en título y descenso por jornada de corte",
        )
    with right:
        chart_grouped_bars(
            BACKTEST_BRIER,
            "Zona",
            ["Desde jornada 14", "Desde jornada 25"],
            colors=(GRAY, PRIMARY),
            height=300,
            suffix="",
            alt="Brier del simulador por zona y jornada de corte",
        )

    st.write("")
    with st.expander("Cómo leer el backtest", icon=":material/info:"):
        st.markdown(
            """
            - **Aciertos:** de las 9 temporadas probadas, cuántas veces acertó el campeón
              y los tres descendidos, simulando desde la jornada 14 y desde la 25.
            - **Brier:** qué tan finas son las probabilidades (menor = mejor). Cuanto más
              avanzada la temporada, mejor.
            - **Cómo leerlo:** en Champions, Europa y descenso acierta más que dejar la
              tabla como está; para el campeón, el líder casi siempre gana. Los porcentajes
              muy altos o muy bajos son fiables; los del medio son una orientación, porque
              solo hay 9 temporadas de prueba.
            """
        )


@st.fragment
def vista_modelo() -> None:
    selected = st.segmented_control(
        "Modelo", ["1X2", "Goles", "Simulador"], default="1X2", required=True, key="model_view"
    )
    if selected == "Goles":
        mostrar_modelo_goles()
    elif selected == "Simulador":
        mostrar_simulador()
    else:
        mostrar_modelo_1x2()


vista_modelo()

st.caption("Football data provided by the Football-Data.org API")

footer()

mark_seen(PAGE)
