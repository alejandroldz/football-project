"""Utilidades compartidas del frontend de LaLiga Intelligence.

Incluye el cliente de la API, formateo, componentes HTML con estilo propio y
constructores de gráficos ECharts. Las páginas de `app_pages/` importan de aquí.
"""

from __future__ import annotations

import html
import json
import os
import time
from queue import Queue
from threading import Thread
from urllib.parse import urlsplit
from functools import wraps
from datetime import datetime, timezone
from typing import Any, Iterable, Sequence

import pandas as pd
import requests
import streamlit as st
import streamlit.components.v1 as components

# ---------------------------------------------------------------------------
# Configuración y paleta
# ---------------------------------------------------------------------------

API_URL = os.getenv("API_URL", "http://localhost:8000").rstrip("/")
REQUEST_TIMEOUT = 120

PRIMARY = "#a3d99e"
PRIMARY_SOFT = "#7ee2a8"
BLUE = "#63b3ed"
ORANGE = "#f6ad55"
RED = "#fc8181"
VIOLET = "#b794f4"
TEAL = "#4fd1c5"
YELLOW = "#f6e05e"
TEXT = "#f3faf4"
MUTED = "#94a89a"
GRID = "rgba(163, 217, 158, 0.10)"
SURFACE = "#0d1611"

PALETTE = [PRIMARY, BLUE, ORANGE, RED, VIOLET, TEAL, YELLOW]

RESULT_COLORS = {"V": PRIMARY, "E": ORANGE, "D": RED}
RESULT_LABELS = {"V": "Victoria", "E": "Empate", "D": "Derrota"}
OUTCOME_COLORS = {"H": PRIMARY, "D": ORANGE, "A": BLUE}
OUTCOME_LABELS = {"H": "Local", "D": "Empate", "A": "Visitante"}

TEAM_NAMES = {
    "alaves": "Alavés",
    "almeria": "Almería",
    "athletic bilbao": "Athletic Club",
    "atletico madrid": "Atlético de Madrid",
    "barcelona": "FC Barcelona",
    "cadiz": "Cádiz",
    "celta": "Celta de Vigo",
    "cordoba": "Córdoba",
    "deportivo la coruna": "Deportivo de La Coruña",
    "eibar": "Eibar",
    "elche": "Elche",
    "espanyol": "Espanyol",
    "getafe": "Getafe",
    "girona": "Girona",
    "granada": "Granada",
    "huesca": "Huesca",
    "las palmas": "Las Palmas",
    "leganes": "Leganés",
    "levante": "Levante",
    "malaga": "Málaga",
    "mallorca": "Mallorca",
    "osasuna": "Osasuna",
    "oviedo": "Real Oviedo",
    "racing santander": "Racing de Santander",
    "rayo vallecano": "Rayo Vallecano",
    "real betis": "Real Betis",
    "real madrid": "Real Madrid",
    "real sociedad": "Real Sociedad",
    "sevilla": "Sevilla",
    "sporting gijon": "Sporting de Gijón",
    "valencia": "Valencia",
    "valladolid": "Real Valladolid",
    "villarreal": "Villarreal",
}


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
    probe_result = "no response"
    try:
        response = requests.request(
            method,
            f"{API_URL}{path}",
            json=payload,
            params=params,
            timeout=timeout,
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


LOADING_HTML = """
<style>
.lali-loading {padding:clamp(30px,7vw,78px) 20px; margin:24px auto;
 max-width:680px; text-align:center; color:#f3faf4; background:#0d1611;
 border:1px solid rgba(163,217,158,.16); border-radius:24px;}
.lali-loading-ring {width:44px; height:44px; margin:0 auto 22px;
 border:3px solid rgba(163,217,158,.16); border-top-color:#a3d99e;
 border-radius:50%; animation:lali-loading-spin 1s linear infinite;}
.lali-loading h2 {font-size:clamp(24px,5vw,32px); margin:0 0 12px; padding:0;}
.lali-loading p {color:#94a89a; font-size:15px; line-height:1.6; margin:0;}
@keyframes lali-loading-spin {to {transform:rotate(360deg);}}
@media (prefers-reduced-motion:reduce) {
 .lali-loading-ring {animation-duration:3s;}}
</style>
<div class="lali-loading" role="status" aria-live="polite">
 <div class="lali-loading-ring" aria-hidden="true"></div>
 <h2>Cargando…</h2>
 <p>Estamos conectando con el servidor.<br>El primer arranque puede tardar un poco.</p>
</div>
"""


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
        def cached(*args, **kwargs):
            data, error = func(*args, **kwargs)
            if error is not None or data is None or data == {} or data == []:
                raise _UncachedResult(data, error)
            return data, error

        @wraps(func)
        def load(*args, **kwargs):
            try:
                return cached(*args, **kwargs)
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


@cache_success(ttl=1800)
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
    error = error or "El backend todavía no está listo."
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


# ---------------------------------------------------------------------------
# Formato
# ---------------------------------------------------------------------------


def team(name: str | None) -> str:
    key = str(name or "").strip().lower()
    return TEAM_NAMES.get(key, " ".join(part.capitalize() for part in key.split()))


def initials(name: str | None) -> str:
    words = str(name or "").split()
    if len(words) >= 2:
        return (words[0][0] + words[1][0]).upper()
    return str(name or "?")[:2].upper()


def short_date(value: str | None) -> str:
    if not value:
        return "—"
    try:
        date = datetime.strptime(str(value)[:10], "%Y-%m-%d")
    except ValueError:
        return str(value)
    months = [
        "ene", "feb", "mar", "abr", "may", "jun",
        "jul", "ago", "sep", "oct", "nov", "dic",
    ]
    return f"{date.day} {months[date.month - 1]} {date.year}"


def weekday(value: str | None) -> str:
    if not value:
        return ""
    try:
        date = datetime.strptime(str(value)[:10], "%Y-%m-%d")
    except ValueError:
        return ""
    return ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"][date.weekday()]


def pct(value: float | None, digits: int = 0) -> str:
    if value is None:
        return "—"
    return f"{value:.{digits}f}%"


def num(value: float | None, digits: int = 2, suffix: str = "") -> str:
    if value is None:
        return "—"
    return f"{value:.{digits}f}{suffix}"


def signed(value: float | None, digits: int = 0) -> str:
    if value is None:
        return "—"
    return f"{value:+.{digits}f}"


def form_text(forma: Iterable[str] | None) -> str:
    return " ".join(forma or [])


def thousands(value: int | float | None) -> str:
    if value is None:
        return "—"
    return f"{int(value):,}".replace(",", ".")


def best_probability(item: dict | None) -> float:
    if not item:
        return 0.0
    return max(
        float(item.get("prob_local") or 0),
        float(item.get("prob_empate") or 0),
        float(item.get("prob_visitante") or 0),
    )


# ---------------------------------------------------------------------------
# Estilos
# ---------------------------------------------------------------------------

CSS = """
<style>
.lali-hero {
  position: relative;
  border-radius: 26px;
  padding: 2.1rem 2.4rem 2.2rem;
  overflow: hidden;
  background:
    radial-gradient(120% 140% at 0% 0%, rgba(163,217,158,0.20) 0%, rgba(163,217,158,0) 55%),
    radial-gradient(90% 120% at 100% 0%, rgba(99,179,237,0.16) 0%, rgba(99,179,237,0) 60%),
    linear-gradient(135deg, #0a1410 0%, #0d1b13 55%, #081009 100%);
  border: 1px solid rgba(163,217,158,0.18);
  box-shadow: 0 30px 60px -34px rgba(0,0,0,0.95), inset 0 1px 0 rgba(255,255,255,0.05);
}
.lali-hero::before {
  content: "";
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(163,217,158,0.05) 1px, transparent 1px),
    linear-gradient(90deg, rgba(163,217,158,0.05) 1px, transparent 1px);
  background-size: 46px 46px;
  -webkit-mask-image: radial-gradient(circle at 78% 18%, black, transparent 72%);
  mask-image: radial-gradient(circle at 78% 18%, black, transparent 72%);
  pointer-events: none;
}
.lali-hero::after {
  content: "";
  position: absolute;
  width: 340px;
  height: 340px;
  right: -90px;
  top: -150px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(163,217,158,0.30), transparent 70%);
  filter: blur(8px);
  pointer-events: none;
}
.lali-eyebrow {
  position: relative;
  font-size: 0.7rem;
  letter-spacing: 0.22em;
  text-transform: uppercase;
  color: #9fd4a2;
  font-weight: 700;
  margin-bottom: 0.55rem;
}
.lali-hero h1 {
  position: relative;
  font-size: 2.4rem;
  line-height: 1.04;
  font-weight: 800;
  color: #f3faf4;
  margin: 0 0 0.65rem;
  letter-spacing: -0.025em;
}
.lali-hero h1 .accent {
  background: linear-gradient(92deg, #e7ffe4, #7ee2a8 55%, #a3d99e);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}
.lali-hero p {
  position: relative;
  color: #b9c9bd;
  font-size: 0.98rem;
  max-width: 62ch;
  margin: 0 0 1.15rem;
  line-height: 1.55;
}
.lali-chips { position: relative; display: flex; gap: 0.55rem; flex-wrap: wrap; }
.lali-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  padding: 0.42rem 0.8rem;
  border-radius: 999px;
  background: rgba(163,217,158,0.08);
  border: 1px solid rgba(163,217,158,0.22);
  color: #d8efda;
  font-size: 0.8rem;
  font-weight: 600;
}
.lali-chip b { color: #ffffff; font-weight: 800; }
.lali-chip .dot {
  width: 7px; height: 7px; border-radius: 50%;
  background: #a3d99e; box-shadow: 0 0 10px #a3d99e;
}
.lali-section {
  display: flex; align-items: baseline; justify-content: space-between;
  gap: 1rem; margin: 0.4rem 0 0.2rem;
}
.lali-section h3 { margin: 0; font-size: 1.12rem; font-weight: 800; color: #f3faf4; }
.lali-section span { color: #94a89a; font-size: 0.82rem; }
.lali-crest {
  display: inline-flex; align-items: center; justify-content: center;
  border-radius: 16px; font-weight: 800; letter-spacing: 0.02em;
  background: linear-gradient(150deg, rgba(163,217,158,0.22), rgba(163,217,158,0.04));
  border: 1px solid rgba(163,217,158,0.28);
  color: #eaffea;
  box-shadow: inset 0 1px 0 rgba(255,255,255,0.10), 0 10px 24px -16px rgba(163,217,158,0.7);
}
.lali-match {
  border: 1px solid rgba(163,217,158,0.14);
  border-radius: 18px;
  padding: 1rem 1.1rem;
  background: linear-gradient(160deg, rgba(18,35,26,0.85), rgba(8,16,11,0.92));
  box-shadow: inset 0 1px 0 rgba(255,255,255,0.035);
}
.lali-prob { display: grid; gap: 0.4rem; margin-top: 0.6rem; }
.lali-prob-row {
  display: grid; grid-template-columns: 1.4rem 1fr 3.1rem;
  align-items: center; gap: 0.55rem;
  font-size: 0.78rem; color: #b9c9bd;
}
.lali-prob-row b { text-align: right; color: #f3faf4; font-weight: 800; }
.lali-track {
  height: 8px; border-radius: 999px; overflow: hidden;
  background: rgba(255,255,255,0.06);
}
.lali-track i { display: block; height: 100%; border-radius: 999px; }
.lali-form { display: inline-flex; gap: 0.28rem; }
.lali-form span {
  width: 20px; height: 20px; border-radius: 7px;
  display: inline-flex; align-items: center; justify-content: center;
  font-size: 0.66rem; font-weight: 800; color: #06120a;
}
.lali-kv { display: grid; gap: 0.35rem; margin-top: 0.7rem; }
.lali-kv div {
  display: flex; justify-content: space-between; gap: 1rem;
  font-size: 0.82rem; color: #a9bbaf;
  border-bottom: 1px dashed rgba(163,217,158,0.10);
  padding-bottom: 0.3rem;
}
.lali-kv b { color: #f3faf4; font-weight: 700; }
.lali-badge {
  display: inline-flex; align-items: center; gap: 0.35rem;
  padding: 0.28rem 0.62rem; border-radius: 999px;
  font-size: 0.72rem; font-weight: 800; letter-spacing: 0.02em;
}
.lali-score {
  font-size: 1.5rem; font-weight: 800; color: #f3faf4; letter-spacing: 0.02em;
}
.lali-muted { color: #94a89a; }
.lali-strong { color: #f3faf4; font-weight: 800; }
.lali-brand { display: flex; align-items: center; gap: 0.65rem; margin: 0 0 1rem; }
.lali-brand .mark {
  width: 40px; height: 40px; border-radius: 13px;
  background: linear-gradient(145deg, #c6f2c1, #7ee2a8);
  color: #071409; display: grid; place-items: center;
  font-weight: 800; font-size: 18px;
  box-shadow: 0 12px 28px -14px rgba(163,217,158,0.85);
}
.lali-brand .name { font-weight: 800; font-size: 15px; line-height: 1.05; color: #f3faf4; }
.lali-brand .name span { color: #a3d99e; display: block; }
.lali-status {
  display: flex; align-items: center; gap: 0.5rem;
  padding: 0.5rem 0.7rem; border-radius: 12px;
  border: 1px solid rgba(163,217,158,0.18);
  background: rgba(13,22,17,0.7);
  font-size: 0.78rem; font-weight: 600; color: #b9c9bd;
  margin-bottom: 0.6rem;
}
.lali-status i { width: 8px; height: 8px; border-radius: 50%; flex: 0 0 auto; }
.lali-dot-ok { background: #a3d99e; box-shadow: 0 0 10px #a3d99e; }
.lali-dot-off { background: #fc8181; box-shadow: 0 0 10px #fc8181; }
/* Keep the desktop layout, but let narrow cards and headings wrap. */
.lali-crest { flex-shrink: 0; }
.lali-match-team { min-width: 0; flex: 1; }
.lali-match-team .lali-strong { overflow-wrap: anywhere; }
@media (max-width: 640px) {
  .lali-hero { padding: 1.4rem 1.2rem; border-radius: 20px; }
  .lali-hero h1 { font-size: clamp(1.65rem, 7.2vw, 2.4rem); overflow-wrap: anywhere; }
  .lali-section { flex-direction: column; align-items: flex-start; gap: .25rem; }
  .lali-section h3, .lali-section span { overflow-wrap: anywhere; }
  .lali-chip { max-width: 100%; flex-wrap: wrap; }
  .lali-match-header { display: grid !important; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); }
  .lali-match-date { grid-column: 1 / -1; grid-row: 1; }
  .lali-kv div { flex-wrap: wrap; gap: .3rem; }
}
</style>
"""


def inject_css() -> None:
    st.html(CSS)


# ---------------------------------------------------------------------------
# Componentes HTML
# ---------------------------------------------------------------------------


def _chips(items: Sequence[tuple[str, str]]) -> str:
    return "".join(
        f'<span class="lali-chip">{html.escape(label)} <b>{html.escape(str(value))}</b></span>'
        for label, value in items
    )


def hero(
    eyebrow: str,
    title: str,
    accent: str,
    subtitle: str,
    chips: Sequence[tuple[str, str]] = (),
    live: bool = False,
) -> None:
    """Cabecera grande con degradado, rejilla y chips de datos."""
    live_chip = (
        '<span class="lali-chip"><span class="dot"></span> Datos en vivo</span>'
        if live
        else ""
    )
    st.html(
        f"""
        <div class="lali-hero">
          <div class="lali-eyebrow">{html.escape(eyebrow)}</div>
          <h1>{html.escape(title)} <span class="accent">{html.escape(accent)}</span></h1>
          <p>{html.escape(subtitle)}</p>
          <div class="lali-chips">{live_chip}{_chips(chips)}</div>
        </div>
        """
    )


def section(title: str, caption: str = "") -> None:
    st.html(
        f'<div class="lali-section"><h3>{html.escape(title)}</h3>'
        f"<span>{html.escape(caption)}</span></div>"
    )


def crest(name: str | None, size: int = 46) -> str:
    return (
        f'<span class="lali-crest" style="width:{size}px;height:{size}px;'
        f'font-size:{max(12, int(size * 0.34))}px;">{html.escape(initials(name))}</span>'
    )


def form_pills(forma: Iterable[str] | None) -> str:
    items = []
    for result in list(forma or [])[-5:]:
        color = RESULT_COLORS.get(result, "#94a89a")
        items.append(f'<span style="background:{color};">{html.escape(result)}</span>')
    return f'<span class="lali-form">{"".join(items)}</span>'


def prob_bars(
    local: float | None,
    empate: float | None,
    visitante: float | None,
    labels: tuple[str, str, str] = ("1", "X", "2"),
) -> str:
    rows = []
    for label, value, color in (
        (labels[0], local, PRIMARY),
        (labels[1], empate, ORANGE),
        (labels[2], visitante, BLUE),
    ):
        share = max(0.0, min(100.0, float(value or 0) * 100))
        rows.append(
            f'<div class="lali-prob-row"><span>{html.escape(label)}</span>'
            f'<div class="lali-track"><i style="width:{share:.1f}%;'
            f'background:linear-gradient(90deg,{color}cc,{color});"></i></div>'
            f"<b>{share:.0f}%</b></div>"
        )
    return f'<div class="lali-prob">{"".join(rows)}</div>'


def kv_list(items: Sequence[tuple[str, str]]) -> str:
    rows = "".join(
        f"<div><span>{html.escape(label)}</span><b>{html.escape(str(value))}</b></div>"
        for label, value in items
    )
    return f'<div class="lali-kv">{rows}</div>'



def goals_detail_html(item: dict) -> str:
    """Detalle visual de la predicción de goles guardada en el historial."""
    detalle = item.get("goles_detalle") or {}
    nombre_local = team(item["local"])
    nombre_visitante = team(item["visitante"])

    def barra(label: str, mas: float) -> str:
        mas = max(0.0, min(1.0, float(mas)))
        return (
            '<div style="margin:.35rem 0;">'
            '<div style="display:flex;justify-content:space-between;font-size:.74rem;color:#94a89a;">'
            f'<span>Menos <b style="color:#f3faf4;">{pct((1 - mas) * 100)}</b></span>'
            f"<span>{html.escape(label)}</span>"
            f'<span>Más <b style="color:#f3faf4;">{pct(mas * 100)}</b></span></div>'
            '<div style="display:flex;height:8px;border-radius:999px;overflow:hidden;background:rgba(255,255,255,.06);">'
            f'<i style="display:block;height:100%;width:{(1 - mas) * 100:.1f}%;background:{BLUE};"></i>'
            f'<i style="display:block;height:100%;width:{mas * 100:.1f}%;background:{PRIMARY};"></i>'
            "</div></div>"
        )

    def grupo(titulo: str, datos: dict | None, prefijo: str) -> str:
        cuerpo = "".join(barra(f"{prefijo} {linea}", p) for linea, p in (datos or {}).items())
        return (
            f'<div style="font-size:.8rem;font-weight:700;color:#b9c9bd;margin:.5rem 0 .1rem;">{html.escape(titulo)}</div>'
            + cuerpo
        )

    esperados = ""
    gl, gv = item.get("goles_esperados_local"), item.get("goles_esperados_visitante")
    if gl is not None and gv is not None:
        esperados = (
            '<div style="font-size:.8rem;color:#94a89a;margin-bottom:.3rem;">Goles esperados: '
            f'<b style="color:#f3faf4;">{html.escape(nombre_local)} {gl:.2f} · '
            f"{html.escape(nombre_visitante)} {gv:.2f}</b></div>"
        )
    chips = "".join(
        '<span style="border:1px solid rgba(163,217,158,.25);border-radius:12px;padding:.25rem .7rem;'
        'margin:0 .4rem .4rem 0;display:inline-block;font-size:.8rem;color:#f3faf4;">'
        f"<b>{html.escape(m)}</b> "
        f'<span style="color:#94a89a;">{pct(p * 100, 1)}</span></span>'
        for m, p in (detalle.get("marcadores_probables") or {}).items()
    )
    real = ""
    if item.get("goles_local") is not None and item.get("goles_visitante") is not None:
        real = (
            '<div style="font-size:.8rem;color:#94a89a;margin-top:.4rem;">Resultado real: '
            f'<b style="color:#f3faf4;">{int(item["goles_local"])}-{int(item["goles_visitante"])}</b></div>'
        )
    return (
        '<div style="padding:.2rem .1rem;">'
        + esperados
        + grupo("Total de goles", detalle.get("total_mas"), "Total")
        + '<div style="display:grid;grid-template-columns:1fr 1fr;gap:0 1rem;">'
        + f"<div>{grupo('Goles de ' + nombre_local, detalle.get('local_mas'), 'Goles')}</div>"
        + f"<div>{grupo('Goles de ' + nombre_visitante, detalle.get('visitante_mas'), 'Goles')}</div>"
        + "</div>"
        + ('<div style="margin-top:.5rem;">' + chips + "</div>" if chips else "")
        + real
        + "</div>"
    )

def match_card(
    local: str,
    visitante: str,
    fecha: str | None,
    probs: tuple[float | None, float | None, float | None] | None = None,
    meta: Sequence[tuple[str, str]] = (),
    extra: str = "",
) -> str:
    """Tarjeta visual de un partido (equipos, fecha, probabilidades y metadatos)."""
    bars = prob_bars(*probs) if probs else ""
    details = kv_list(meta) if meta else ""
    return f"""
    <div class="lali-match">
      <div class="lali-match-header" style="display:flex;align-items:center;justify-content:space-between;gap:.6rem;">
        <div class="lali-match-team" style="display:flex;align-items:center;gap:.55rem;">
          {crest(local, 34)}
          <div style="line-height:1.1;">
            <div class="lali-strong" style="font-size:.95rem;">{html.escape(team(local))}</div>
            <div class="lali-muted" style="font-size:.72rem;">local</div>
          </div>
        </div>
        <div class="lali-match-date" style="text-align:center;color:#94a89a;font-size:.72rem;">
          {html.escape(weekday(fecha))}<br>
          <span class="lali-strong">{html.escape(short_date(fecha))}</span>
        </div>
        <div class="lali-match-team" style="display:flex;align-items:center;gap:.55rem;flex-direction:row-reverse;">
          {crest(visitante, 34)}
          <div style="line-height:1.1;text-align:right;">
            <div class="lali-strong" style="font-size:.95rem;">{html.escape(team(visitante))}</div>
            <div class="lali-muted" style="font-size:.72rem;">visitante</div>
          </div>
        </div>
      </div>
      {bars}
      {details}
      {extra}
    </div>
    """


def error_banner(message: str | None) -> None:
    st.error(
        "No se pudieron cargar los datos. Inténtalo de nuevo en unos segundos.",
        icon=":material/cloud_off:",
    )


# ---------------------------------------------------------------------------
# Constructores de gráficos (ECharts)
# ---------------------------------------------------------------------------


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
        "axisLabel": {"color": label_color, "fontSize": 11, "hideOverlap": True},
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
    alt: str = "",
) -> None:
    data = df[[label_col, value_col]].dropna().copy()
    option = _base(legend=False)
    option["grid"] = {"left": 8, "right": 42, "top": 12, "bottom": 8, "containLabel": True}
    option["xAxis"] = {"type": "value", **_axis(), "splitLine": {"show": False}}
    option["yAxis"] = {
        "type": "category",
        "inverse": True,
        **_axis(TEXT),
        "axisLabel": {"color": TEXT, "fontSize": 11},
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
                "position": "insideRight",
                "color": "#06120a",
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
            "itemStyle": {"borderColor": "#060b08", "borderWidth": 4},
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
                    "fontWeight": 800,
                    "fontFamily": "Inter",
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
    alt: str = "",
) -> None:
    option = _base(legend=len(ys) > 1)
    option["dataset"] = {"source": df}
    option["xAxis"] = {"type": "category", "boundaryGap": False, **_axis()}
    option["yAxis"] = {
        "type": "value",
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
                    "fontWeight": 800,
                    "color": TEXT,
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
                "borderColor": "#060b08",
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


def chart_evolution(series: list[dict], jornadas: int, height: int = 420) -> None:
    """Evolución de posiciones jornada a jornada (eje Y invertido)."""
    if not series:
        st.caption("Sin datos de evolución.")
        return
    option = {
        "backgroundColor": "transparent",
        "textStyle": {"color": TEXT, "fontFamily": "Inter"},
        "tooltip": {
            "trigger": "axis",
            "backgroundColor": "rgba(10,20,14,0.95)",
            "borderColor": "rgba(163,217,158,0.25)",
            "textStyle": {"color": TEXT},
        },
        "legend": {
            "type": "scroll",
            "top": 0,
            "textStyle": {"color": MUTED, "fontSize": 10},
            "icon": "roundRect",
            "itemWidth": 10,
            "itemHeight": 10,
        },
        "grid": {"left": 8, "right": 18, "top": 52, "bottom": 8, "containLabel": True},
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
            "max": max(len(series), 2),
            "name": "Posición",
            "nameTextStyle": {"color": MUTED, "fontSize": 11},
            **_axis(),
        },
        "series": [
            {
                "type": "line",
                "name": team(item["equipo"]),
                "data": item["posiciones"],
                "smooth": True,
                "showSymbol": False,
                "lineStyle": {"width": 2.4, "color": PALETTE[index % len(PALETTE)]},
                "itemStyle": {"color": PALETTE[index % len(PALETTE)]},
                "emphasis": {"focus": "series", "lineStyle": {"width": 4}},
            }
            for index, item in enumerate(series)
        ],
    }
    _render_chart(option, height=height, alt="Evolución de la posición de cada equipo por jornada")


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
                "borderColor": "#060b08",
                "borderWidth": 1,
            },
            "emphasis": {"focus": "series"},
        }
        for index, column in enumerate(columns)
    ]
    _render_chart(
        option, height=height, alt=alt or "Probabilidades 1X2 por partido"
    )


