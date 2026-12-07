"""Navegación de la app: páginas y st.navigation en la barra superior."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent


def _page(name: str) -> str:
    return str(ROOT / "app_pages" / name)


PAGES = {
    "Liga": [
        st.Page(
            _page("liga.py"),
            title="Panel de liga",
            icon=":material/insights:",
            default=True,
        ),
        st.Page(
            _page("clasificacion.py"),
            title="Clasificación",
            icon=":material/leaderboard:",
        ),
        st.Page(_page("equipos.py"), title="Equipos", icon=":material/shield:"),
    ],
    "Partidos": [
        st.Page(
            _page("jornada.py"),
            title="Próximos partidos",
            icon=":material/calendar_month:",
            url_path="partidos",
        ),
        st.Page(_page("partido.py"), title="Centro de partido", icon=":material/stadium:"),
        st.Page(_page("goles.py"), title="Goles", icon=":material/sports_score:"),
        st.Page(_page("historial.py"), title="Historial", icon=":material/history:"),
        st.Page(_page("simulador.py"), title="Simulador", icon=":material/casino:"),
    ],
    "Inteligencia": [
        st.Page(_page("modelo.py"), title="Modelo", icon=":material/memory:"),
        st.Page(_page("chat.py"), title="Analista IA", icon=":material/forum:"),
    ],
}


def navigation() -> st.navigation:
    return st.navigation(PAGES, position="top")
