"""Tokens de diseño de LaLiga Analytics.

Fuente única de color y tipografía para el frontend. Para volver al verde
anterior basta cambiar ACCENT de "#A3D99E" a "#a3d99e" (y su gemelo en
`.streamlit/config.toml`); todo lo demás se deriva de aquí.
"""

from __future__ import annotations

# --- Acento único -----------------------------------------------------------
ACCENT = "#A3D99E"  # lima broadcast; verde anterior: #a3d99e
ACCENT_2 = "#4ADE80"
ACCENT_INK = "#08130B"
ACCENT_SOFT = "rgba(163, 217, 158, 0.12)"
BORDER_ACCENT = "rgba(163, 217, 158, 0.22)"

# --- Superficies y texto -----------------------------------------------------
BG = "#070B08"
SURFACE = "#0D1510"
SURFACE_2 = "#121C16"
GLASS = "rgba(13, 21, 16, 0.55)"
BORDER_1 = "rgba(255, 255, 255, 0.07)"
TEXT_1 = "#F2F7F3"
TEXT_2 = "#A7B8AC"
TEXT_3 = "#6E7F73"

# --- Colores de apoyo --------------------------------------------------------
BLUE = "#63B3ED"
ORANGE = "#F6AD55"
RED = "#F87171"
VIOLET = "#B794F4"
TEAL = "#4FD1C5"
YELLOW = "#F6E05E"
GRAY = "#9AA4B2"

# --- Nombres heredados que usa el resto del código ---------------------------
PRIMARY = ACCENT
PRIMARY_SOFT = ACCENT_2
TEXT = TEXT_1
MUTED = TEXT_2
GRID = "rgba(163, 217, 158, 0.10)"

PALETTE = [ACCENT, BLUE, ORANGE, RED, VIOLET, TEAL, YELLOW]

# --- Semántica ---------------------------------------------------------------
# Forma reciente V/E/D
RESULT_COLORS = {"V": ACCENT, "E": ORANGE, "D": RED}
RESULT_LABELS = {"V": "Victoria", "E": "Empate", "D": "Derrota"}
# 1X2 en gráficos categóricos (donut, apiladas)
OUTCOME_COLORS = {"H": ACCENT, "D": ORANGE, "A": BLUE}
OUTCOME_LABELS = {"H": "Local", "D": "Empate", "A": "Visitante"}
# Por debajo de esta probabilidad el pronóstico se presenta como partido igualado
CLOSE_CALL = 0.40
# Zonas de la clasificación
ZONE_COLORS = {
    "champions": BLUE,
    "europa": ORANGE,
    "conference": VIOLET,
    "descenso": RED,
}

# --- Tinte por equipo (círculos con iniciales) -------------------------------
# Color representativo de cada club, precalculado (sin descargar escudos).
TEAM_TINT = {
    "alaves": "#4C8DDA",
    "almeria": "#E84040",
    "athletic bilbao": "#EE2523",
    "atletico madrid": "#E05252",
    "barcelona": "#C2318F",
    "cadiz": "#F6E05E",
    "celta": "#7DB9E8",
    "cordoba": "#57B26A",
    "deportivo la coruna": "#6F9FD8",
    "eibar": "#B04A5A",
    "elche": "#63C77B",
    "espanyol": "#5B9BD5",
    "getafe": "#5B8DD9",
    "girona": "#E05260",
    "granada": "#E05A5A",
    "huesca": "#C25E6E",
    "las palmas": "#F6D55C",
    "leganes": "#6EA8DE",
    "levante": "#4C7FB8",
    "malaga": "#6FB3E0",
    "mallorca": "#E0524A",
    "osasuna": "#E05252",
    "oviedo": "#7DA9E0",
    "racing santander": "#4CAF7D",
    "rayo vallecano": "#E86A6A",
    "real betis": "#4CAF6E",
    "real madrid": "#F2C94C",
    "real sociedad": "#5B9BD5",
    "sevilla": "#E05A5A",
    "sporting gijon": "#E05252",
    "valencia": "#F2994A",
    "valladolid": "#B794F4",
    "villarreal": "#F6E05E",
}
DEFAULT_TINT = ACCENT


def team_tint(name: str | None) -> str:
    """Color asociado a un equipo (o el acento si no se conoce)."""
    return TEAM_TINT.get(str(name or "").strip().lower(), DEFAULT_TINT)


# --- Movimiento ----------------------------------------------------------------
EASE_OUT = "cubic-bezier(.22, 1, .36, 1)"
EASE_IO = "cubic-bezier(.65, 0, .35, 1)"
D_FAST = "160ms"
D_MED = "420ms"
D_SLOW = "900ms"
STAGGER = "55ms"
