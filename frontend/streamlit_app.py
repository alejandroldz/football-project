"""LaLiga Intelligence — Streamlit frontend (solo consumo de API)."""

from __future__ import annotations

import os
from datetime import datetime
from typing import Any

import requests
import streamlit as st

# -----------------------------------------------------------------------------
# Configuración
# -----------------------------------------------------------------------------
API_URL = os.getenv("API_URL", "http://localhost:8000").rstrip("/")

st.set_page_config(
    page_title="LaLiga Intelligence",
    page_icon=":material/sports_soccer:",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -----------------------------------------------------------------------------
# Helpers de API
# -----------------------------------------------------------------------------


def api(path: str, method: str = "GET", payload: Any = None, timeout: int = 30) -> Any:
    try:
        response = requests.request(
            method, f"{API_URL}{path}", json=payload, timeout=timeout,
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        st.session_state.api_error = str(exc)
        return None


@st.cache_data(ttl=60)
def load_health() -> dict | None:
    return api("/health")


@st.cache_data(ttl=60)
def load_matches() -> list[dict]:
    data = api("/next-matches")
    return data.get("partidos", []) if data else []


@st.cache_data(ttl=60)
def load_predictions() -> list[dict]:
    data = api("/next-matches/predict", "POST")
    return data if isinstance(data, list) else []


def analyze_match(local: str, visitante: str, fecha: str) -> dict | None:
    return api(
        "/next-matches/analyze", "POST",
        {"local": local, "visitante": visitante, "fecha": fecha}, 90,
    )


def bets_match(local: str, visitante: str, fecha: str) -> dict | None:
    return api(
        "/next-matches/bets", "POST",
        {"local": local, "visitante": visitante, "fecha": fecha}, 90,
    )


def chat_agent(messages: list[dict]) -> str | None:
    data = api("/chat", "POST", {"messages": messages}, 120)
    return data.get("response") if data else None


# -----------------------------------------------------------------------------
# Utilidades de presentación
# -----------------------------------------------------------------------------


def match_id(match: dict) -> str:
    return f"{match['equipo_local']}|{match['equipo_visitante']}|{str(match['fecha_partido'])[:10]}"


def prediction_id(prediction: dict) -> str:
    return f"{prediction['local']}|{prediction['visitante']}|{str(prediction['fecha'])[:10]}"


def title_team(name: str) -> str:
    return " ".join(part.capitalize() for part in str(name).split())


def initials(name: str) -> str:
    words = str(name).split()
    if len(words) >= 2:
        return "".join(word[0] for word in words[:2]).upper()
    return str(name[:2]).upper()


def format_date(value: str) -> str:
    try:
        date_obj = datetime.strptime(str(value)[:10], "%Y-%m-%d")
        months = [
            "ene", "feb", "mar", "abr", "may", "jun",
            "jul", "ago", "sep", "oct", "nov", "dic",
        ]
        return f"{date_obj.day} {months[date_obj.month - 1]} · {date_obj.year}"
    except ValueError:
        return str(value)


def result_label(code: str) -> str:
    return {"H": "Victoria local", "D": "Empate", "A": "Victoria visitante"}.get(code, code)


def confidence(prediction: dict | None) -> float:
    if not prediction:
        return 0.0
    return max(
        float(prediction.get("probabilidad_local", 0)),
        float(prediction.get("probabilidad_empate", 0)),
        float(prediction.get("probabilidad_visitante", 0)),
    )


# -----------------------------------------------------------------------------
# Estado de sesión
# -----------------------------------------------------------------------------
st.session_state.setdefault("messages", [])
st.session_state.setdefault("analysis", {})
st.session_state.setdefault("bets", {})
st.session_state.setdefault("api_error", None)

# -----------------------------------------------------------------------------
# Sidebar: navegación y estado
# -----------------------------------------------------------------------------
with st.sidebar:
    st.markdown(
        """
        <div style="display:flex; align-items:center; gap:10px; margin-bottom:1.5rem;">
            <div style="width:38px;height:38px;border-radius:12px;background:#a3d99e;
                color:#071409;display:grid;place-items:center;font-weight:800;
                box-shadow:0 8px 24px rgba(163,217,158,0.18);">⚽</div>
            <div style="font-weight:800;font-size:16px;line-height:1.05;">
                LaLiga <span style="color:#a3d99e;display:block;">Intelligence</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.caption("Workspace")

    section = st.segmented_control(
        "Sección",
        ["Predicciones", "Análisis IA", "Chat del analista"],
        key="nav_section",
        label_visibility="collapsed",
    )

    st.caption("Modelo")
    st.caption("XGBoost · 1X2")
    st.caption("Datos vía API FastAPI")

    if st.button("Actualizar datos", key="refresh_data", width="stretch", icon=":material/refresh:"):
        load_health.clear()
        load_matches.clear()
        load_predictions.clear()
        st.rerun()

    health = load_health()
    api_ok = bool(health)
    st.caption(f"API · {'Conectada' if api_ok else 'Desconectada'}")

# -----------------------------------------------------------------------------
# Datos (solo API)
# -----------------------------------------------------------------------------
matches = load_matches()
predictions = load_predictions()
prediction_by_id = {prediction_id(item): item for item in predictions}

if section is None:
    section = "Predicciones"

# Topbar
with st.container(horizontal=True, horizontal_alignment="distribute"):
    with st.container():
        st.caption("Season 2026 / 27")
        st.title("LaLiga")
    with st.container():
        st.markdown(
            "<div style='display:flex;align-items:center;gap:8px;"
            "border:1px solid rgba(163,217,158,0.16);background:rgba(13,22,17,0.8);"
            "border-radius:999px;padding:8px 14px;font-size:12px;font-weight:600;"
            "color:#94a89a;white-space:nowrap;'>"
            "<div style='width:7px;height:7px;border-radius:50%;background:#a3d99e;"
            "box-shadow:0 0 12px #a3d99e;animation:pulse 2s infinite;'></div>"
            "Live match intelligence"
            "</div>",
            unsafe_allow_html=True,
        )

if not matches:
    st.error("No hay próximos partidos disponibles.")
    if st.session_state.api_error:
        st.caption(f"API: {st.session_state.api_error}")
    st.stop()

# -----------------------------------------------------------------------------
# Enriquecido
# -----------------------------------------------------------------------------


def get_feature(match: dict, prediction: dict | None) -> dict:
    if prediction:
        probabilities = {
            "H": float(prediction.get("probabilidad_local", 0)),
            "D": float(prediction.get("probabilidad_empate", 0)),
            "A": float(prediction.get("probabilidad_visitante", 0)),
        }
        best_code = max(probabilities, key=probabilities.get)
        return {
            "prediction": prediction,
            "probabilities": probabilities,
            "best_code": best_code,
        }
    return {
        "prediction": None,
        "probabilities": {"H": 0, "D": 0, "A": 0},
        "best_code": "H",
    }


enriched = []
for match in matches:
    prediction = prediction_by_id.get(match_id(match))
    enriched.append((match, get_feature(match, prediction)))

with_confidence = [
    confidence(feature["prediction"])
    for _, feature in enriched
    if feature["prediction"] is not None
]
avg_confidence = sum(with_confidence) / len(with_confidence) if with_confidence else 0
home_count = sum(
    1 for _, feature in enriched
    if feature["prediction"] and feature["prediction"].get("prediction") == "H"
)

# -----------------------------------------------------------------------------
# Métricas globales
# -----------------------------------------------------------------------------
with st.container(horizontal=True):
    st.metric("Próximos partidos", f"{len(matches)}", "Fixtures", border=True)
    st.metric("Predicciones listas", f"{len(predictions)}", "100%", border=True)
    st.metric("Confianza media", f"{avg_confidence:.0%}", "XGB", border=True)
    st.metric("Favoritos locales", f"{home_count}", "H", border=True)

# -----------------------------------------------------------------------------
# Sección: Predicciones — un partido a la vez con flechas de navegación
# -----------------------------------------------------------------------------
if section == "Predicciones":
    st.markdown("### Próxima jornada")
    st.caption("Modelo 1X2 · Probabilidades calibradas")

    # Filtros (opcionales, se aplican antes de la navegación)
    with st.container(horizontal=True, vertical_alignment="bottom"):
        search = st.text_input(
            "Buscar",
            placeholder="Buscar equipo...",
            label_visibility="collapsed",
            key="pred_search",
        )
        date_options = sorted({str(m["fecha_partido"])[:10] for m in matches})
        date_filter = st.selectbox(
            "Fecha",
            ["Todas las fechas"] + date_options,
            label_visibility="collapsed",
            key="pred_date",
        )

    filtered = []
    for match, feature in enriched:
        text = f"{match['equipo_local']} {match['equipo_visitante']}".lower()
        if search and search.lower() not in text:
            continue
        if date_filter != "Todas las fechas" and str(match["fecha_partido"])[:10] != date_filter:
            continue
        filtered.append((match, feature))

    if not filtered:
        st.info("No hay partidos que coincidan con los filtros.")
    else:
        # Índice de navegación en sesión
        st.session_state.setdefault("pred_index", 0)
        idx = st.session_state.pred_index
        if idx < 0:
            idx = 0
        if idx >= len(filtered):
            idx = len(filtered) - 1
        st.session_state.pred_index = idx

        match, feature = filtered[idx]
        prediction = feature["prediction"]
        probabilities = feature["probabilities"]
        best_code = feature["best_code"]
        local = title_team(match["equipo_local"])
        visitante = title_team(match["equipo_visitante"])

        # ---------- Navegación flechas ----------
        nav_left, nav_center, nav_right = st.columns([1, 3, 1])
        with nav_left:
            if st.button(
                "← anterior",
                key="nav_prev",
                width="stretch",
                disabled=(idx == 0),
                icon=":material/chevron_left:",
            ):
                st.session_state.pred_index = idx - 1
                st.rerun()
        with nav_center:
            st.markdown(
                f"<div style='text-align:center;font-weight:800;color:#a3d99e;"
                f"font-size:13px;letter-spacing:0.1em;'>"
                f"Partido {idx + 1} de {len(filtered)}</div>",
                unsafe_allow_html=True,
            )
        with nav_right:
            if st.button(
                "siguiente →",
                key="nav_next",
                width="stretch",
                disabled=(idx == len(filtered) - 1),
                icon=":material/chevron_right:",
            ):
                st.session_state.pred_index = idx + 1
                st.rerun()

        st.divider()

        # ---------- Partido destacado ----------
        with st.container(border=True):
            # Fecha y equipos
            top_left, top_right = st.columns([4, 1], vertical_alignment="center")
            with top_left:
                st.caption(format_date(match["fecha_partido"]))
                st.markdown(f"### {local} vs {visitante}")
                st.caption(
                    f"Pronóstico del modelo: {result_label(best_code) if prediction else 'Sin predicción'}"
                )
            with top_right:
                st.metric(
                    "Confianza",
                    f"{confidence(prediction):.0%}",
                    border=True,
                )

            st.divider()

            # Escudos / equipos grandes
            t1, vs, t2 = st.columns([1, 0.15, 1], vertical_alignment="center")
            with t1:
                st.markdown(f"## {initials(local)}")
                st.markdown(f"### {local}")
            with vs:
                st.markdown("<div style='text-align:center;font-size:40px;color:#a3d99e;'>vs</div>", unsafe_allow_html=True)
            with t2:
                st.markdown(f"## {initials(visitante)}")
                st.markdown(f"### {visitante}")

            st.divider()

            # Probabilidades 1X2 grandes
            st.markdown("#### Probabilidades 1X2")
            p1, p2, p3 = st.columns(3)
            with p1:
                st.metric(
                    "Victoria local",
                    f"{probabilities['H']:.0%}",
                    border=True,
                )
            with p2:
                st.metric(
                    "Empate",
                    f"{probabilities['D']:.0%}",
                    border=True,
                )
            with p3:
                st.metric(
                    "Victoria visitante",
                    f"{probabilities['A']:.0%}",
                    border=True,
                )

            st.divider()

            # ---------- Acciones ----------
            key = match_id(match)
            a1, a2 = st.columns(2)
            with a1:
                if st.button(
                    "Analizar con IA",
                    key=f"btn_analyze_{key}",
                    type="primary",
                    width="stretch",
                    icon=":material/analytics:",
                ):
                    result = analyze_match(
                        match["equipo_local"],
                        match["equipo_visitante"],
                        str(match["fecha_partido"])[:10],
                    )
                    if result:
                        st.session_state.analysis[key] = result.get("analisis", "")
                        st.rerun()
            with a2:
                if st.button(
                    "Estrategia de apuestas",
                    key=f"btn_bets_{key}",
                    width="stretch",
                    icon=":material/attach_money:",
                ):
                    result = bets_match(
                        match["equipo_local"],
                        match["equipo_visitante"],
                        str(match["fecha_partido"])[:10],
                    )
                    if result:
                        st.session_state.bets[key] = result.get("analisis", "")
                        st.rerun()

            if key in st.session_state.analysis:
                with st.expander("Análisis IA", icon=":material/insights:", expanded=True):
                    st.write(st.session_state.analysis[key])
            if key in st.session_state.bets:
                with st.expander("Estrategia IA", icon=":material/attach_money:", expanded=True):
                    st.write(st.session_state.bets[key])

        # ---------- Estadísticas detalladas del partido ----------
        st.markdown("#### Estadísticas del partido")
        st.caption("Métricas calculadas previo al encuentro")

        # Extraer estadísticas disponibles del match (features)
        def stat(label, clave, formato="{:.2f}", unidad=""):
            valor = match.get(clave)
            if valor is None or (isinstance(valor, float) and str(valor) == "nan"):
                return
            try:
                st.metric(label, f"{formato.format(float(valor))} {unidad}".strip(), border=True)
            except Exception:
                pass

        # Fila 1: Elo y forma
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            elo = match.get("elo_local_pre")
            if elo is not None:
                st.metric("Elo local", f"{float(elo):.0f}", border=True)
        with c2:
            elo_v = match.get("elo_visitante_pre")
            if elo_v is not None:
                st.metric("Elo visitante", f"{float(elo_v):.0f}", border=True)
        with c3:
            diff = match.get("elo_diferencia_pre")
            if diff is not None:
                st.metric("Diferencia Elo", f"{float(diff):+.0f}", border=True)
        with c4:
            esp = match.get("elo_expectativa_local_pre")
            if esp is not None:
                st.metric("Expectativa local", f"{float(esp):.0%}", border=True)

        # Fila 2: goles y xG
        c5, c6, c7, c8 = st.columns(4)
        with c5:
            gf5 = match.get("goles_favor_media_5_local_pre")
            if gf5 is not None:
                st.metric("Goles a favor (5) local", f"{float(gf5):.2f}", border=True)
        with c6:
            gc5 = match.get("goles_contra_media_5_local_pre")
            if gc5 is not None:
                st.metric("Goles contra (5) local", f"{float(gc5):.2f}", border=True)
        with c7:
            xg5 = match.get("xg_favor_media_5_local_pre")
            if xg5 is not None:
                st.metric("xG a favor (5) local", f"{float(xg5):.2f}", border=True)
        with c8:
            xgc5 = match.get("xg_contra_media_5_local_pre")
            if xgc5 is not None:
                st.metric("xG contra (5) local", f"{float(xgc5):.2f}", border=True)

        # Fila 3: visitante
        c9, c10, c11, c12 = st.columns(4)
        with c9:
            gf5v = match.get("goles_favor_media_5_visitante_pre")
            if gf5v is not None:
                st.metric("Goles a favor (5) visitante", f"{float(gf5v):.2f}", border=True)
        with c10:
            gc5v = match.get("goles_contra_media_5_visitante_pre")
            if gc5v is not None:
                st.metric("Goles contra (5) visitante", f"{float(gc5v):.2f}", border=True)
        with c11:
            xg5v = match.get("xg_favor_media_5_visitante_pre")
            if xg5v is not None:
                st.metric("xG a favor (5) visitante", f"{float(xg5v):.2f}", border=True)
        with c12:
            xgc5v = match.get("xg_contra_media_5_visitante_pre")
            if xgc5v is not None:
                st.metric("xG contra (5) visitante", f"{float(xgc5v):.2f}", border=True)

        # Fila 4: racha y más
        c13, c14, c15, c16 = st.columns(4)
        with c13:
            racha = match.get("racha_tipo_local_pre")
            longitud = match.get("racha_longitud_local_pre")
            if racha is not None:
                label_racha = {"V": "Racha victoria", "E": "Racha empate", "D": "Racha derrota"}.get(str(racha), str(racha))
                st.metric(label_racha, f"{longitud}" if longitud is not None else "", border=True)
        with c14:
            pts = match.get("puntos_por_partido_temporada_local_pre")
            if pts is not None:
                st.metric("Pts/partido local", f"{float(pts):.2f}", border=True)
        with c15:
            ptsv = match.get("puntos_por_partido_temporada_visitante_pre")
            if ptsv is not None:
                st.metric("Pts/partido visitante", f"{float(ptsv):.2f}", border=True)
        with c16:
            dias = match.get("dias_desde_ultimo_partido_liga_local_pre")
            if dias is not None:
                st.metric("Días desde último", f"{int(float(dias))}", border=True)

# -----------------------------------------------------------------------------
# Sección: Análisis IA
# -----------------------------------------------------------------------------
elif section == "Análisis IA":
    st.markdown("### Centro de análisis")
    st.caption("Selecciona un partido para generar contexto")

    options = {
        f"{title_team(m['equipo_local'])} vs {title_team(m['equipo_visitante'])} · {format_date(m['fecha_partido'])}": m
        for m in matches
    }
    selected = st.selectbox("Partido", list(options), key="analysis_match", label_visibility="collapsed")
    match = options[selected]

    tab_tactico, tab_apuestas = st.tabs(["Análisis táctico", "Estrategia de apuestas"])
    payload_local = match["equipo_local"]
    payload_visitante = match["equipo_visitante"]
    payload_fecha = str(match["fecha_partido"])[:10]
    key = match_id(match)

    with tab_tactico:
        if st.button(
            "Generar análisis",
            key=f"gen_tactico_{key}",
            type="primary",
            width="stretch",
            icon=":material/insights:",
        ):
            with st.status("El analista está preparando el informe…", expanded=True) as status:
                result = analyze_match(payload_local, payload_visitante, payload_fecha)
                if result:
                    st.session_state.analysis[key] = result.get("analisis", "")
                    status.update(label="Informe listo", state="complete")
                else:
                    status.update(label="No se pudo generar el análisis", state="error")
            if key in st.session_state.analysis:
                st.write(st.session_state.analysis[key])

    with tab_apuestas:
        if st.button(
            "Generar estrategia",
            key=f"gen_apuestas_{key}",
            type="primary",
            width="stretch",
            icon=":material/attach_money:",
        ):
            with st.status("Evaluando mercados…", expanded=True) as status:
                result = bets_match(payload_local, payload_visitante, payload_fecha)
                if result:
                    st.session_state.bets[key] = result.get("analisis", "")
                    status.update(label="Estrategia lista", state="complete")
                else:
                    status.update(label="No se pudo generar la estrategia", state="error")
            if key in st.session_state.bets:
                st.write(st.session_state.bets[key])

# -----------------------------------------------------------------------------
# Sección: Chat del analista
# -----------------------------------------------------------------------------
else:
    st.markdown("### Chat del analista")
    st.caption("Asistente especializado en LaLiga")

    # Mensajes previos
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    # Chips de sugerencia antes del primer mensaje
    prompt = None
    if not st.session_state.messages:
        suggestions = {
            ":blue[:material/help:] ¿Cómo llega el Real Madrid?": "¿Cómo llega el Real Madrid a su próximo partido?",
            ":green[:material/analytics:] Pronóstico Barcelona vs Villarreal": "¿Cuál es el pronóstico del partido Barcelona vs Villarreal?",
            ":orange[:material/attach_money:] Mejor apuesta de la jornada": "¿Cuál es la mejor apuesta para esta jornada?",
        }
        chip_pills = st.pills(
            "Prueba a preguntar:",
            list(suggestions.keys()),
            label_visibility="collapsed",
            key="chat_suggestions",
        )
        if chip_pills:
            prompt = suggestions[chip_pills]

    prompt_input = st.chat_input("Pregúntale al analista…", key="chat_input")
    if prompt_input:
        prompt = prompt_input

    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.write(prompt)

        with st.chat_message("assistant"):
            with st.status("Consultando al analista…", expanded=True) as status:
                response = chat_agent(st.session_state.messages)
                if response:
                    status.update(label="Respuesta lista", state="complete")
                    st.write(response)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": response}
                    )
                else:
                    status.update(label="El analista no respondió", state="error")
                    st.error(
                        "El agente no respondió. Verifica que la API esté en ejecución "
                        "y que exista un proveedor LLM configurado."
                    )
