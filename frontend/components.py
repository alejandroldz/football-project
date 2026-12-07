"""Componentes visuales del frontend de LaLiga Analytics.

Componentes HTML (hero, tarjetas, barras, KPIs, skeleton de carga), ayudas de
formato y la regla anti-rerun de animaciones. Las páginas los importan a
través de `common.py`, que reexporta todo.
"""

from __future__ import annotations

import html
import time
from datetime import datetime
from pathlib import Path
from typing import Iterable, Sequence

import streamlit as st

from theme import (
    ACCENT,
    BLUE,
    GRAY,
    OUTCOME_COLORS,
    RED,
    RESULT_COLORS,
    TEXT_2,
    team_tint,
)

# ---------------------------------------------------------------------------
# Carga de estilos y skeleton
# ---------------------------------------------------------------------------

_CSS_PATH = Path(__file__).with_name("styles.css")
_CSS_CHUNK = 3000


def _css_blocks(css: str) -> list[str]:
    """Trocea el CSS en bloques de nivel superior equilibrados."""
    blocks = []
    depth = 0
    start = 0
    for i, ch in enumerate(css):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                blocks.append(css[start : i + 1])
                start = i + 1
    tail = css[start:]
    if tail.strip():
        blocks.append(tail)
    return [b for b in blocks if b.strip()]


def inject_css() -> None:
    """Inyecta el CSS global leído de styles.css, en bloques pequeños.

    st.html sanea el contenido con DOMPurify; un único <style> muy grande
    llega vacío, así que el CSS se inserta en varios bloques equilibrados.
    """
    chunk = ""
    for block in _css_blocks(_CSS_PATH.read_text(encoding="utf-8")):
        if len(chunk) + len(block) > _CSS_CHUNK and chunk:
            st.html(f"<style>{chunk}</style>")
            chunk = ""
        chunk += block + "\n"
    if chunk:
        st.html(f"<style>{chunk}</style>")


LOADING_HTML = """
<div class="lali-loading" role="status" aria-live="polite">
  <div class="lali-loading-card">
    <img class="mark-img" src="/app/static/logo.png" alt="LaLiga Analytics" />
    <div class="name">LaLiga <span>Analytics</span></div>
  </div>
  <div class="lali-skel"></div>
  <div class="lali-skel w60"></div>
  <div class="lali-skel w40"></div>
  <div class="lali-msgs">
    <p class="lali-msg">Cargando los datos…<br>Puede tardar unos segundos.</p>
    <p class="lali-msg">Ya casi está.<br>Gracias por la paciencia.</p>
    <p class="lali-msg">Casi listo. Estamos preparando los datos<br>y calentando los modelos.</p>
  </div>
</div>
"""


# ---------------------------------------------------------------------------
# Regla anti-rerun: animar solo la primera visita de cada página por sesión
# ---------------------------------------------------------------------------


def anim_cls(page: str) -> str:
    """Devuelve las clases de animación de entrada solo en la primera visita."""
    seen = st.session_state.setdefault("_seen", set())
    return "" if page in seen else "lali-in lali-anim"


def mark_seen(page: str) -> None:
    """Marca la página como ya vista; llamar al final de cada página."""
    st.session_state.setdefault("_seen", set()).add(page)


def stream_out(text: str) -> None:
    """Escribe texto con efecto máquina de escribir (respuestas IA nuevas)."""

    def gen():
        step = 14
        for i in range(0, len(text), step):
            yield text[i : i + step]
            time.sleep(0.014)

    st.write_stream(gen())


def page_skeleton():
    """Esqueleto con forma de contenido mientras carga la página; vaciar con .empty()."""
    ph = st.empty()
    ph.html(
        '<div class="lali-skel-page">'
        '<div class="lali-skel" style="height:110px;border-radius:18px;max-width:100%;"></div>'
        '<div class="lali-skel w60"></div>'
        '<div class="lali-skel w40"></div>'
        '<div class="lali-skel" style="height:220px;border-radius:18px;max-width:100%;"></div>'
        "</div>"
    )
    return ph


def _idx(i: int | None) -> str:
    if i is None:
        return ""
    return f' style="--i:{min(max(int(i), 0), 8)}"'


# ---------------------------------------------------------------------------
# Formato
# ---------------------------------------------------------------------------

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


def team(name: str | None) -> str:
    key = str(name or "").strip().lower()
    return TEAM_NAMES.get(key, " ".join(part.capitalize() for part in key.split()))


TEAM_CODES = {
    "alaves": "ALA",
    "almeria": "ALM",
    "athletic bilbao": "ATH",
    "atletico madrid": "ATM",
    "barcelona": "BAR",
    "cadiz": "CAD",
    "celta": "CEL",
    "cordoba": "COR",
    "deportivo la coruna": "DEP",
    "eibar": "EIB",
    "elche": "ELC",
    "espanyol": "ESP",
    "getafe": "GET",
    "girona": "GIR",
    "granada": "GRA",
    "huesca": "HUE",
    "las palmas": "LPA",
    "leganes": "LEG",
    "levante": "LEV",
    "malaga": "MLG",
    "mallorca": "MLL",
    "osasuna": "OSA",
    "oviedo": "OVI",
    "racing santander": "RAC",
    "rayo vallecano": "RAY",
    "real betis": "BET",
    "real madrid": "RMA",
    "real sociedad": "RSO",
    "sevilla": "SEV",
    "sporting gijon": "SPO",
    "valencia": "VAL",
    "valladolid": "VLL",
    "villarreal": "VIL",
}


def team_code(name: str | None) -> str:
    """Código de 3 letras para etiquetas compactas."""
    key = str(name or "").strip().lower()
    return TEAM_CODES.get(key, key[:3].upper() or "—")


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


def short_day(value: str | None) -> str:
    """'4 dic' sin año, para etiquetas compactas."""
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
    return f"{date.day} {months[date.month - 1]}"


def match_key_of(item: dict) -> str:
    """Identificador estable de partido (deep-linking y preselección)."""
    return f"{item['local']}|{item['visitante']}|{str(item['fecha'])[:10]}"


def match_pill(item: dict) -> str:
    """Etiqueta compacta del selector de partido: 'ALA · ESP · 4 dic'."""
    return (
        f"{team_code(item['local'])} · {team_code(item['visitante'])}"
        f" · {short_day(item['fecha'])}"
    )


def select_match(matches: Sequence[dict], key: str, preselect_key: str) -> dict:
    options = {match_key_of(item): item for item in matches}
    desktop_key, mobile_key = f"{key}_pills", f"{key}_select"
    selected = st.session_state.pop(preselect_key, None)
    if selected not in options:
        selected = st.session_state.get(key, st.query_params.get("partido"))
    if selected not in options:
        selected = next(iter(options))

    def select(widget_key):
        st.session_state[key] = st.session_state[widget_key]

    st.session_state[desktop_key] = selected
    st.session_state[mobile_key] = selected
    with st.container(key="lali-pills"):
        st.pills(
            "Partido", list(options), key=desktop_key, label_visibility="collapsed",
            format_func=lambda value: match_pill(options[value]),
            on_change=select, args=(desktop_key,),
        )
        st.selectbox(
            "Partido", list(options), index=None, key=mobile_key,
            format_func=lambda value: (
                f"{team(options[value]['local'])} – {team(options[value]['visitante'])}"
                f" · {short_day(options[value]['fecha'])}"
            ),
            on_change=select, args=(mobile_key,),
        )
    st.session_state[key] = selected
    return options[selected]


def rounded_1x2(local, empate, visitante) -> tuple[int, int, int]:
    values = [max(0.0, float(value or 0)) for value in (local, empate, visitante)]
    total = sum(values)
    if not total:
        return 0, 0, 0
    shares = [100 * value / total for value in values]
    whole = [int(share) for share in shares]
    order = sorted(range(3), key=lambda index: shares[index] - whole[index], reverse=True)
    for index in order[:100 - sum(whole)]:
        whole[index] += 1
    return whole[0], whole[1], whole[2]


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
# Estructura: topbar, cabecera de página, hero, secciones
# ---------------------------------------------------------------------------


def _chips(items: Sequence[tuple[str, str]]) -> str:
    return "".join(
        f'<span class="lali-chip">{html.escape(label)} <b>{html.escape(str(value))}</b></span>'
        for label, value in items
    )


def topbar(connected: bool | None = None) -> None:
    """Barra fina superior fija: marca a la izquierda, fondo con blur."""
    with st.container(key="lali-topbar"):
        st.html(
            """
            <div class="lali-topbar" style="border-bottom:none;padding-bottom:0;margin-bottom:0;">
              <a href="/" target="_self" class="lali-brand" style="text-decoration:none;">
                <img class="mark-img" src="/app/static/logo.png" alt="LaLiga Analytics" />
                <div class="name">LaLiga <span>Analytics</span></div>
              </a>
            </div>
            """
        )
        st.html('<div style="border-bottom:1px solid var(--border-1);margin:.2rem 0 .1rem;"></div>')


_MOBILE_NAV = [
    ("liga", "app_pages/liga.py", "Panel", ":material/insights:"),
    ("clasificacion", "app_pages/clasificacion.py", "Tabla", ":material/leaderboard:"),
    ("partidos", "app_pages/jornada.py", "Partidos", ":material/calendar_month:"),
    ("chat", "app_pages/chat.py", "Analista", ":material/forum:"),
]
_MOBILE_MORE = [
    ("partido", "Centro de partido", ":material/stadium:"),
    ("goles", "Goles", ":material/sports_score:"),
    ("historial", "Historial", ":material/history:"),
    ("equipos", "Equipos", ":material/shield:"),
    ("simulador", "Simulador", ":material/casino:"),
    ("modelo", "Modelo", ":material/memory:"),
]
_MOBILE_NAV_HREFS = [(slug, "" if slug == "liga" else slug) for slug, *_ in _MOBILE_NAV]


def mobile_nav(active: str) -> None:
    """Barra inferior fija (solo visible en móvil, vía CSS) con páginas clave."""
    with st.container(key="lali-mnav"):
        columns = st.columns(len(_MOBILE_NAV) + 1, gap="small")
        for col, (_slug, path, label, icon) in zip(columns, _MOBILE_NAV):
            with col:
                st.page_link(path, label=label, icon=icon)
        with columns[-1]:
            with st.popover("Más", icon=":material/more_horiz:", width="stretch"):
                for slug, label, icon in _MOBILE_MORE:
                    st.page_link(f"app_pages/{slug}.py", label=label, icon=icon)
    href = next((h for slug, h in _MOBILE_NAV_HREFS if slug == active), None)
    if href is None and any(slug == active for slug, *_ in _MOBILE_MORE):
        st.html(
            "<style>.st-key-lali-mnav [data-testid='stPopoverButton']{color:var(--accent)!important;}"
            ".st-key-lali-mnav [data-testid='stPopoverButton'] svg{fill:var(--accent)!important;}</style>"
        )
    if href is not None:
        st.html(
            f"<style>.st-key-lali-mnav a[href='{href}']{{color:var(--accent)!important;}}"
            f".st-key-lali-mnav a[href='{href}'] svg{{fill:var(--accent)!important;}}</style>"
        )


def page_header(
    eyebrow: str,
    title: str,
    accent: str = "",
    caption: str = "",
    chips: Sequence[tuple[str, str]] = (),
    anim: str = "",
) -> None:
    """Cabecera compacta común (sustituye al hero gigante en páginas de datos)."""
    acc = f' <span class="accent">{html.escape(accent)}</span>' if accent else ""
    cap = f"<p>{html.escape(caption)}</p>" if caption else ""
    chips_html = f'<div class="lali-chips">{_chips(chips)}</div>' if chips else ""
    st.html(
        f"""
        <div class="lali-pagehead {anim}">
          <div class="lali-micro">{html.escape(eyebrow)}</div>
          <h1>{html.escape(title)}{acc}</h1>
          {cap}
          {chips_html}
        </div>
        """
    )


def hero(
    eyebrow: str,
    title: str,
    accent: str,
    subtitle: str,
    chips: Sequence[tuple[str, str]] = (),
    live: bool = False,
    anim: str = "",
) -> None:
    """Cabecera grande con degradado, rejilla y chips de datos."""
    live_chip = (
        '<span class="lali-chip"><span class="dot"></span> Datos en vivo</span>'
        if live
        else ""
    )
    st.html(
        f"""
        <div class="lali-hero {anim}">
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


# ---------------------------------------------------------------------------
# Piezas: escudos, forma, barras, KPIs, tarjetas
# ---------------------------------------------------------------------------


_CREST_DIR = Path(__file__).with_name("static") / "crests"
_crest_cache: dict[str, str] = {}


def _crest_url(name: str | None) -> str:
    """URL estática del escudo (webp 96px); '' si el equipo no tiene archivo."""
    key = str(name or "").strip().lower()
    if key not in _crest_cache:
        _crest_cache[key] = (
            f"/app/static/crests/{key}.webp"
            if (_CREST_DIR / f"{key}.webp").exists()
            else ""
        )
    return _crest_cache[key]


def crest(name: str | None, size: int = 46) -> str:
    tint = team_tint(name)
    base = (
        f'<span class="lali-crest" style="width:{size}px;height:{size}px;'
        f"font-size:{max(11, int(size * 0.32))}px;"
        f"background:linear-gradient(150deg,{tint}40,{tint}12);"
        f"border:1px solid {tint}59;"
        f'color:{tint};">'
    )
    url = _crest_url(name)
    if not url:
        return base + html.escape(initials(name)) + "</span>"
    # Con escudo no se muestran iniciales; solo si la imagen falla (onerror).
    ini = html.escape(initials(name))
    return (
        base
        + f'<img src="{url}" alt="{html.escape(str(name or ""))}" '
        f'style="position:absolute;inset:0;margin:auto;width:82%;height:82%;object-fit:contain;" '
        f"onerror=\"this.replaceWith(document.createTextNode('{ini}'))\"/></span>"
    )


def crest_bg(
    name: str | None, size: int = 340, side: str = "right", hover: bool = False, half: bool = False
) -> str:
    """Escudo gigante de fondo, animado y apenas visible (marca de agua).

    Sin archivo no devuelve nada: el diseño no cambia. El contenedor padre
    debe tener position:relative y overflow:hidden (lo tienen .lali-hero,
    .lali-match y la tarjeta de líder). Con hover=True solo aparece al pasar
    el ratón por encima de la tarjeta.
    """
    url = _crest_url(name)
    if not url:
        return ""
    pos = "right:-4%;" if side == "right" else "left:-4%;"
    cls = "lali-crest-bg lali-crest-bg-hover" if hover else "lali-crest-bg"
    if half:
        # Un escudo por mitad de la tarjeta (nunca se solapan): ancho relativo.
        cls += f" lali-crest-half lali-crest-half-{'r' if side == 'right' else 'l'}"
        return f'<img src="{url}" alt="" aria-hidden="true" class="{cls}" style="max-width:{size}px;"/>'
    return (
        f'<img src="{url}" alt="" aria-hidden="true" '
        f'class="{cls}" style="width:{size}px;height:{size}px;{pos}"/>'
    )


def form_pills(forma: Iterable[str] | None) -> str:
    items = []
    for result in list(forma or [])[-5:]:
        color = RESULT_COLORS.get(result, GRAY)
        items.append(f'<span style="background:{color};">{html.escape(result)}</span>')
    return f'<span class="lali-form">{"".join(items)}</span>'


def prob_bars(
    local: float | None,
    empate: float | None,
    visitante: float | None,
    labels: tuple[str, str, str] = ("1", "X", "2"),
) -> str:
    """Tres barras con los colores 1X2 (local verde, empate naranja, visitante azul); la más probable al 100%."""
    values = [float(v or 0) for v in (local, empate, visitante)]
    percentages = rounded_1x2(*values)
    winner = values.index(max(values)) if any(values) else -1
    rows = []
    for index, (label, value) in enumerate(zip(labels, values)):
        color = (OUTCOME_COLORS["H"], OUTCOME_COLORS["D"], OUTCOME_COLORS["A"])[index]
        share = max(0.0, min(100.0, value * 100))
        opacity = "1" if index == winner else "0.45"
        rows.append(
            f'<div class="lali-prob-row"><span>{html.escape(label)}</span>'
            f'<div class="lali-track"><i style="width:{share:.1f}%;opacity:{opacity};'
            f'background:linear-gradient(90deg,{color}cc,{color});"></i></div>'
            f"<b>{percentages[index]}%</b></div>"
        )
    return f'<div class="lali-prob">{"".join(rows)}</div>'


def tri_bar(
    local: float | None,
    empate: float | None,
    visitante: float | None,
) -> str:
    """Barra tripartita animada con el reparto 1X2 (local / empate / visitante)."""
    values = [max(0.0, float(v or 0) * 100) for v in (local, empate, visitante)]
    total = sum(values) or 1.0
    shares = [v / total * 100 for v in values]
    winner = values.index(max(values)) if any(values) else -1
    segments = "".join(
        f'<i class="{"win" if index == winner else ""}" style="width:{share:.2f}%;background:{color};"></i>'
        for index, (share, color) in enumerate(
            zip(shares, (OUTCOME_COLORS["H"], OUTCOME_COLORS["D"], OUTCOME_COLORS["A"]))
        )
    )
    labels = "".join(
        f"<span>{label} <b>{value}%</b></span>"
        for label, value in zip(("1", "X", "2"), rounded_1x2(local, empate, visitante))
    )
    return f'<div class="lali-tri">{segments}</div><div class="lali-tri-labels">{labels}</div>'


def team_extras(historial: list[dict] | None) -> dict:
    """Números extra de la temporada calculados del historial partido a partido.

    Porterías a cero, xG por partido en casa y fuera, mejor racha de
    victorias y racha actual sin perder.
    """
    partidos = historial or []
    extras = {
        "porterias_cero": 0,
        "partidos": len(partidos),
        "xg_casa": None,
        "xg_fuera": None,
        "mejor_racha_victorias": 0,
        "sin_perder": 0,
    }
    if not partidos:
        return extras
    xg_casa = [float(p["xg_favor"]) for p in partidos if p.get("condicion") == "Local" and p.get("xg_favor") is not None]
    xg_fuera = [float(p["xg_favor"]) for p in partidos if p.get("condicion") == "Visitante" and p.get("xg_favor") is not None]
    extras["porterias_cero"] = sum(1 for p in partidos if p.get("goles_contra") == 0)
    extras["xg_casa"] = sum(xg_casa) / len(xg_casa) if xg_casa else None
    extras["xg_fuera"] = sum(xg_fuera) / len(xg_fuera) if xg_fuera else None
    racha = mejor = 0
    for p in partidos:
        racha = racha + 1 if p.get("resultado") == "V" else 0
        mejor = max(mejor, racha)
    extras["mejor_racha_victorias"] = mejor
    sin_perder = 0
    for p in reversed(partidos):
        if p.get("resultado") == "D":
            break
        sin_perder += 1
    extras["sin_perder"] = sin_perder
    return extras


def claves_partido(item: dict, local_profile: dict | None, visitante_profile: dict | None) -> list[str]:
    """Píldoras de contexto del partido generadas por reglas (sin LLM).

    Usa el pronóstico (item) y los perfiles de cada equipo; cada regla solo
    habla cuando el dato es claramente destacable.
    """
    claves: list[str] = []
    nombre_local = team(item.get("local"))
    nombre_visitante = team(item.get("visitante"))

    elo_l, elo_v = item.get("elo_local"), item.get("elo_visitante")
    if elo_l and elo_v:
        dif = float(elo_l) - float(elo_v)
        if abs(dif) >= 40:
            fuerte = nombre_local if dif > 0 else nombre_visitante
            claves.append(f"{fuerte} llega {abs(dif):.0f} puntos de Elo por encima")

    for perfil, nombre, condicion in (
        (local_profile, nombre_local, "local"),
        (visitante_profile, nombre_visitante, "visitante"),
    ):
        if not perfil:
            continue
        racha = str(perfil.get("racha") or "")
        if len(racha) >= 2 and racha[1:].isdigit() and int(racha[1:]) >= 2:
            tipo = {"V": "victorias", "E": "empates", "D": "derrotas"}.get(racha[0])
            if tipo:
                claves.append(f"{nombre} encadena {racha[1:]} {tipo} seguidas")
        lv = (perfil.get("local_visitante") or {}).get(condicion) or {}
        ppp = lv.get("puntos_por_partido")
        donde = "en casa" if condicion == "local" else "fuera"
        if ppp is not None:
            if float(ppp) >= 1.8:
                claves.append(f"{nombre} suma {float(ppp):.2f} puntos por partido {donde}")
            elif float(ppp) <= 0.9:
                claves.append(f"{nombre} solo suma {float(ppp):.2f} puntos por partido {donde}")
        media_gf = lv.get("media_goles_favor")
        if media_gf is not None and float(media_gf) >= 2.0:
            claves.append(f"{nombre} marca {float(media_gf):.1f} goles por partido {donde}")

    xg_l, xg_v = item.get("xg_local"), item.get("xg_visitante")
    if xg_l and xg_v and abs(float(xg_l) - float(xg_v)) >= 0.5:
        fuerte = nombre_local if float(xg_l) > float(xg_v) else nombre_visitante
        claves.append(f"{fuerte} genera más peligro reciente (xG {float(xg_l):.2f} frente a {float(xg_v):.2f})")

    probs = [p for p in (item.get("prob_local"), item.get("prob_empate"), item.get("prob_visitante")) if p]
    if probs:
        best = max(float(p) for p in probs) * 100
        if best >= 55:
            claves.append(f"El modelo ve el partido bastante claro ({best:.0f}%)")
        elif best < 40:
            claves.append(f"Partido muy abierto: ningún resultado pasa del {best:.0f}%")
    return claves


def sparkline(valores, menor_mejor: bool = False, width: int = 84, height: int = 22) -> str:
    """Mini gráfico de tendencia como <img> con SVG data-URI.

    valores: serie numérica (None se ignora). menor_mejor=True invierte el
    eje (posiciones: el 1 arriba). Color según tendencia primero→último.
    """
    from urllib.parse import quote

    vals = [float(v) for v in (valores or []) if v]
    if len(vals) < 2:
        return ""
    lo, hi = min(vals), max(vals)
    rango = max(hi - lo, 1e-9)
    n = len(vals)
    puntos = []
    for i, v in enumerate(vals):
        x = 2 + i * (width - 4) / (n - 1)
        ratio = (hi - v) / rango if menor_mejor else (v - lo) / rango
        y = (height - 3) - ratio * (height - 6)
        puntos.append((x, y))
    mejora = vals[-1] < vals[0] if menor_mejor else vals[-1] > vals[0]
    igual = vals[-1] == vals[0]
    color = GRAY if igual else (ACCENT if mejora else RED)
    linea = " ".join(f"{x:.1f},{y:.1f}" for x, y in puntos)
    lx, ly = puntos[-1]
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">'
        f'<polyline points="{linea}" fill="none" stroke="{color}" stroke-width="1.6" '
        f'stroke-linecap="round" stroke-linejoin="round" opacity="0.9"/>'
        f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="2.4" fill="{color}"/></svg>'
    )
    return (
        f'<img class="cl-spark" alt="" width="{width}" height="{height}" '
        f'src="data:image/svg+xml;utf8,{quote(svg)}"/>'
    )


def results_ribbon(partidos: Sequence[dict]) -> str:
    """Cinta V/E/D cronológica de la temporada, un segmento por partido."""
    segs = []
    for p in partidos or []:
        res = str(p.get("resultado") or "E")
        color = RESULT_COLORS.get(res, GRAY)
        titulo = (
            f"{team(p.get('rival'))} "
            f"{p.get('goles_favor', '?')}-{p.get('goles_contra', '?')} ({res})"
        )
        segs.append(f'<i style="background:{color};" title="{html.escape(titulo)}"></i>')
    return f'<div class="lali-ribbon">{"".join(segs)}</div>'


def kv_list(items: Sequence[tuple[str, str]]) -> str:
    rows = "".join(
        f"<div><span>{html.escape(label)}</span><b>{html.escape(str(value))}</b></div>"
        for label, value in items
    )
    return f'<div class="lali-kv">{rows}</div>'


def counter(value: int | float | None, suffix: str = "") -> str:
    """Cifra grande con separador de miles (estática: robusta ante saneado de CSS)."""
    if value is None:
        return "—"
    target = int(round(float(value)))
    text = f"{target:,}".replace(",", " ")
    return (
        f'<b class="lali-count" aria-label="{target}{html.escape(suffix)}">{text}</b>'
        f"{html.escape(suffix)}"
    )


def kpi_row(items: Sequence[tuple[str, object, str]]) -> str:
    """Tira de KPIs con cifra grande tipo marcador: (etiqueta, valor, detalle).

    Una tupla puede llevar un 4.º elemento con un texto de ayuda que se
    muestra al pasar el ratón (atributo title).
    """
    cells = []
    for item in items:
        label, value = item[0], item[1]
        sub = item[2] if len(item) > 2 else ""
        tip = item[3] if len(item) > 3 else ""
        if isinstance(value, (int, float)):
            figure = counter(value)
        else:
            figure = f"<b>{html.escape(str(value))}</b>"
        detail = f"<small>{html.escape(sub)}</small>" if sub else ""
        ayuda = f' title="{html.escape(tip)}"' if tip else ""
        cells.append(
            f'<div class="lali-kpi"{ayuda}><span class="k">{html.escape(label)}</span>{figure}{detail}</div>'
        )
    return f'<div class="lali-kpis">{"".join(cells)}</div>'


def goals_detail_html(item: dict) -> str:
    """Detalle visual de la predicción de goles guardada en el historial."""
    detalle = item.get("goles_detalle") or {}
    nombre_local = team(item["local"])
    nombre_visitante = team(item["visitante"])

    def barra(label: str, mas: float) -> str:
        mas = max(0.0, min(1.0, float(mas)))
        return (
            '<div style="margin:.35rem 0;">'
            f'<div style="display:flex;justify-content:space-between;font-size:0.8rem;color:{TEXT_2};">'
            f'<span>Menos <b style="color:#F2F7F3;">{pct((1 - mas) * 100)}</b></span>'
            f"<span>{html.escape(label)}</span>"
            f'<span>Más <b style="color:#F2F7F3;">{pct(mas * 100)}</b></span></div>'
            '<div style="display:flex;height:8px;border-radius:999px;overflow:hidden;background:rgba(255,255,255,.06);">'
            f'<i style="display:block;height:100%;width:{(1 - mas) * 100:.1f}%;background:{BLUE};"></i>'
            f'<i style="display:block;height:100%;width:{mas * 100:.1f}%;background:{ACCENT};"></i>'
            "</div></div>"
        )

    def grupo(titulo: str, datos: dict | None, prefijo: str) -> str:
        cuerpo = "".join(barra(f"{prefijo} {linea}", p) for linea, p in (datos or {}).items())
        return (
            f'<div style="font-size:.8rem;font-weight:700;color:{TEXT_2};margin:.5rem 0 .1rem;">{html.escape(titulo)}</div>'
            + cuerpo
        )

    chips = "".join(
        f'<span style="border:1px solid rgba(163,217,158,.25);border-radius:12px;padding:.25rem .7rem;'
        f'margin:0 .4rem .4rem 0;display:inline-block;font-size:.8rem;color:#F2F7F3;">'
        f"<b>{html.escape(m)}</b> "
        f'<span style="color:{TEXT_2};">{pct(p * 100, 1)}</span></span>'
        for m, p in (detalle.get("marcadores_probables") or {}).items()
    )
    real = ""
    if item.get("goles_local") is not None and item.get("goles_visitante") is not None:
        real = (
            f'<div style="font-size:.8rem;color:{TEXT_2};margin-top:.4rem;">Resultado real: '
            f'<b style="color:#F2F7F3;">{int(item["goles_local"])}-{int(item["goles_visitante"])}</b></div>'
        )
    return (
        '<div style="padding:.2rem .1rem;">'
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
    i: int | None = None,
    anim: str = "",
) -> str:
    """Tarjeta visual de un partido (equipos, fecha, probabilidades y metadatos)."""
    bars = prob_bars(*probs) if probs else ""
    details = kv_list(meta) if meta else ""
    return f"""
    <div class="lali-match {anim}"{_idx(i)}>
      {crest_bg(local, 260, hover=True)}
      <div class="lali-match-header" style="display:flex;align-items:center;justify-content:space-between;gap:.6rem;">
        <div class="lali-match-team" style="display:flex;align-items:center;gap:.55rem;">
          {crest(local, 34)}
          <div style="line-height:1.1;">
            <div class="lali-strong" style="font-size:.95rem;">{html.escape(team(local))}</div>
            <div class="lali-muted" style="font-size:0.8rem;">local</div>
          </div>
        </div>
        <div class="lali-match-date" style="text-align:center;color:{TEXT_2};font-size:0.8rem;">
          {html.escape(weekday(fecha))}<br>
          <span class="lali-strong">{html.escape(short_date(fecha))}</span>
        </div>
        <div class="lali-match-team" style="display:flex;align-items:center;gap:.55rem;flex-direction:row-reverse;">
          {crest(visitante, 34)}
          <div style="line-height:1.1;text-align:right;">
            <div class="lali-strong" style="font-size:.95rem;">{html.escape(team(visitante))}</div>
            <div class="lali-muted" style="font-size:0.8rem;">visitante</div>
          </div>
        </div>
      </div>
      {bars}
      {details}
      {extra}
    </div>
    """


def ai_notice() -> None:
    """Aviso discreto: los modelos de IA son gratuitos y pueden no responder."""
    st.html(
        '<div class="ai-notice">'
        '<i aria-hidden="true">i</i>'
        "<span>Los modelos de IA que usamos son gratuitos y dependen de su disponibilidad, "
        "así que a veces pueden no responder. Si pasa, inténtalo de nuevo más tarde.</span>"
        "</div>"
    )


def error_banner(message: str | None = None) -> None:
    st.error(
        "No se pudieron cargar los datos. Inténtalo de nuevo en unos segundos.",
        icon=":material/cloud_off:",
    )
