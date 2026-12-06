"""Cálculos analíticos sobre el dataset histórico para el dashboard.

Este módulo no depende de FastAPI: recibe el DataFrame de partidos y devuelve
diccionarios JSON-serializables con clasificaciones, rachas, comparativas y
series temporales que consume el frontend de Streamlit.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

RESULTADOS = {"H": "Local", "D": "Empate", "A": "Visitante"}

# Etiquetas legibles para las features más importantes del modelo.
FEATURE_LABELS = {
    "elo_diferencia_pre": "Diferencia de Elo",
    "elo_expectativa_local_pre": "Expectativa Elo (local)",
    "elo_diferencia_ajustada_pre": "Diferencia de Elo ajustada",
    "elo_local_pre": "Elo local",
    "elo_visitante_pre": "Elo visitante",
    "diferencia_puntos_por_partido_temporada_pre": "Diferencia pts/partido (temporada)",
    "diferencia_puntos_5_pre": "Diferencia de puntos (últimos 5)",
    "diferencia_puntos_10_pre": "Diferencia de puntos (últimos 10)",
    "puntos_10_visitante_pre": "Puntos visitante (últimos 10)",
    "puntos_5_local_pre": "Puntos local (últimos 5)",
    "puntos_por_partido_temporada_local_pre": "Pts/partido local (temporada)",
    "puntos_por_partido_temporada_visitante_pre": "Pts/partido visitante (temporada)",
    "xg_favor_media_5_visitante_pre": "xG a favor visitante (5)",
    "xg_favor_media_5_local_pre": "xG a favor local (5)",
    "xg_contra_media_5_local_pre": "xG contra local (5)",
    "xg_contra_media_5_visitante_pre": "xG contra visitante (5)",
    "xg_favor_media_10_local_pre": "xG a favor local (10)",
    "xg_favor_media_10_visitante_pre": "xG a favor visitante (10)",
    "diferencia_xg_favor_media_5_pre": "Diferencia de xG (5)",
    "diferencia_xg_contra_media_5_pre": "Diferencia de xGA (5)",
    "tiros_puerta_favor_media_5_local_pre": "Tiros a puerta local (5)",
    "tiros_puerta_favor_media_5_visitante_pre": "Tiros a puerta visitante (5)",
    "tiros_puerta_favor_media_10_local_pre": "Tiros a puerta local (10)",
    "tiros_puerta_favor_media_10_visitante_pre": "Tiros a puerta visitante (10)",
    "diferencia_tiros_puerta_favor_media_5_pre": "Diferencia tiros a puerta (5)",
    "corners_favor_media_10_local_pre": "Córners local (10)",
    "corners_favor_media_10_visitante_pre": "Córners visitante (10)",
    "diferencia_corners_favor_media_10_pre": "Diferencia de córners (10)",
    "goles_favor_media_5_local_pre": "Goles a favor local (5)",
    "goles_favor_media_5_visitante_pre": "Goles a favor visitante (5)",
    "goles_contra_media_5_local_pre": "Goles contra local (5)",
    "goles_contra_media_5_visitante_pre": "Goles contra visitante (5)",
    "diferencia_goles_favor_media_5_pre": "Diferencia goles a favor (5)",
    "diferencia_goles_contra_media_5_pre": "Diferencia goles contra (5)",
    "h2h_partidos_previos_3_pre": "Enfrentamientos previos (3)",
    "h2h_puntos_equipo_local_3_pre": "Puntos H2H del local (3)",
    "h2h_goles_totales_media_3_pre": "Goles por H2H (3)",
    "h2h_dias_desde_ultimo_pre": "Días desde el último H2H",
    "racha_tipo_local_pre": "Racha del local",
    "racha_tipo_visitante_pre": "Racha del visitante",
    "racha_longitud_local_pre": "Longitud de racha local",
    "racha_longitud_visitante_pre": "Longitud de racha visitante",
    "dias_desde_ultimo_partido_liga_local_pre": "Descanso local (días)",
    "dias_desde_ultimo_partido_liga_visitante_pre": "Descanso visitante (días)",
    "ambos_marcan_proporcion_10_local_pre": "Ambos marcan local (10)",
    "ambos_marcan_proporcion_10_visitante_pre": "Ambos marcan visitante (10)",
    "porterias_cero_proporcion_10_local_pre": "Porterías a cero local (10)",
    "porterias_cero_proporcion_10_visitante_pre": "Porterías a cero visitante (10)",
    "mas_2_5_goles_proporcion_10_local_pre": "Más de 2.5 goles local (10)",
    "mas_2_5_goles_proporcion_10_visitante_pre": "Más de 2.5 goles visitante (10)",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _num(value, digits: int = 2) -> float | None:
    """Convierte a float JSON-safe (None si NaN/inf)."""
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if np.isnan(number) or np.isinf(number):
        return None
    return round(number, digits)


def _int(value) -> int | None:
    number = _num(value, 0)
    return int(number) if number is not None else None


def _iso(value) -> str | None:
    if value is None or pd.isna(value):
        return None
    return pd.Timestamp(value).strftime("%Y-%m-%d")


def _has(df: pd.DataFrame, column: str) -> bool:
    return column in df.columns


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    """Normaliza tipos y ordena cronológicamente."""
    data = df.copy()
    if "fecha_partido" in data.columns:
        data["fecha_partido"] = pd.to_datetime(data["fecha_partido"], errors="coerce")
    for column in ("goles_local", "goles_visitante"):
        if column in data.columns:
            data[column] = pd.to_numeric(data[column], errors="coerce")
    if "temporada" not in data.columns:
        data["temporada"] = data["fecha_partido"].dt.year.astype("Int64").astype(str)
    data["temporada"] = data["temporada"].astype(str)
    return data.sort_values("fecha_partido").reset_index(drop=True)


def latest_season(df: pd.DataFrame) -> str:
    seasons = sorted(df["temporada"].dropna().unique())
    if not seasons:
        raise ValueError("El dataset no contiene temporadas")
    return str(seasons[-1])


def season_frame(df: pd.DataFrame, temporada: str) -> pd.DataFrame:
    """Partidos jugados de una temporada (con resultado)."""
    mask = df["temporada"] == temporada
    if "goles_local" in df.columns:
        mask &= df["goles_local"].notna()
    return df[mask]


# ---------------------------------------------------------------------------
# Temporadas
# ---------------------------------------------------------------------------


def seasons_summary(df: pd.DataFrame) -> list[dict]:
    rows: list[dict] = []
    for season, group in df.groupby("temporada"):
        rows.append(
            {
                "temporada": str(season),
                "partidos": int(len(group)),
                "equipos": int(
                    pd.concat([group["equipo_local"], group["equipo_visitante"]]).nunique()
                ),
                "fecha_inicio": _iso(group["fecha_partido"].min()),
                "fecha_fin": _iso(group["fecha_partido"].max()),
            }
        )
    rows.sort(key=lambda item: item["temporada"])
    return rows


def teams_index(df: pd.DataFrame) -> list[dict]:
    """Catálogo de equipos con sus temporadas y volumen de partidos."""
    rows: list[dict] = []
    for team in sorted(set(df["equipo_local"]) | set(df["equipo_visitante"])):
        subset = df[(df["equipo_local"] == team) | (df["equipo_visitante"] == team)]
        seasons = sorted(subset["temporada"].dropna().unique())
        rows.append(
            {
                "equipo": str(team),
                "partidos": int(len(subset)),
                "temporadas": [str(season) for season in seasons],
                "num_temporadas": len(seasons),
                "primera": _iso(subset["fecha_partido"].min()),
                "ultima": _iso(subset["fecha_partido"].max()),
            }
        )
    return rows


def elo_history(df: pd.DataFrame, equipo: str) -> list[dict]:
    """Serie histórica de Elo pre-partido de un equipo (más antiguo primero)."""
    if not (_has(df, "elo_local_pre") and _has(df, "elo_visitante_pre")):
        return []
    matches = df[
        (df["equipo_local"] == equipo) | (df["equipo_visitante"] == equipo)
    ].sort_values("fecha_partido")
    series = []
    for row in matches.itertuples(index=False):
        elo = row.elo_local_pre if row.equipo_local == equipo else row.elo_visitante_pre
        value = _num(elo, 1)
        fecha = _iso(row.fecha_partido)
        if value is None or fecha is None:
            continue
        series.append({"fecha": fecha, "elo": value})
    return series


# ---------------------------------------------------------------------------
# Clasificación
# ---------------------------------------------------------------------------


def _empty_stats() -> dict:
    return {
        "partidos": 0,
        "ganados": 0,
        "empatados": 0,
        "perdidos": 0,
        "goles_favor": 0,
        "goles_contra": 0,
        "puntos": 0,
        "forma": [],
        "elo": None,
        "xg_favor": [],
        "xg_contra": [],
        "tiros_favor": [],
    }


def _add_result(stats: dict, gf: int, gc: int, result: str) -> None:
    stats["partidos"] += 1
    stats["goles_favor"] += gf
    stats["goles_contra"] += gc
    stats["forma"].append(result)
    if result == "V":
        stats["ganados"] += 1
        stats["puntos"] += 3
    elif result == "E":
        stats["empatados"] += 1
        stats["puntos"] += 1
    else:
        stats["perdidos"] += 1


def _match_result(goles_favor: int, goles_contra: int) -> str:
    if goles_favor > goles_contra:
        return "V"
    if goles_favor == goles_contra:
        return "E"
    return "D"


def _accumulate(matches: pd.DataFrame) -> dict[str, dict]:
    stats: dict[str, dict] = {}
    has_xg = _has(matches, "goles_esperados_local") and _has(
        matches, "goles_esperados_visitante"
    )
    has_shots = _has(matches, "tiros_a_puerta_local") and _has(
        matches, "tiros_a_puerta_visitante"
    )
    for row in matches.itertuples(index=False):
        local = row.equipo_local
        visitante = row.equipo_visitante
        goles_local = int(row.goles_local)
        goles_visitante = int(row.goles_visitante)

        home = stats.setdefault(local, _empty_stats())
        away = stats.setdefault(visitante, _empty_stats())
        _add_result(
            home,
            goles_local,
            goles_visitante,
            _match_result(goles_local, goles_visitante),
        )
        _add_result(
            away,
            goles_visitante,
            goles_local,
            _match_result(goles_visitante, goles_local),
        )

        if has_xg:
            home["xg_favor"].append(row.goles_esperados_local)
            home["xg_contra"].append(row.goles_esperados_visitante)
            away["xg_favor"].append(row.goles_esperados_visitante)
            away["xg_contra"].append(row.goles_esperados_local)
        if has_shots:
            home["tiros_favor"].append(row.tiros_a_puerta_local)
            away["tiros_favor"].append(row.tiros_a_puerta_visitante)
        if _has(matches, "elo_local_pre"):
            home["elo"] = row.elo_local_pre
        if _has(matches, "elo_visitante_pre"):
            away["elo"] = row.elo_visitante_pre
    return stats


def _mean(values: list) -> float | None:
    clean = [float(v) for v in values if v is not None and not pd.isna(v)]
    return sum(clean) / len(clean) if clean else None


def _ranking(stats: dict[str, dict]) -> list[tuple[str, dict]]:
    return sorted(
        stats.items(),
        key=lambda item: (
            item[1]["puntos"],
            item[1]["goles_favor"] - item[1]["goles_contra"],
            item[1]["goles_favor"],
        ),
        reverse=True,
    )


def _table_row(team: str, stats: dict, position: int) -> dict:
    played = stats["partidos"]
    diferencia = stats["goles_favor"] - stats["goles_contra"]
    return {
        "posicion": position,
        "equipo": str(team),
        "partidos": played,
        "ganados": stats["ganados"],
        "empatados": stats["empatados"],
        "perdidos": stats["perdidos"],
        "goles_favor": stats["goles_favor"],
        "goles_contra": stats["goles_contra"],
        "diferencia": diferencia,
        "puntos": stats["puntos"],
        "puntos_por_partido": _num(stats["puntos"] / played) if played else None,
        "forma": stats["forma"][-5:],
        "racha": _streak(stats["forma"]),
        "elo": _num(stats["elo"], 0),
        "xg_favor": _num(_mean(stats["xg_favor"])),
        "xg_contra": _num(_mean(stats["xg_contra"])),
        "tiros_favor": _num(_mean(stats["tiros_favor"])),
    }


def _streak(forma: list[str]) -> str:
    if not forma:
        return ""
    last = forma[-1]
    count = 0
    for result in reversed(forma):
        if result != last:
            break
        count += 1
    return f"{last}{count}"


def standings(df: pd.DataFrame, temporada: str) -> dict:
    matches = season_frame(df, temporada)
    if matches.empty:
        raise KeyError(f"No hay partidos para la temporada {temporada}")
    stats = _accumulate(matches)
    ranking = _ranking(stats)
    table = [_table_row(team, values, index + 1) for index, (team, values) in enumerate(ranking)]
    return {
        "temporada": temporada,
        "partidos": int(len(matches)),
        "equipos": len(table),
        "tabla": table,
    }


def standings_evolution(df: pd.DataFrame, temporada: str) -> dict:
    matches = season_frame(df, temporada)
    if matches.empty:
        raise KeyError(f"No hay partidos para la temporada {temporada}")

    # Jornada de cada partido en orden cronológico: la ronda del equipo más
    # adelantado + 1. Reconstruye las rondas sin columna de jornada y
    # soporta aplazados y la jornada actual a medio jugar.
    orden = [c for c in ("fecha_partido", "hora_inicio") if c in matches.columns]
    matches = matches.sort_values(orden, kind="stable")
    jugados: dict[str, int] = {}
    rondas: list[int] = []
    for row in matches.itertuples(index=False):
        rondas.append(
            max(jugados.get(row.equipo_local, 0), jugados.get(row.equipo_visitante, 0))
            + 1
        )
        jugados[row.equipo_local] = jugados.get(row.equipo_local, 0) + 1
        jugados[row.equipo_visitante] = jugados.get(row.equipo_visitante, 0) + 1
    matches = matches.assign(jornada=rondas)

    # Tabla completa tras cada jornada: todos los equipos en todos los pasos.
    equipos = sorted(jugados)
    stats: dict[str, dict] = {equipo: _empty_stats() for equipo in equipos}
    series: dict[str, dict] = {
        equipo: {"equipo": equipo, "posiciones": [], "puntos": []} for equipo in equipos
    }
    for _, group in matches.groupby("jornada", sort=True):
        for row in group.itertuples(index=False):
            goles_local = int(row.goles_local)
            goles_visitante = int(row.goles_visitante)
            home = stats[row.equipo_local]
            away = stats[row.equipo_visitante]
            _add_result(
                home,
                goles_local,
                goles_visitante,
                _match_result(goles_local, goles_visitante),
            )
            _add_result(
                away,
                goles_visitante,
                goles_local,
                _match_result(goles_visitante, goles_local),
            )
        positions = {team: index + 1 for index, (team, _) in enumerate(_ranking(stats))}
        for equipo in equipos:
            series[equipo]["posiciones"].append(positions[equipo])
            series[equipo]["puntos"].append(stats[equipo]["puntos"])

    ordered = sorted(
        series.values(), key=lambda item: (item["posiciones"][-1], -item["puntos"][-1])
    )
    jornadas = max((len(item["posiciones"]) for item in ordered), default=0)
    return {"temporada": temporada, "jornadas": jornadas, "series": ordered}


# ---------------------------------------------------------------------------
# Liga
# ---------------------------------------------------------------------------


def league_overview(df: pd.DataFrame) -> dict:
    played = df[df["goles_local"].notna()] if "goles_local" in df.columns else df
    total_goals = int(played["goles_local"].sum() + played["goles_visitante"].sum())

    results = played["resultado_final"] if "resultado_final" in played.columns else None
    if results is None:
        results = np.where(
            played["goles_local"] > played["goles_visitante"],
            "H",
            np.where(played["goles_local"] == played["goles_visitante"], "D", "A"),
        )
    results = pd.Series(results)

    xg_total = None
    if _has(played, "goles_esperados_local"):
        xg_total = _num(
            float(played["goles_esperados_local"].sum())
            + float(played["goles_esperados_visitante"].sum()),
            0,
        )

    by_season: list[dict] = []
    for season, group in played.groupby("temporada"):
        goals = float(group["goles_local"].sum() + group["goles_visitante"].sum())
        season_results = (
            group["resultado_final"]
            if "resultado_final" in group.columns
            else pd.Series(
                np.where(
                    group["goles_local"] > group["goles_visitante"],
                    "H",
                    np.where(group["goles_local"] == group["goles_visitante"], "D", "A"),
                )
            )
        )
        matches = len(group)
        xg_season = None
        if _has(group, "goles_esperados_local"):
            xg_season = _num(
                float(group["goles_esperados_local"].sum())
                + float(group["goles_esperados_visitante"].sum()),
                0,
            )
        by_season.append(
            {
                "temporada": str(season),
                "partidos": int(matches),
                "goles": int(goals),
                "media_goles": _num(goals / matches) if matches else None,
                "pct_local": _num(float((season_results == "H").mean()) * 100, 1),
                "pct_empate": _num(float((season_results == "D").mean()) * 100, 1),
                "pct_visitante": _num(float((season_results == "A").mean()) * 100, 1),
                "xg_total": xg_season,
            }
        )
    by_season.sort(key=lambda item: item["temporada"])

    # Elo actual: último valor pre-partido registrado por equipo.
    elo: dict[str, float] = {}
    if _has(played, "elo_local_pre"):
        for row in played.itertuples(index=False):
            elo[row.equipo_local] = row.elo_local_pre
            elo[row.equipo_visitante] = row.elo_visitante_pre
    elo_top = [
        {"equipo": str(team), "elo": _num(value, 0)}
        for team, value in sorted(elo.items(), key=lambda item: item[1], reverse=True)[:12]
        if _num(value) is not None
    ]

    return {
        "kpis": {
            "partidos": int(len(played)),
            "goles": total_goals,
            "media_goles": _num(total_goals / len(played)) if len(played) else None,
            "equipos": int(
                pd.concat([played["equipo_local"], played["equipo_visitante"]]).nunique()
            ),
            "temporadas": int(played["temporada"].nunique()),
            "pct_local": _num(float((results == "H").mean()) * 100, 1),
            "pct_empate": _num(float((results == "D").mean()) * 100, 1),
            "pct_visitante": _num(float((results == "A").mean()) * 100, 1),
            "xg_total": xg_total,
            "fecha_inicio": _iso(played["fecha_partido"].min()),
            "fecha_fin": _iso(played["fecha_partido"].max()),
        },
        "por_temporada": by_season,
        "elo_top": elo_top,
    }


# ---------------------------------------------------------------------------
# Equipos
# ---------------------------------------------------------------------------


def team_matches(df: pd.DataFrame, equipo: str, temporada: str) -> pd.DataFrame:
    season = season_frame(df, temporada)
    mask = (season["equipo_local"] == equipo) | (season["equipo_visitante"] == equipo)
    return season[mask]


def team_profile(df: pd.DataFrame, equipo: str, temporada: str, ultimos: int = 12) -> dict:
    matches = team_matches(df, equipo, temporada)
    if matches.empty:
        raise KeyError(f"El equipo {equipo} no tiene partidos en {temporada}")

    stats = _accumulate(season_frame(df, temporada))
    ranking = _ranking(stats)
    position = next(
        (index + 1 for index, (team, _) in enumerate(ranking) if team == equipo), None
    )
    table_row = _table_row(equipo, stats[equipo], position or 0)

    history: list[dict] = []
    elo_series: list[dict] = []
    for row in matches.itertuples(index=False):
        is_home = row.equipo_local == equipo
        goles_favor = int(row.goles_local if is_home else row.goles_visitante)
        goles_contra = int(row.goles_visitante if is_home else row.goles_local)
        elo = getattr(row, "elo_local_pre", None) if is_home else getattr(row, "elo_visitante_pre", None)
        history.append(
            {
                "fecha": _iso(row.fecha_partido),
                "rival": str(row.equipo_visitante if is_home else row.equipo_local),
                "condicion": "Local" if is_home else "Visitante",
                "goles_favor": goles_favor,
                "goles_contra": goles_contra,
                "resultado": _match_result(goles_favor, goles_contra),
                "xg_favor": _num(getattr(row, "goles_esperados_local", None) if is_home else getattr(row, "goles_esperados_visitante", None)),
                "xg_contra": _num(getattr(row, "goles_esperados_visitante", None) if is_home else getattr(row, "goles_esperados_local", None)),
                "elo": _num(elo, 0),
            }
        )
        if elo is not None and not pd.isna(elo):
            elo_series.append({"fecha": _iso(row.fecha_partido), "elo": _num(elo, 0)})

    # Rachas local / visitante
    splits = {}
    for condition, label in (("Local", "local"), ("Visitante", "visitante")):
        subset = [item for item in history if item["condicion"] == condition]
        played = len(subset)
        wins = sum(1 for item in subset if item["resultado"] == "V")
        draws = sum(1 for item in subset if item["resultado"] == "E")
        goals_for = sum(item["goles_favor"] for item in subset)
        goals_against = sum(item["goles_contra"] for item in subset)
        splits[label] = {
            "partidos": played,
            "victorias": wins,
            "empates": draws,
            "derrotas": played - wins - draws,
            "puntos": wins * 3 + draws,
            "puntos_por_partido": _num((wins * 3 + draws) / played) if played else None,
            "goles_favor": goals_for,
            "goles_contra": goals_against,
            "media_goles_favor": _num(goals_for / played) if played else None,
            "media_goles_contra": _num(goals_against / played) if played else None,
        }

    # Radar normalizado frente a la media de la liga
    # Sin datos para un eje no se inventa un 0: el eje se omite del radar y
    # las cotas y la media de liga solo cuentan a los equipos con dato.
    league_stats = {
        team: {
            "ataque": values["goles_favor"] / values["partidos"] if values["partidos"] else None,
            "defensa": values["goles_contra"] / values["partidos"] if values["partidos"] else None,
            "xg": _mean(values["xg_favor"]),
            "xga": _mean(values["xg_contra"]),
            "tiros": _mean(values["tiros_favor"]),
            "elo": values["elo"],
        }
        for team, values in stats.items()
    }
    labels = [
        ("ataque", "Ataque", False),
        ("defensa", "Defensa", True),
        ("xg", "xG", False),
        ("xga", "xGA", True),
        ("tiros", "Tiros a puerta", False),
        ("elo", "Elo", False),
    ]
    raw_team = league_stats[equipo]
    available = [
        (key, label, invert)
        for key, label, invert in labels
        if raw_team[key] is not None and not pd.isna(raw_team[key])
    ]

    def league_values(key: str) -> list[float]:
        return [
            entry[key]
            for entry in league_stats.values()
            if entry[key] is not None and not pd.isna(entry[key])
        ]

    bounds = {
        key: (min(league_values(key)), max(league_values(key)))
        for key, _, _ in available
    }
    raw_league = {
        key: float(np.mean(league_values(key))) for key, _, _ in available
    }

    def normalize(key: str, value: float, invert: bool) -> float:
        low, high = bounds[key]
        if high - low < 1e-9:
            return 50.0
        score = (value - low) / (high - low) * 100
        return round(100 - score if invert else score, 1)

    radar = {
        "etiquetas": [label for _, label, _ in available],
        "equipo": [normalize(key, raw_team[key], invert) for key, _, invert in available],
        "liga": [normalize(key, raw_league[key], invert) for key, _, invert in available],
    }

    recent = history[-ultimos:] if ultimos else history
    return {
        "equipo": str(equipo),
        "temporada": temporada,
        "resumen": table_row,
        "partidos": recent,
        "historial": history,
        "local_visitante": splits,
        "radar": radar,
        "elo_serie": elo_series,
        "forma": table_row["forma"],
        "racha": table_row["racha"],
    }


# ---------------------------------------------------------------------------
# Head to head
# ---------------------------------------------------------------------------


def head_to_head(df: pd.DataFrame, local: str, visitante: str, ultimos: int = 6) -> dict:
    mask = (
        ((df["equipo_local"] == local) & (df["equipo_visitante"] == visitante))
        | ((df["equipo_local"] == visitante) & (df["equipo_visitante"] == local))
    )
    matches = df[mask & df["goles_local"].notna()].sort_values("fecha_partido")
    if matches.empty:
        return {
            "local": local,
            "visitante": visitante,
            "partidos": 0,
            "victorias_local": 0,
            "empates": 0,
            "victorias_visitante": 0,
            "goles_local": 0,
            "goles_visitante": 0,
            "media_goles": None,
            "ambos_marcan": None,
            "ultimos": [],
        }

    wins_local = wins_visitante = draws = 0
    goals_local = goals_visitante = 0
    both_score = 0
    recent: list[dict] = []
    for row in matches.itertuples(index=False):
        is_home = row.equipo_local == local
        local_goals = int(row.goles_local if is_home else row.goles_visitante)
        visitante_goals = int(row.goles_visitante if is_home else row.goles_local)
        goals_local += local_goals
        goals_visitante += visitante_goals
        if local_goals > visitante_goals:
            wins_local += 1
        elif local_goals == visitante_goals:
            draws += 1
        else:
            wins_visitante += 1
        if local_goals > 0 and visitante_goals > 0:
            both_score += 1
        recent.append(
            {
                "fecha": _iso(row.fecha_partido),
                "local": str(row.equipo_local),
                "visitante": str(row.equipo_visitante),
                "goles_local": int(row.goles_local),
                "goles_visitante": int(row.goles_visitante),
                "ganador": RESULTADOS.get(str(row.resultado_final), str(row.resultado_final))
                if _has(df, "resultado_final")
                else None,
            }
        )

    total = len(matches)
    return {
        "local": local,
        "visitante": visitante,
        "partidos": total,
        "victorias_local": wins_local,
        "empates": draws,
        "victorias_visitante": wins_visitante,
        "goles_local": goals_local,
        "goles_visitante": goals_visitante,
        "media_goles": _num((goals_local + goals_visitante) / total),
        "ambos_marcan": _num(both_score / total * 100, 1),
        "ultimos": recent[-ultimos:][::-1],
    }


# ---------------------------------------------------------------------------
# Modelo
# ---------------------------------------------------------------------------


def model_info(predictor) -> dict:
    """Manifiesto del modelo + importancias de features."""
    manifest = getattr(getattr(predictor, "predictor", predictor), "manifest", {}) or {}
    pipeline = getattr(getattr(predictor, "predictor", predictor), "model", None)

    importances: list[dict] = []
    if pipeline is not None and hasattr(pipeline, "named_steps"):
        classifier = pipeline.named_steps.get("classifier")
        preprocessor = pipeline.named_steps.get("preprocessor")
        values = getattr(classifier, "feature_importances_", None)
        if values is not None:
            names = None
            if preprocessor is not None and hasattr(preprocessor, "get_feature_names_out"):
                try:
                    names = [str(name) for name in preprocessor.get_feature_names_out()]
                except Exception:  # noqa: BLE001
                    names = None
            if names is None or len(names) != len(values):
                names = [str(name) for name in manifest.get("feature_columns", [])]
            pairs = list(zip(names, values))[: len(names)]
            pairs.sort(key=lambda item: float(item[1]), reverse=True)
            importances = [
                {
                    "feature": name.split("__")[-1],
                    "etiqueta": FEATURE_LABELS.get(
                        name.split("__")[-1], _pretty_feature(name.split("__")[-1])
                    ),
                    "importancia": _num(float(value) * 100, 2),
                }
                for name, value in pairs[:20]
            ]

    return {
        "nombre": manifest.get("name", "modelo"),
        "version": manifest.get("version"),
        "tipo": manifest.get("model_type"),
        "objetivo": manifest.get("target"),
        "clases": manifest.get("class_labels", []),
        "metricas": manifest.get("metrics", {}),
        "entrenamiento": manifest.get("training", {}),
        "features": len(manifest.get("feature_columns", [])),
        "importancias": importances,
    }


def _pretty_feature(name: str) -> str:
    return name.replace("_pre", "").replace("_", " ").strip().capitalize()


# ---------------------------------------------------------------------------
# Jornada (próximos partidos + predicciones)
# ---------------------------------------------------------------------------


def next_matches_summary(fixtures: pd.DataFrame, predictions: list) -> dict:
    """Resume la próxima jornada: fixtures + predicciones + KPIs."""
    by_key = {
        (
            str(item.local),
            str(item.visitante),
            str(item.fecha)[:10],
        ): item
        for item in predictions
    }

    rows: list[dict] = []
    for row in fixtures.itertuples(index=False):
        key = (
            str(row.equipo_local),
            str(row.equipo_visitante),
            _iso(row.fecha_partido) or "",
        )
        prediction = by_key.get(key)
        rows.append(
            {
                "local": str(row.equipo_local),
                "visitante": str(row.equipo_visitante),
                "fecha": _iso(row.fecha_partido),
                "hora": str(getattr(row, "hora_inicio", "") or "") or None,
                "elo_local": _num(getattr(row, "elo_local_pre", None), 0),
                "elo_visitante": _num(getattr(row, "elo_visitante_pre", None), 0),
                "xg_local": _num(getattr(row, "xg_favor_media_5_local_pre", None)),
                "xg_visitante": _num(getattr(row, "xg_favor_media_5_visitante_pre", None)),
                "goles_local": _num(getattr(row, "goles_favor_media_5_local_pre", None)),
                "goles_visitante": _num(getattr(row, "goles_favor_media_5_visitante_pre", None)),
                "racha_local": getattr(row, "racha_tipo_local_pre", None),
                "racha_visitante": getattr(row, "racha_tipo_visitante_pre", None),
                "prob_local": _num(prediction.probabilidad_local, 4) if prediction else None,
                "prob_empate": _num(prediction.probabilidad_empate, 4) if prediction else None,
                "prob_visitante": _num(prediction.probabilidad_visitante, 4) if prediction else None,
                "pronostico": prediction.prediction if prediction else None,
            }
        )

    confidences = [
        max(item["prob_local"] or 0, item["prob_empate"] or 0, item["prob_visitante"] or 0)
        for item in rows
        if item["pronostico"]
    ]
    return {
        "partidos": rows,
        "kpis": {
            "total": len(rows),
            "predicciones": len(confidences),
            "confianza_media": _num(sum(confidences) / len(confidences) * 100, 1)
            if confidences
            else None,
            "favoritos_local": sum(1 for item in rows if item["pronostico"] == "H"),
            "favoritos_empate": sum(1 for item in rows if item["pronostico"] == "D"),
            "favoritos_visitante": sum(1 for item in rows if item["pronostico"] == "A"),
        },
    }
