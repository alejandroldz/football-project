"""Ficha del modelo: métricas, hiperparámetros e importancias."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from common import (
    PRIMARY,
    VIOLET,
    chart_gauge,
    chart_ranking,
    error_banner,
    hero,
    load_model_info,
    num,
    pct,
    section,
    thousands,
)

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

hero(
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
        ("Versión", info.get("version") or "—"),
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
        f'<div class="lali-muted" style="font-size:.72rem;margin-top:.25rem;">'
        "Penaliza la confianza mal calibrada: 1.0 equivale a azar puro en 3 clases."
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
    st.caption("El manifiesto no incluye hiperparámetros.")

st.write("")

section("Ficha técnica", "Origen de los datos y validación")
left, right = st.columns(2, gap="large")
with left:
    st.markdown(
        f"""
        - **Nombre:** `{info.get('nombre')}`
        - **Versión:** `{info.get('version')}`
        - **Tipo:** `{info.get('tipo')}`
        - **Objetivo:** `{info.get('objetivo')}`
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
