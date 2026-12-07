"""Utilidades compartidas del frontend de LaLiga Analytics.

Hub de importaciones: el cliente de la API vive aquí; los tokens están en
`theme.py`, los componentes y ayudas de formato en `components.py` y los
gráficos en `charts.py`. Las páginas de `app_pages/` importan todo desde aquí.
"""

from __future__ import annotations

import json
import os
import time
from queue import Queue
from threading import Thread
from urllib.parse import urlsplit
from functools import wraps
from datetime import datetime, timezone
from typing import Any

import pandas as pd
import requests
import streamlit as st
import streamlit.components.v1 as components

# Reexportaciones: tokens, formato, componentes y gráficos.
from theme import (  # noqa: F401,E402
    ACCENT,
    ACCENT_2,
    BLUE,
    CLOSE_CALL,
    GRAY,
    GRID,
    MUTED,
    ORANGE,
    OUTCOME_COLORS,
    OUTCOME_LABELS,
    PALETTE,
    PRIMARY,
    PRIMARY_SOFT,
    RED,
    RESULT_COLORS,
    RESULT_LABELS,
    SURFACE,
    TEAL,
    TEXT,
    VIOLET,
    YELLOW,
    ZONE_COLORS,
    team_tint,
)
from components import (  # noqa: F401,E402
    ai_notice,
    LOADING_HTML,
    TEAM_NAMES,
    anim_cls,
    best_probability,
    counter,
    claves_partido,
    crest,
    crest_bg,
    form_pills,
    form_text,
    goals_detail_html,
    hero,
    initials,
    inject_css,
    kpi_row,
    kv_list,
    mark_seen,
    match_card,
    match_key_of,
    match_pill,
    mobile_nav,
    num,
    page_header,
    page_skeleton,
    pct,
    prob_bars,
    results_ribbon,
    rounded_1x2,
    select_match,
    section,
    short_date,
    sparkline,
    short_day,
    signed,
    stream_out,
    team,
    team_extras,
    team_code,
    thousands,
    topbar,
    tri_bar,
    weekday,
)
from components import error_banner as _error_banner  # noqa: E402
from charts import (  # noqa: F401,E402
    _axis,
    _base,
    _render_chart,
    chart_donut,
    chart_elo_history,
    chart_evolution,
    chart_gauge,
    chart_grouped_bars,
    chart_line,
    chart_probabilities,
    chart_leader_bands,
    chart_race,
    chart_sim_boxplot,
    chart_score_heatmap,
    chart_radar,
    chart_ranking,
    chart_scatter,
    chart_season_goals,
    chart_stacked_bars,
    gradient,
    season_rates,
)

# ---------------------------------------------------------------------------
# Configuración
# ---------------------------------------------------------------------------

API_URL = os.getenv("API_URL", "http://localhost:8000").rstrip("/")
REQUEST_TIMEOUT = 120

# ---------------------------------------------------------------------------
# Cliente de la API
# ---------------------------------------------------------------------------


# Best-effort diagnostics must never block the readiness loop.
_PROBE_LOGS = Queue(maxsize=128)


def _write_probe_log(message):
    try:
        print(message, flush=True)
    except Exception:
        pass


def _probe_log_writer(queue=_PROBE_LOGS):
    while True:
        message = queue.get()
        try:
            _write_probe_log(message)
        finally:
            queue.task_done()


try:
    Thread(target=_probe_log_writer, daemon=True, name="readiness-log").start()
except Exception:
    pass


def _log_probe(url, started, result):
    try:
        parsed = urlsplit(url)
        host = parsed.hostname or "unknown"
        if ":" in host:
            host = f"[{host}]"
        port = f":{parsed.port}" if parsed.port is not None else ""
        safe_url = f"{parsed.scheme}://{host}{port}{parsed.path}"
        safe_url = "".join(c for c in safe_url if c.isprintable())[:200]
        _PROBE_LOGS.put_nowait(
            f"[backend-readiness] at={datetime.now(timezone.utc).isoformat()} "
            f"url={safe_url} duration_s={time.monotonic() - started:.3f} "
            f"result={result}"
        )
    except Exception:
        pass


def _call(
    path: str,
    method: str = "GET",
    payload: Any = None,
    params: dict | None = None,
    timeout: int = REQUEST_TIMEOUT,
) -> tuple[Any, str | None]:
    probe_started = time.monotonic() if path == "/health" else None
    version = st.session_state.get("_data_version") if path != "/health" else None
    probe_result = "no response"
    try:
        response = requests.request(
            method,
            f"{API_URL}{path}",
            json=payload,
            params=params,
            timeout=timeout,
            **({"headers": {"X-Data-Version": version}} if version else {}),
        )
        probe_result = f"HTTP {response.status_code}"
        response.raise_for_status()
        if path == "/health" and response.status_code != 200:
            return None, f"Health HTTP {response.status_code}"
        return response.json(), None
    except requests.HTTPError as exc:
        probe_result = f"{probe_result}; exception={type(exc).__name__}"
        detail = ""
        try:
            detail = str(exc.response.json().get("detail", ""))
        except Exception:  # noqa: BLE001
            detail = ""
        if version and exc.response.status_code == 409 and detail == "snapshot_changed":
            st.info("Se han publicado datos nuevos. Recarga la página para verlos.")
            st.stop()
        return None, detail or f"HTTP {exc.response.status_code}"
    except requests.RequestException as exc:
        probe_result = f"{probe_result}; exception={type(exc).__name__}"
        return None, str(exc)
    finally:
        if probe_started is not None:
            _log_probe(f"{API_URL}{path}", probe_started, probe_result)


def get(path: str, params: dict | None = None):
    return _call(path, params=params)


def post(path: str, payload: Any = None, params: dict | None = None):
    return _call(path, method="POST", payload=payload, params=params)


class _UncachedResult(Exception):
    def __init__(self, data, error):
        super().__init__(error or "Respuesta vacía")
        self.data = data
        self.error = error


def cache_success(ttl: int):
    """Keep the existing (data, error) API, but never cache failed/empty results."""
    def decorate(func):
        @st.cache_data(ttl=ttl, show_spinner=False)
        @wraps(func)
        def cached(version, *args, **kwargs):
            data, error = func(*args, **kwargs)
            if error is not None or data is None or data == {} or data == []:
                raise _UncachedResult(data, error)
            return data, error

        @wraps(func)
        def load(*args, **kwargs):
            try:
                return cached(st.session_state.get("_data_version"), *args, **kwargs)
            except _UncachedResult as exc:
                return exc.data, exc.error

        load.clear = cached.clear
        return load
    return decorate


@cache_success(ttl=300)
def load_overview():
    return _call("/league/overview")


@cache_success(ttl=600)
def load_seasons():
    return _call("/seasons")


@cache_success(ttl=600)
def load_teams():
    return _call("/teams")


@cache_success(ttl=3600)
def _elo_history(equipo: str):
    data, error = _call(f"/teams/{equipo}/elo-history")
    if error or not data:
        return None, error or "sin datos"
    return data.get("historial") or [], None


def load_elo_history(equipo: str) -> pd.DataFrame:
    """Serie histórica de Elo pre-partido del equipo (vía API; vacía si no disponible)."""
    historial, _ = _elo_history(equipo)
    return pd.DataFrame(historial or [], columns=["fecha", "elo"])


@cache_success(ttl=180)
def load_standings(temporada: str | None = None):
    return _call("/standings", params={"temporada": temporada} if temporada else None)


@cache_success(ttl=180)
def load_evolution(temporada: str | None = None):
    return _call(
        "/standings/evolution", params={"temporada": temporada} if temporada else None
    )


@cache_success(ttl=180)
def load_team(equipo: str, temporada: str | None = None, ultimos: int = 12):
    params: dict[str, Any] = {"ultimos": ultimos}
    if temporada:
        params["temporada"] = temporada
    return _call(f"/teams/{equipo}/profile", params=params)


@cache_success(ttl=600)
def load_h2h(local: str, visitante: str):
    return _call(f"/h2h/{local}/{visitante}")


@cache_success(ttl=3600)
def load_model_info():
    return _call("/model/info")


@cache_success(ttl=3600)
def load_goals_model_info():
    return _call("/model/goals/info")


@cache_success(ttl=120)
def load_jornada():
    return _call("/next-matches/summary", method="POST")


@cache_success(ttl=120)
def load_history():
    return _call("/history")


@cache_success(ttl=120)
def load_goles():
    return _call("/next-matches/goals", method="POST")


@cache_success(ttl=300)
def load_simulacion():
    return _call("/simulation/season", timeout=240)


def load_health(timeout: float = 15):
    # Always probe live health. A previous successful probe is not readiness now.
    return _call("/health", timeout=timeout)


def wake_backend_in_browser():
    # A simple no-cors GET can wake the public service without reading its response.
    parsed = urlsplit(API_URL)
    host = parsed.hostname or ""
    if host in {"localhost", "127.0.0.1", "::1"}:
        return
    if ":" in host:
        host = f"[{host}]"
    port = f":{parsed.port}" if parsed.port is not None else ""
    health_url = json.dumps(
        f"{parsed.scheme}://{host}{port}{parsed.path.rstrip('/')}/health"
    ).replace("<", "\\u003c")
    st.html("""<style>
    [data-testid="stElementContainer"]:has(iframe[srcdoc*="laliga-backend-wake"]) {
        display: none;
    }
    </style>""")
    components.html(
        f"""<script>/* laliga-backend-wake */
        fetch({health_url}, {{
            mode: "no-cors",
            credentials: "omit",
            cache: "no-store",
            referrerPolicy: "no-referrer"
        }}).catch(() => {{}});
        </script>""",
        height=0,
        scrolling=False,
        tab_index=-1,
    )


def wait_for_backend(max_wait: float = 240, delay: float = 5):
    """Wait through cold starts, even when the platform returns fast HTTP 503s."""
    if max_wait <= 0 or delay <= 0:
        raise ValueError("max_wait and delay must be positive")
    deadline = time.monotonic() + max_wait
    error = None
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        health, error = load_health(timeout=min(15, remaining))
        if error is None and health:
            return health, None
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        time.sleep(min(delay, remaining))
    error = error or "Los datos se están cargando, prueba en unos segundos."
    _log_probe(f"{API_URL}/health", deadline - max_wait, "wait_exhausted; last_health_error=see_previous_probe")
    return None, error


def clear_cache() -> None:
    for loader in (
        load_overview,
        load_seasons,
        load_teams,
        load_standings,
        load_evolution,
        load_team,
        load_h2h,
        load_model_info,
        load_goals_model_info,
        load_jornada,
        load_history,
        load_goles,
    ):
        loader.clear()


_retry_count = 0


def error_banner(message: str | None = None) -> None:
    """Aviso de error con botón de reintento (limpia caché y recarga)."""
    global _retry_count
    _error_banner(message)
    _retry_count += 1
    if st.button(
        "Reintentar",
        icon=":material/refresh:",
        key=f"error_retry_{_retry_count}",
    ):
        clear_cache()
        st.rerun()


def footer() -> None:
    """Pie de marca con la fecha de corte de los datos."""
    overview, _ = load_overview()
    fecha = short_date((overview or {}).get("kpis", {}).get("fecha_fin"))
    st.html(
        '<div class="lali-footer"><span><b>LaLiga Analytics</b></span>'
        f"<span>Datos hasta el {fecha}</span></div>"
    )


def analyze_match(local: str, visitante: str, fecha: str):
    return _call(
        "/next-matches/analyze",
        method="POST",
        payload={"local": local, "visitante": visitante, "fecha": fecha},
    )


def bets_match(local: str, visitante: str, fecha: str):
    return _call(
        "/next-matches/bets",
        method="POST",
        payload={"local": local, "visitante": visitante, "fecha": fecha},
    )


def chat_agent(messages: list[dict]):
    return _call("/chat", method="POST", payload={"messages": messages})
