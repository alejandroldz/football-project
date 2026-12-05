"""Ficha del modelo: métricas, hiperparámetros e importancias."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from common import (
    PRIMARY,
    VIOLET,
    anim_cls,
    chart_gauge,
    chart_ranking,
    error_banner,
    load_goals_model_info,
    load_model_info,
    mark_seen,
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
            ("Features", thousands(info.get("features"))),
            ("Accuracy test", pct((test_accuracy or 0) * 100, 1)),
        ],
    )

    st.write("")

    m1, m2, m3, m4 = st.columns(4, gap="small")
    with m1:
        st.metric(
            "Accuracy test",
            pct((test_accuracy or 0) * 100, 1),
            "split temporal 80/20",
            border=True,
            delta_color="off",
        )
    with m2:
        st.metric(
            "Accuracy CV",
            pct((cv_accuracy or 0) * 100, 1),
            "TimeSeriesSplit · 5 folds",
            border=True,
            delta_color="off",
        )
    with m3:
        st.metric(
            "Log loss",
            num(log_loss, 3),
            "cuanto más bajo, mejor",
            border=True,
            delta_color="off",
        )
    with m4:
        st.metric(
            "Features",
            thousands(info.get("features")),
            f"clases {' / '.join(info.get('clases', []))}",
            border=True,
            delta_color="off",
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
                alt="Importancia de las features del modelo",
            )
        else:
            st.caption("El modelo no expone importancias de features.")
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
        st.html(
            f'<div class="lali-match" style="margin-top:.6rem;">'
            f'<div class="lali-muted" style="font-size:.75rem;">Log loss</div>'
            f'<div style="font-size:1.9rem;font-weight:800;color:{VIOLET};line-height:1.1;">'
            f"{num(log_loss, 3)}</div>"
            "</div></div>"
        )

    st.write("")

    section("Hiperparámetros", "Configuración ganadora de la búsqueda")
    if best_params:
        params = pd.DataFrame(
            [
                {
                    "Parámetro": str(key).replace("classifier__", ""),
                    "Valor": value,
                }
                for key, value in best_params.items()
            ]
        )
        st.dataframe(
            params,
            hide_index=True,
            width="stretch",
            height=min(420, 40 + len(params) * 35),
        )
    else:
        st.caption("No hay hiperparámetros disponibles.")

    st.write("")

    section("Ficha técnica", "Validación y métricas")
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown(
            f"""
            - **Clases:** {', '.join(info.get('clases', []))}
            - **Nº de features:** {info.get('features')}
            """
        )
    with right:
        st.markdown(
            f"""
            - **Validación:** `{training.get('cross_validation', '—')}`
            - **Métrica de búsqueda:** `{training.get('scoring', '—')}`
            - **Accuracy CV:** {pct((cv_accuracy or 0) * 100, 2)}
            - **Accuracy test:** {pct((test_accuracy or 0) * 100, 2)}
            - **Log loss test:** {num(log_loss, 3)}
            """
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


def mostrar_modelo_goles():
    info, error = load_goals_model_info()
    if not info:
        error_banner(error)
        return

    page_header(
        "Inteligencia",
        "Modelo de",
        "goles",
        "Estima los goles de cada equipo para calcular probabilidades de marcadores y líneas de goles.",
        chips=[
            ("Algoritmo", info.get("model_type") or "—"),
            ("Features", thousands(len(info.get("feature_columns", [])))),
        ],
    )

    metrics = info.get("metrics", {})
    baseline = info.get("baseline", {})
    labels = {
        "mae_goles_local": "Error medio absoluto de goles locales",
        "mae_goles_visitante": "Error medio absoluto de goles visitantes",
        "log_score_marcador": "Log score del marcador",
        "log_loss_mas_2_5": "Log loss de más de 2,5 goles",
        "ece_mas_2_5": "Error de calibración de más de 2,5 goles",
        "deviance_goles_local": "Desviación de goles locales",
        "deviance_goles_visitante": "Desviación de goles visitantes",
    }
    section("Métricas de test", "Comparación con el modelo de referencia. Los valores más bajos son mejores.")
    rows = [
        {"Métrica": label, "Modelo": num(metrics[key], 3), "Referencia": num(baseline.get(key), 3)}
        for key, label in labels.items()
        if key in metrics
    ]
    if rows:
        st.table(rows, alt="Métricas del modelo de goles y su referencia en el conjunto de test")
    else:
        st.caption("El manifiesto no incluye métricas de test.")

    with st.expander("Ficha técnica"):
        split = info.get("split", {})
        st.write("Versión", info.get("version", "—"))
        if split.get("test_size") is not None:
            st.write("Proporción de test", pct(split["test_size"] * 100, 0))
        st.write("Variables de entrada")
        st.code("\n".join(info.get("feature_columns", [])), language=None)


BACKTEST = [
    ("Campeón: favorito acertado", "8 de 9", "8 de 9"),
    ("Descendidos acertados (de 3 por temporada)", "19 de 27", "21 de 27"),
    ("Error medio de puntos finales", "5,1", "3,7"),
    ("Brier Champions (menor es mejor)", "0,030", "0,019"),
    ("Brier Europa", "0,071", "0,042"),
    ("Brier descenso", "0,067", "0,053"),
]


def mostrar_simulador():
    page_header(
        "Inteligencia",
        "Simulador de",
        "temporada",
        "Montecarlo sobre el calendario real que queda: cada simulación juega todos los partidos pendientes y cuenta quién acaba dónde.",
        chips=[("Simulaciones", "100.000"), ("Método", "Montecarlo + Poisson")],
    )
    st.write("")
    section("Cómo funciona", "De los goles esperados a la clasificación final")
    st.markdown(
        """
        1. **Calendario:** se toman los partidos que aún no se han jugado de la temporada actual.
        2. **Goles esperados:** el modelo de goles estima cuántos marcará cada equipo en cada partido pendiente.
        3. **Una temporada simulada:** los goles de cada partido se sortean con una distribución de Poisson
           y se suman puntos y goles a la clasificación actual.
        4. **Repetir:** se repite 100.000 veces. El porcentaje de cada equipo es la fracción de
           temporadas en que acabó en ese puesto o zona.
        """
    )
    section("Supuestos", "Lo que el simulador no hace")
    st.markdown(
        """
        - La fuerza de cada equipo se mantiene fija durante lo que queda de liga (no sube ni baja con los resultados simulados).
        - No conoce lesiones, sanciones, fichajes ni cambios de entrenador.
        - Desempate por puntos, diferencia de goles y goles a favor; no usa el enfrentamiento directo.
        - Zonas: Champions 1-4, Europa League 5-6, descenso 18-20.
        """
    )
    section("Backtest", "Temporadas 2017/18 a 2025/26, simulando desde la jornada 14 y la jornada 25")
    st.caption(
        "Cada prueba usa solo lo que se sabía en ese momento: modelo entrenado con partidos anteriores y el "
        "calendario real de esa temporada, comparado con la clasificación final real."
    )
    st.table(
        [{"Medida": nombre, "Desde jornada 14": a, "Desde jornada 25": b} for nombre, a, b in BACKTEST],
        alt="Resultados del backtest del simulador de temporada",
    )
    st.markdown(
        """
        - Supera con claridad a "quedarse como está" en Champions, Europa y descenso. En el título, mirar quién
          lidera la tabla va igual de bien: el líder casi siempre gana.
        - Está bien calibrado en los extremos (un 98% pasa el 98% de las veces), pero es algo plano en el medio:
          infravalora a los favoritos (un 60% pasa cerca del 72%) y sobrevalora un poco a los equipos con opciones medias.
        - Son 9 temporadas y los dos cortes comparten temporada, así que conviene leerlo como una orientación, no como una garantía.
        """
    )


selected = st.segmented_control(
    "Modelo", ["1X2", "Goles", "Simulador"], default="1X2", required=True, key="model_view"
)
if selected == "Goles":
    mostrar_modelo_goles()
elif selected == "Simulador":
    mostrar_simulador()
else:
    mostrar_modelo_1x2()

mark_seen(PAGE)
