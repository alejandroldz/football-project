"""LaLiga Analytics — frontend multipágina de Streamlit.

Punto de entrada: configura la página, inyecta los estilos, muestra el
skeleton mientras despierta el backend y delega en la navegación superior de
`frontend/nav.py`. Toda la lógica de datos vive en la API FastAPI.
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from common import LOADING_HTML, inject_css, wait_for_backend, wake_backend_in_browser  # noqa: E402
from nav import navigation  # noqa: E402

nav = navigation()

st.set_page_config(
    page_title=f"{nav.title} · LaLiga Analytics",
    page_icon=str(ROOT / "static" / "logo.png"),
    layout="wide",
    initial_sidebar_state="collapsed",
)

inject_css()

loading = st.empty()
loading.html(LOADING_HTML)
wake_backend_in_browser()
health, health_error = wait_for_backend()
loading.empty()

ok = bool(health)
st.session_state["_health_ok"] = ok

if not ok:
    st.info("El servicio está arrancando o no está disponible. Inténtalo de nuevo en unos segundos.")
    st.button("Reintentar conexión", icon=":material/refresh:")
    st.stop()

version = health.get("version")
if version != st.session_state.get("_data_version"):
    st.session_state.pop("analysis", None)
    st.session_state.pop("bets", None)
st.session_state["_data_version"] = version
nav.run()
