"""LaLiga Intelligence — frontend multipágina de Streamlit.

Este archivo es solo el punto de entrada: configura la página, inyecta los
estilos, construye la navegación lateral y delega en las páginas de
`frontend/app_pages/`. Toda la lógica de datos vive en la API FastAPI.
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from common import LOADING_HTML, clear_cache, inject_css, wait_for_backend, wake_backend_in_browser  # noqa: E402

st.set_page_config(
    page_title="LaLiga Intelligence",
    page_icon=":material/sports_soccer:",
    layout="wide",
    initial_sidebar_state="auto",
)

inject_css()


def page(name: str) -> str:
    return str(ROOT / "app_pages" / name)


pages = {
    "Liga": [
        st.Page(
            page("liga.py"),
            title="Panel de liga",
            icon=":material/insights:",
            default=True,
        ),
        st.Page(
            page("clasificacion.py"),
            title="Clasificación",
            icon=":material/leaderboard:",
        ),
        st.Page(page("equipos.py"), title="Equipos", icon=":material/shield:"),
    ],
    "Partidos": [
        st.Page(page("jornada.py"), title="Jornada", icon=":material/calendar_month:"),
        st.Page(page("partido.py"), title="Centro de partido", icon=":material/stadium:"),
        st.Page(page("goles.py"), title="Goles", icon=":material/sports_score:"),
        st.Page(page("historial.py"), title="Historial", icon=":material/history:"),
    ],
    "Inteligencia": [
        st.Page(page("simulador.py"), title="Simulador", icon=":material/casino:"),
        st.Page(page("modelo.py"), title="Modelo", icon=":material/memory:"),
        st.Page(page("chat.py"), title="Analista IA", icon=":material/forum:"),
    ],
}

navigation = st.navigation(pages, position="sidebar", expanded=True)

loading = st.empty()
loading.html(LOADING_HTML)
wake_backend_in_browser()
health, health_error = wait_for_backend()
loading.empty()

with st.sidebar:
    st.html(
        """
        <div class="lali-brand">
          <div class="mark">⚽</div>
          <div class="name">LaLiga <span>Intelligence</span></div>
        </div>
        """
    )

    ok = bool(health)
    dot = "lali-dot-ok" if ok else "lali-dot-off"
    label = "Servicio conectado" if ok else "Servicio sin conexión"
    st.html(
        f'<div class="lali-status"><i class="{dot}"></i>{label}</div>'
    )

    st.button(
        "Actualizar datos",
        width="stretch",
        icon=":material/refresh:",
        key="refresh_data",
        on_click=clear_cache,
    )

    st.caption("Modelos 1X2 y goles")

if not ok:
    st.info("El servicio está arrancando o no está disponible. Inténtalo de nuevo en unos segundos.")
    st.button("Reintentar conexión", icon=":material/refresh:")
    st.stop()

navigation.run()

