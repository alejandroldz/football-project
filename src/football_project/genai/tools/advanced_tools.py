from __future__ import annotations

from typing import Any

import pandas as pd

from football_project.genai.tools.data_tools import _df

ALLOWED_STAT_COLS = [
    "goles_local",
    "goles_visitante",
    "goles_esperados_local",
    "goles_esperados_visitante",
    "tiros_local",
    "tiros_visitante",
    "tiros_a_puerta_local",
    "tiros_a_puerta_visitante",
    "corners_local",
    "corners_visitante",
    "faltas_cometidas_local",
    "faltas_cometidas_visitante",
    "tarjetas_amarillas_local",
    "tarjetas_amarillas_visitante",
    "tarjetas_rojas_local",
    "tarjetas_rojas_visitante",
]


def _clean_numeric(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    d = df.copy()
    for c in cols:
        if c in d.columns:
            d[c] = pd.to_numeric(d[c], errors="coerce").fillna(0)
    return d


def _result_mask(res: str) -> dict[str, Any]:
    res = str(res).upper()
    return {
        "gana_local": res == "H",
        "empate": res == "D",
        "gana_visitante": res == "A",
    }


def _tabla_puntos(filas: list[dict]) -> pd.DataFrame:
    t = pd.DataFrame(filas)
    if t.empty:
        return t
    g = (
        t.groupby("equipo", as_index=False)
        .agg(
            jugados=("jugados", "sum"),
            victorias=("victorias", "sum"),
            empates=("empates", "sum"),
            derrotas=("derrotas", "sum"),
            goles_favor=("goles_favor", "sum"),
            goles_contra=("goles_contra", "sum"),
            puntos=("puntos", "sum"),
        )
    )
    g["diferencia_goles"] = g["goles_favor"] - g["goles_contra"]
    g["puntos_por_partido"] = (g["puntos"] / g["jugados"]).round(3)
    return g.sort_values(
        ["puntos", "diferencia_goles", "goles_favor"], ascending=[False, False, False]
    ).reset_index(drop=True)


def _filas_clasificacion(d: pd.DataFrame) -> list[dict]:
    filas = []
    for _, r in d.iterrows():
        local, visitante = str(r["equipo_local"]), str(r["equipo_visitante"])
        gl = int(r["goles_local"]) if pd.notna(r["goles_local"]) else 0
        gv = int(r["goles_visitante"]) if pd.notna(r["goles_visitante"]) else 0
        res = str(r["resultado_final"]).upper()
        filas.append(
            {
                "equipo": local,
                "jugados": 1,
                "victorias": int(res == "H"),
                "empates": int(res == "D"),
                "derrotas": int(res == "A"),
                "goles_favor": gl,
                "goles_contra": gv,
                "puntos": 3 if res == "H" else 1 if res == "D" else 0,
            }
        )
        filas.append(
            {
                "equipo": visitante,
                "jugados": 1,
                "victorias": int(res == "A"),
                "empates": int(res == "D"),
                "derrotas": int(res == "H"),
                "goles_favor": gv,
                "goles_contra": gl,
                "puntos": 3 if res == "A" else 1 if res == "D" else 0,
            }
        )
    return filas


class AdvancedTools:
    """Herramientas avanzadas de análisis de datos de LaLiga para el LLM."""

    def __init__(self, repository):
        self.repository = repository

    # ------------------------------------------------------------------
    # Clasificación
    # ------------------------------------------------------------------
    def get_clasificacion(
        self, temporada: str | None = None
    ) -> dict[str, Any]:
        """Tabla de clasificación por temporada (o todas si no se especifica)."""
        df = _df(self.repository)
        d = df.copy()
        if temporada:
            d = d[d["temporada"].astype(str) == str(temporada)]
        d = _clean_numeric(d, ["goles_local", "goles_visitante"])
        d["resultado_final"] = d["resultado_final"].astype(str).str.upper()
        tabla = _tabla_puntos(_filas_clasificacion(d))
        return {
            "temporada": temporada or "todas",
            "equipos": int(len(tabla)),
            "data": tabla.to_dict(orient="records"),
        }

    def get_temporadas_disponibles(self) -> dict[str, Any]:
        """Devuelve la lista de temporadas disponibles en el dataset."""
        df = _df(self.repository)
        temporadas = sorted(df["temporada"].dropna().astype(str).unique().tolist())
        return {
            "temporadas": temporadas,
            "total": len(temporadas),
        }

    def get_clasificacion_casa(
        self, temporada: str | None = None
    ) -> dict[str, Any]:
        """Clasificación considerando solo partidos como local."""
        df = _df(self.repository)
        d = df.copy()
        if temporada:
            d = d[d["temporada"].astype(str) == str(temporada)]
        d = _clean_numeric(d, ["goles_local", "goles_visitante"])
        d["resultado_final"] = d["resultado_final"].astype(str).str.upper()
        filas = []
        for _, r in d.iterrows():
            local = str(r["equipo_local"])
            gl = int(r["goles_local"]) if pd.notna(r["goles_local"]) else 0
            gv = int(r["goles_visitante"]) if pd.notna(r["goles_visitante"]) else 0
            res = str(r["resultado_final"]).upper()
            filas.append(
                {
                    "equipo": local,
                    "jugados": 1,
                    "victorias": int(res == "H"),
                    "empates": int(res == "D"),
                    "derrotas": int(res == "A"),
                    "goles_favor": gl,
                    "goles_contra": gv,
                    "puntos": 3 if res == "H" else 1 if res == "D" else 0,
                }
            )
        tabla = _tabla_puntos(filas)
        return {
            "ambito": "casa",
            "temporada": temporada or "todas",
            "equipos": int(len(tabla)),
            "data": tabla.to_dict(orient="records"),
        }

    def get_clasificacion_fuera(
        self, temporada: str | None = None
    ) -> dict[str, Any]:
        """Clasificación considerando solo partidos como visitante."""
        df = _df(self.repository)
        d = df.copy()
        if temporada:
            d = d[d["temporada"].astype(str) == str(temporada)]
        d = _clean_numeric(d, ["goles_local", "goles_visitante"])
        d["resultado_final"] = d["resultado_final"].astype(str).str.upper()
        filas = []
        for _, r in d.iterrows():
            visitante = str(r["equipo_visitante"])
            gl = int(r["goles_local"]) if pd.notna(r["goles_local"]) else 0
            gv = int(r["goles_visitante"]) if pd.notna(r["goles_visitante"]) else 0
            res = str(r["resultado_final"]).upper()
            filas.append(
                {
                    "equipo": visitante,
                    "jugados": 1,
                    "victorias": int(res == "A"),
                    "empates": int(res == "D"),
                    "derrotas": int(res == "H"),
                    "goles_favor": gv,
                    "goles_contra": gl,
                    "puntos": 3 if res == "A" else 1 if res == "D" else 0,
                }
            )
        tabla = _tabla_puntos(filas)
        return {
            "ambito": "fuera",
            "temporada": temporada or "todas",
            "equipos": int(len(tabla)),
            "data": tabla.to_dict(orient="records"),
        }

    # ------------------------------------------------------------------
    # Estadísticas y racha de un equipo
    # ------------------------------------------------------------------
    def get_team_stats_extended(
        self, team: str, temporada: str | None = None, last_n: int | None = None
    ) -> dict[str, Any]:
        """Estadísticas completas de un equipo: resultados, goles, xG, tiros, tarjetas, corners."""
        df = _df(self.repository)
        d = df.copy()
        if temporada:
            d = d[d["temporada"].astype(str) == str(temporada)]
        d = _clean_numeric(d, ALLOWED_STAT_COLS + ["goles_local", "goles_visitante"])
        mask = (
            d["equipo_local"].astype(str).str.contains(team, case=False, na=False)
            | d["equipo_visitante"].astype(str).str.contains(team, case=False, na=False)
        )
        d = d[mask].copy()
        if last_n:
            d = d.sort_values("fecha_partido").tail(int(last_n))

        played = len(d)
        wins = draws = losses = 0
        gf = ga = xgf = xga = 0
        shots_for = shots_against = 0
        sot_for = sot_against = 0
        corners_for = corners_against = 0
        cards_for = cards_against = 0
        clean_sheets = 0
        failed_score = 0

        for _, r in d.iterrows():
            local = str(r["equipo_local"]).lower() == str(team).lower()
            gl = int(r["goles_local"])
            gv = int(r["goles_visitante"])
            xgl = float(r.get("goles_esperados_local", 0) or 0)
            xgv = float(r.get("goles_esperados_visitante", 0) or 0)
            res = str(r["resultado_final"]).upper()

            if local:
                gf += gl
                ga += gv
                xgf += xgl
                xga += xgv
                shots_for += int(r.get("tiros_local", 0) or 0)
                shots_against += int(r.get("tiros_visitante", 0) or 0)
                sot_for += int(r.get("tiros_a_puerta_local", 0) or 0)
                sot_against += int(r.get("tiros_a_puerta_visitante", 0) or 0)
                corners_for += int(r.get("corners_local", 0) or 0)
                corners_against += int(r.get("corners_visitante", 0) or 0)
                cards_for += int(r.get("tarjetas_amarillas_local", 0) or 0) + int(
                    r.get("tarjetas_rojas_local", 0) or 0
                )
                cards_against += int(r.get("tarjetas_amarillas_visitante", 0) or 0) + int(
                    r.get("tarjetas_rojas_visitante", 0) or 0
                )
                if gv == 0:
                    clean_sheets += 1
                if gl == 0:
                    failed_score += 1
                if res == "H":
                    wins += 1
                elif res == "D":
                    draws += 1
                else:
                    losses += 1
            else:
                gf += gv
                ga += gl
                xgf += xgv
                xga += xgl
                shots_for += int(r.get("tiros_visitante", 0) or 0)
                shots_against += int(r.get("tiros_local", 0) or 0)
                sot_for += int(r.get("tiros_a_puerta_visitante", 0) or 0)
                sot_against += int(r.get("tiros_a_puerta_local", 0) or 0)
                corners_for += int(r.get("corners_visitante", 0) or 0)
                corners_against += int(r.get("corners_local", 0) or 0)
                cards_for += int(r.get("tarjetas_amarillas_visitante", 0) or 0) + int(
                    r.get("tarjetas_rojas_visitante", 0) or 0
                )
                cards_against += int(r.get("tarjetas_amarillas_local", 0) or 0) + int(
                    r.get("tarjetas_rojas_local", 0) or 0
                )
                if gl == 0:
                    clean_sheets += 1
                if gv == 0:
                    failed_score += 1
                if res == "A":
                    wins += 1
                elif res == "D":
                    draws += 1
                else:
                    losses += 1

        return {
            "team": team,
            "matches": played,
            "wins": wins,
            "draws": draws,
            "losses": losses,
            "win_rate": round(wins / played, 3) if played else 0.0,
            "goals_for": gf,
            "goals_against": ga,
            "goal_difference": gf - ga,
            "avg_goals_for": round(gf / played, 3) if played else 0.0,
            "avg_goals_against": round(ga / played, 3) if played else 0.0,
            "xg_for": round(xgf, 3),
            "xg_against": round(xga, 3),
            "avg_xg_for": round(xgf / played, 3) if played else 0.0,
            "avg_xg_against": round(xga / played, 3) if played else 0.0,
            "shots_for": shots_for,
            "shots_against": shots_against,
            "shots_on_target_for": sot_for,
            "shots_on_target_against": sot_against,
            "corners_for": corners_for,
            "corners_against": corners_against,
            "cards_for": cards_for,
            "cards_against": cards_against,
            "clean_sheets": clean_sheets,
            "failed_to_score": failed_score,
        }

    def get_formulario(
        self, team: str, temporada: str | None = None, last_n: int = 5
    ) -> dict[str, Any]:
        """Últimos resultados y racha (V/E/D) de un equipo."""
        df = _df(self.repository)
        d = df.copy()
        if temporada:
            d = d[d["temporada"].astype(str) == str(temporada)]
        mask = (
            d["equipo_local"].astype(str).str.contains(team, case=False, na=False)
            | d["equipo_visitante"].astype(str).str.contains(team, case=False, na=False)
        )
        d = d[mask].sort_values("fecha_partido").tail(int(last_n)).copy()

        resultados = []
        for _, r in d.iterrows():
            local = str(r["equipo_local"]).lower() == str(team).lower()
            gl = int(r["goles_local"]) if pd.notna(r["goles_local"]) else 0
            gv = int(r["goles_visitante"]) if pd.notna(r["goles_visitante"]) else 0
            res = str(r["resultado_final"]).upper()
            if local:
                resultados.append(
                    {
                        "fecha": str(r["fecha_partido"]),
                        "rival": str(r["equipo_visitante"]),
                        "local": True,
                        "goles_favor": gl,
                        "goles_contra": gv,
                        "resultado": "V" if res == "H" else "E" if res == "D" else "D",
                    }
                )
            else:
                resultados.append(
                    {
                        "fecha": str(r["fecha_partido"]),
                        "rival": str(r["equipo_local"]),
                        "local": False,
                        "goles_favor": gv,
                        "goles_contra": gl,
                        "resultado": "V" if res == "A" else "E" if res == "D" else "D",
                    }
                )

        racha = "".join(x["resultado"] for x in resultados)
        return {
            "team": team,
            "partidos": len(resultados),
            "victorias": racha.count("V"),
            "empates": racha.count("E"),
            "derrotas": racha.count("D"),
            "racha": racha,
            "data": resultados,
        }

    def get_head_to_head(
        self, team1: str, team2: str, limit: int = 10
    ) -> dict[str, Any]:
        """Enfrentamientos directos entre dos equipos con resultados."""
        df = _df(self.repository)
        mask = (
            (
                df["equipo_local"].astype(str).str.contains(team1, case=False, na=False)
                & df["equipo_visitante"].astype(str).str.contains(
                    team2, case=False, na=False
                )
            )
            | (
                df["equipo_local"].astype(str).str.contains(team2, case=False, na=False)
                & df["equipo_visitante"].astype(str).str.contains(
                    team1, case=False, na=False
                )
            )
        )
        d = df[mask].sort_values("fecha_partido").tail(int(limit))
        data = []
        for _, r in d.iterrows():
            gl = int(r["goles_local"]) if pd.notna(r["goles_local"]) else 0
            gv = int(r["goles_visitante"]) if pd.notna(r["goles_visitante"]) else 0
            data.append(
                {
                    "fecha": str(r["fecha_partido"]),
                    "local": str(r["equipo_local"]),
                    "visitante": str(r["equipo_visitante"]),
                    "goles_local": gl,
                    "goles_visitante": gv,
                    "resultado_final": str(r["resultado_final"]),
                    "total_goles": gl + gv,
                }
            )
        return {"matches": int(len(d)), "data": data}

    def get_trend_goles(
        self, team: str, temporada: str | None = None, last_n: int = 10
    ) -> dict[str, Any]:
        """Promedio de goles a favor y en contra de los últimos N partidos."""
        df = _df(self.repository)
        d = df.copy()
        if temporada:
            d = d[d["temporada"].astype(str) == str(temporada)]
        mask = (
            d["equipo_local"].astype(str).str.contains(team, case=False, na=False)
            | d["equipo_visitante"].astype(str).str.contains(team, case=False, na=False)
        )
        d = d[mask].sort_values("fecha_partido").tail(int(last_n)).copy()
        d["goles_favor"] = d.apply(
            lambda r: (
                r["goles_local"]
                if str(r["equipo_local"]).lower() == str(team).lower()
                else r["goles_visitante"]
            ),
            axis=1,
        )
        d["goles_contra"] = d.apply(
            lambda r: (
                r["goles_visitante"]
                if str(r["equipo_local"]).lower() == str(team).lower()
                else r["goles_local"]
            ),
            axis=1,
        )
        n = len(d)
        return {
            "team": team,
            "partidos": n,
            "goles_favor_total": int(d["goles_favor"].sum()),
            "goles_contra_total": int(d["goles_contra"].sum()),
            "goles_favor_media": round(float(d["goles_favor"].mean()), 3) if n else 0.0,
            "goles_contra_media": round(float(d["goles_contra"].mean()), 3) if n else 0.0,
        }

    # ------------------------------------------------------------------
    # Mercados de apuestas / métricas de partido
    # ------------------------------------------------------------------
    def get_over_under_stats(
        self, linea: float = 2.5, temporada: str | None = None, last_n: int | None = None
    ) -> dict[str, Any]:
        """Proporción de partidos con más/menos de X goles en total (línea por defecto 2.5)."""
        df = _df(self.repository)
        d = df.copy()
        if temporada:
            d = d[d["temporada"].astype(str) == str(temporada)]
        d = _clean_numeric(d, ["goles_local", "goles_visitante"])
        d["total_goles"] = d["goles_local"] + d["goles_visitante"]
        if last_n:
            d = d.sort_values("fecha_partido").tail(int(last_n))
        total = len(d)
        over = int((d["total_goles"] > linea).sum())
        under = int((d["total_goles"] <= linea).sum())
        return {
            "linea": float(linea),
            "temporada": temporada or "todas",
            "partidos": total,
            "over": over,
            "under": under,
            "pct_over": round(over / total, 3) if total else 0.0,
            "pct_under": round(under / total, 3) if total else 0.0,
            "goles_media": round(float(d["total_goles"].mean()), 3) if total else 0.0,
        }

    def get_ambos_marcan_stats(
        self, temporada: str | None = None, last_n: int | None = None
    ) -> dict[str, Any]:
        """Proporción de partidos en los que ambos equipos marcan (BTTS)."""
        df = _df(self.repository)
        d = df.copy()
        if temporada:
            d = d[d["temporada"].astype(str) == str(temporada)]
        d = _clean_numeric(d, ["goles_local", "goles_visitante"])
        if last_n:
            d = d.sort_values("fecha_partido").tail(int(last_n))
        total = len(d)
        btts = int(((d["goles_local"] > 0) & (d["goles_visitante"] > 0)).sum())
        no_btts = total - btts
        return {
            "temporada": temporada or "todas",
            "partidos": total,
            "ambos_marcan": btts,
            "no_ambos_marcan": no_btts,
            "pct_ambos_marcan": round(btts / total, 3) if total else 0.0,
            "pct_no_ambos_marcan": round(no_btts / total, 3) if total else 0.0,
        }

    def get_porteria_cero_stats(
        self, temporada: str | None = None, last_n: int | None = None
    ) -> dict[str, Any]:
        """Proporción de partidos con al menos una portería a cero."""
        df = _df(self.repository)
        d = df.copy()
        if temporada:
            d = d[d["temporada"].astype(str) == str(temporada)]
        d = _clean_numeric(d, ["goles_local", "goles_visitante"])
        if last_n:
            d = d.sort_values("fecha_partido").tail(int(last_n))
        total = len(d)
        cs = int(((d["goles_local"] == 0) | (d["goles_visitante"] == 0)).sum())
        no_cs = total - cs
        return {
            "temporada": temporada or "todas",
            "partidos": total,
            "porteria_cero": cs,
            "sin_porteria_cero": no_cs,
            "pct_porteria_cero": round(cs / total, 3) if total else 0.0,
            "pct_sin_porteria_cero": round(no_cs / total, 3) if total else 0.0,
        }

    def get_resultado_1x2_distribucion(
        self, temporada: str | None = None, last_n: int | None = None
    ) -> dict[str, Any]:
        """Distribución de resultados 1X2 (local wins / draws / away wins)."""
        df = _df(self.repository)
        d = df.copy()
        if temporada:
            d = d[d["temporada"].astype(str) == str(temporada)]
        if last_n:
            d = d.sort_values("fecha_partido").tail(int(last_n))
        total = len(d)
        res = d["resultado_final"].astype(str).str.upper()
        home = int((res == "H").sum())
        draw = int((res == "D").sum())
        away = int((res == "A").sum())
        return {
            "temporada": temporada or "todas",
            "partidos": total,
            "local_gana": home,
            "empate": draw,
            "visitante_gana": away,
            "pct_local": round(home / total, 3) if total else 0.0,
            "pct_empate": round(draw / total, 3) if total else 0.0,
            "pct_visitante": round(away / total, 3) if total else 0.0,
        }

    def get_xg_stats(
        self, temporada: str | None = None, last_n: int | None = None
    ) -> dict[str, Any]:
        """Estadísticas de expected goals (xG) a favor y en contra de la liga."""
        df = _df(self.repository)
        d = df.copy()
        if temporada:
            d = d[d["temporada"].astype(str) == str(temporada)]
        d = _clean_numeric(d, ["goles_esperados_local", "goles_esperados_visitante"])
        if last_n:
            d = d.sort_values("fecha_partido").tail(int(last_n))
        total = len(d)
        xgl = float(d["goles_esperados_local"].sum())
        xgv = float(d["goles_esperados_visitante"].sum())
        return {
            "temporada": temporada or "todas",
            "partidos": total,
            "xg_local_total": round(xgl, 3),
            "xg_visitante_total": round(xgv, 3),
            "xg_total": round(xgl + xgv, 3),
            "xg_media_por_partido": round((xgl + xgv) / total, 3) if total else 0.0,
        }

    def get_tiros_stats(
        self, temporada: str | None = None, last_n: int | None = None
    ) -> dict[str, Any]:
        """Estadísticas de tiros y tiros a puerta de la liga."""
        df = _df(self.repository)
        d = df.copy()
        if temporada:
            d = d[d["temporada"].astype(str) == str(temporada)]
        d = _clean_numeric(
            d,
            [
                "tiros_local",
                "tiros_visitante",
                "tiros_a_puerta_local",
                "tiros_a_puerta_visitante",
            ],
        )
        if last_n:
            d = d.sort_values("fecha_partido").tail(int(last_n))
        total = len(d)
        tiros = float(d["tiros_local"].sum() + d["tiros_visitante"].sum())
        puerta = float(d["tiros_a_puerta_local"].sum() + d["tiros_a_puerta_visitante"].sum())
        return {
            "temporada": temporada or "todas",
            "partidos": total,
            "tiros_total": int(tiros),
            "tiros_a_puerta_total": int(puerta),
            "tiros_media_por_partido": round(tiros / total, 3) if total else 0.0,
            "tiros_a_puerta_media_por_partido": round(puerta / total, 3) if total else 0.0,
            "precision_tiros": round(puerta / tiros, 3) if tiros else 0.0,
        }

    def get_tarjetas_stats(
        self, temporada: str | None = None, last_n: int | None = None
    ) -> dict[str, Any]:
        """Estadísticas de tarjetas amarillas y rojas de la liga."""
        df = _df(self.repository)
        d = df.copy()
        if temporada:
            d = d[d["temporada"].astype(str) == str(temporada)]
        d = _clean_numeric(
            d,
            [
                "tarjetas_amarillas_local",
                "tarjetas_amarillas_visitante",
                "tarjetas_rojas_local",
                "tarjetas_rojas_visitante",
            ],
        )
        if last_n:
            d = d.sort_values("fecha_partido").tail(int(last_n))
        total = len(d)
        amarillas = float(
            d["tarjetas_amarillas_local"].sum() + d["tarjetas_amarillas_visitante"].sum()
        )
        rojas = float(
            d["tarjetas_rojas_local"].sum() + d["tarjetas_rojas_visitante"].sum()
        )
        return {
            "temporada": temporada or "todas",
            "partidos": total,
            "amarillas_total": int(amarillas),
            "rojas_total": int(rojas),
            "amarillas_media_por_partido": round(amarillas / total, 3) if total else 0.0,
            "rojas_media_por_partido": round(rojas / total, 3) if total else 0.0,
        }

    def get_corners_stats(
        self, temporada: str | None = None, last_n: int | None = None
    ) -> dict[str, Any]:
        """Estadísticas de corners de la liga."""
        df = _df(self.repository)
        d = df.copy()
        if temporada:
            d = d[d["temporada"].astype(str) == str(temporada)]
        d = _clean_numeric(d, ["corners_local", "corners_visitante"])
        if last_n:
            d = d.sort_values("fecha_partido").tail(int(last_n))
        total = len(d)
        corners = float(d["corners_local"].sum() + d["corners_visitante"].sum())
        return {
            "temporada": temporada or "todas",
            "partidos": total,
            "corners_total": int(corners),
            "corners_media_por_partido": round(corners / total, 3) if total else 0.0,
        }

    # ------------------------------------------------------------------
    # Comparaciones y resúmenes
    # ------------------------------------------------------------------
    def compare_teams_extended(
        self, team1: str, team2: str, temporada: str | None = None, last_n: int | None = None
    ) -> dict[str, Any]:
        """Compara estadísticas extendidas de dos equipos."""
        return {
            "team1": self.get_team_stats_extended(team1, temporada=temporada, last_n=last_n),
            "team2": self.get_team_stats_extended(team2, temporada=temporada, last_n=last_n),
        }

    def get_resumen_liga(
        self, temporada: str | None = None
    ) -> dict[str, Any]:
        """Resumen general de la liga: partidos, goles, 1x2, BTTS, portería a cero, xG."""
        df = _df(self.repository)
        d = df.copy()
        if temporada:
            d = d[d["temporada"].astype(str) == str(temporada)]
        d = _clean_numeric(
            d,
            [
                "goles_local",
                "goles_visitante",
                "goles_esperados_local",
                "goles_esperados_visitante",
                "tiros_local",
                "tiros_visitante",
            ],
        )
        total = len(d)
        res = d["resultado_final"].astype(str).str.upper()
        total_goles = int(d["goles_local"].sum() + d["goles_visitante"].sum())
        xgl = float(d["goles_esperados_local"].sum())
        xgv = float(d["goles_esperados_visitante"].sum())
        tiros = float(d["tiros_local"].sum() + d["tiros_visitante"].sum())
        return {
            "temporada": temporada or "todas",
            "partidos": total,
            "goles_total": total_goles,
            "goles_media_por_partido": round(total_goles / total, 3) if total else 0.0,
            "local_gana": int((res == "H").sum()),
            "empate": int((res == "D").sum()),
            "visitante_gana": int((res == "A").sum()),
            "xg_local_total": round(xgl, 3),
            "xg_visitante_total": round(xgv, 3),
            "xg_total": round(xgl + xgv, 3),
            "tiros_total": int(tiros),
            "tiros_media_por_partido": round(tiros / total, 3) if total else 0.0,
        }

    def get_top_equipos_por_metrica(
        self,
        metrica: str = "puntos",
        temporada: str | None = None,
        top_n: int = 5,
    ) -> dict[str, Any]:
        """Devuelve los N mejores equipos por una métrica de la clasificación."""
        tabla = self.get_clasificacion(temporada=temporada)
        data = tabla["data"]
        if metrica not in ("puntos", "goles_favor", "goles_contra", "diferencia_goles", "jugados"):
            return {"error": f"Métrica no válida: {metrica}"}
        ascending = metrica == "goles_contra"
        ordenada = sorted(data, key=lambda x: x.get(metrica, 0), reverse=not ascending)
        return {
            "metrica": metrica,
            "temporada": temporada or "todas",
            "top_n": int(top_n),
            "data": ordenada[: int(top_n)],
        }

    def get_peores_equipos_por_metrica(
        self,
        metrica: str = "goles_contra",
        temporada: str | None = None,
        top_n: int = 5,
    ) -> dict[str, Any]:
        """Devuelve los N equipos con peores valores en una métrica (más goles en contra, etc.)."""
        tabla = self.get_clasificacion(temporada=temporada)
        data = tabla["data"]
        if metrica not in ("puntos", "goles_favor", "goles_contra", "diferencia_goles", "jugados"):
            return {"error": f"Métrica no válida: {metrica}"}
        reverse = metrica in ("puntos", "goles_favor", "diferencia_goles")
        ordenada = sorted(data, key=lambda x: x.get(metrica, 0), reverse=reverse)
        return {
            "metrica": metrica,
            "temporada": temporada or "todas",
            "top_n": int(top_n),
            "data": ordenada[: int(top_n)],
        }


# ======================================================================
# Wrappers de nivel módulo
# ======================================================================


def get_clasificacion(repository, temporada: str | None = None) -> dict[str, Any]:
    return AdvancedTools(repository).get_clasificacion(temporada=temporada)


def get_temporadas_disponibles(repository) -> dict[str, Any]:
    return AdvancedTools(repository).get_temporadas_disponibles()


def get_clasificacion_casa(repository, temporada: str | None = None) -> dict[str, Any]:
    return AdvancedTools(repository).get_clasificacion_casa(temporada=temporada)


def get_clasificacion_fuera(repository, temporada: str | None = None) -> dict[str, Any]:
    return AdvancedTools(repository).get_clasificacion_fuera(temporada=temporada)


def get_team_stats_extended(repository, team: str, **kwargs) -> dict[str, Any]:
    return AdvancedTools(repository).get_team_stats_extended(team, **kwargs)


def get_formulario(repository, team: str, **kwargs) -> dict[str, Any]:
    return AdvancedTools(repository).get_formulario(team, **kwargs)


def get_head_to_head(repository, team1: str, team2: str, **kwargs) -> dict[str, Any]:
    return AdvancedTools(repository).get_head_to_head(team1, team2, **kwargs)


def get_trend_goles(repository, team: str, **kwargs) -> dict[str, Any]:
    return AdvancedTools(repository).get_trend_goles(team, **kwargs)


def get_over_under_stats(repository, **kwargs) -> dict[str, Any]:
    return AdvancedTools(repository).get_over_under_stats(**kwargs)


def get_ambos_marcan_stats(repository, **kwargs) -> dict[str, Any]:
    return AdvancedTools(repository).get_ambos_marcan_stats(**kwargs)


def get_porteria_cero_stats(repository, **kwargs) -> dict[str, Any]:
    return AdvancedTools(repository).get_porteria_cero_stats(**kwargs)


def get_resultado_1x2_distribucion(repository, **kwargs) -> dict[str, Any]:
    return AdvancedTools(repository).get_resultado_1x2_distribucion(**kwargs)


def get_xg_stats(repository, **kwargs) -> dict[str, Any]:
    return AdvancedTools(repository).get_xg_stats(**kwargs)


def get_tiros_stats(repository, **kwargs) -> dict[str, Any]:
    return AdvancedTools(repository).get_tiros_stats(**kwargs)


def get_tarjetas_stats(repository, **kwargs) -> dict[str, Any]:
    return AdvancedTools(repository).get_tarjetas_stats(**kwargs)


def get_corners_stats(repository, **kwargs) -> dict[str, Any]:
    return AdvancedTools(repository).get_corners_stats(**kwargs)


def compare_teams_extended(repository, team1: str, team2: str, **kwargs) -> dict[str, Any]:
    return AdvancedTools(repository).compare_teams_extended(team1, team2, **kwargs)


def get_resumen_liga(repository, temporada: str | None = None) -> dict[str, Any]:
    return AdvancedTools(repository).get_resumen_liga(temporada=temporada)


def get_top_equipos_por_metrica(repository, **kwargs) -> dict[str, Any]:
    return AdvancedTools(repository).get_top_equipos_por_metrica(**kwargs)


def get_peores_equipos_por_metrica(repository, **kwargs) -> dict[str, Any]:
    return AdvancedTools(repository).get_peores_equipos_por_metrica(**kwargs)


# ======================================================================
# Definiciones de herramientas para el LLM (function calling)
# ======================================================================

ADVANCED_TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "get_temporadas_disponibles",
            "description": "Devuelve la lista de temporadas disponibles en el dataset.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_clasificacion",
            "description": "Tabla de clasificación de LaLiga por temporada (o todas si no se especifica).",
            "parameters": {
                "type": "object",
                "properties": {
                    "temporada": {"type": "string", "description": "Temporada, ej. 2024/2025."}
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_clasificacion_casa",
            "description": "Clasificación considerando solo partidos como local.",
            "parameters": {
                "type": "object",
                "properties": {
                    "temporada": {"type": "string", "description": "Temporada, ej. 2024/2025."}
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_clasificacion_fuera",
            "description": "Clasificación considerando solo partidos como visitante.",
            "parameters": {
                "type": "object",
                "properties": {
                    "temporada": {"type": "string", "description": "Temporada, ej. 2024/2025."}
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_team_stats_extended",
            "description": "Estadísticas completas de un equipo: resultados, goles, xG, tiros, tarjetas, corners, porterías a cero.",
            "parameters": {
                "type": "object",
                "properties": {
                    "team": {"type": "string"},
                    "temporada": {"type": "string"},
                    "last_n": {"type": "integer", "description": "Últimos N partidos."},
                },
                "required": ["team"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_formulario",
            "description": "Últimos resultados y racha (V/E/D) de un equipo.",
            "parameters": {
                "type": "object",
                "properties": {
                    "team": {"type": "string"},
                    "temporada": {"type": "string"},
                    "last_n": {"type": "integer", "description": "Últimos N partidos, por defecto 5."},
                },
                "required": ["team"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_head_to_head",
            "description": "Enfrentamientos directos entre dos equipos con resultados y goles.",
            "parameters": {
                "type": "object",
                "properties": {
                    "team1": {"type": "string"},
                    "team2": {"type": "string"},
                    "limit": {"type": "integer", "description": "Máximo de partidos, por defecto 10."},
                },
                "required": ["team1", "team2"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_trend_goles",
            "description": "Promedio de goles a favor y en contra de los últimos N partidos de un equipo.",
            "parameters": {
                "type": "object",
                "properties": {
                    "team": {"type": "string"},
                    "temporada": {"type": "string"},
                    "last_n": {"type": "integer", "description": "Últimos N partidos, por defecto 10."},
                },
                "required": ["team"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_over_under_stats",
            "description": "Proporción de partidos con más/menos de X goles en total (línea por defecto 2.5).",
            "parameters": {
                "type": "object",
                "properties": {
                    "linea": {"type": "number", "description": "Línea de goles, por defecto 2.5."},
                    "temporada": {"type": "string"},
                    "last_n": {"type": "integer"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_ambos_marcan_stats",
            "description": "Proporción de partidos en los que ambos equipos marcan (BTTS).",
            "parameters": {
                "type": "object",
                "properties": {
                    "temporada": {"type": "string"},
                    "last_n": {"type": "integer"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_porteria_cero_stats",
            "description": "Proporción de partidos con al menos una portería a cero.",
            "parameters": {
                "type": "object",
                "properties": {
                    "temporada": {"type": "string"},
                    "last_n": {"type": "integer"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_resultado_1x2_distribucion",
            "description": "Distribución de resultados 1X2 (local gana / empate / visitante gana).",
            "parameters": {
                "type": "object",
                "properties": {
                    "temporada": {"type": "string"},
                    "last_n": {"type": "integer"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_xg_stats",
            "description": "Estadísticas de expected goals (xG) de la liga.",
            "parameters": {
                "type": "object",
                "properties": {
                    "temporada": {"type": "string"},
                    "last_n": {"type": "integer"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_tiros_stats",
            "description": "Estadísticas de tiros y tiros a puerta de la liga.",
            "parameters": {
                "type": "object",
                "properties": {
                    "temporada": {"type": "string"},
                    "last_n": {"type": "integer"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_tarjetas_stats",
            "description": "Estadísticas de tarjetas amarillas y rojas de la liga.",
            "parameters": {
                "type": "object",
                "properties": {
                    "temporada": {"type": "string"},
                    "last_n": {"type": "integer"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_corners_stats",
            "description": "Estadísticas de corners de la liga.",
            "parameters": {
                "type": "object",
                "properties": {
                    "temporada": {"type": "string"},
                    "last_n": {"type": "integer"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "compare_teams_extended",
            "description": "Compara estadísticas extendidas de dos equipos.",
            "parameters": {
                "type": "object",
                "properties": {
                    "team1": {"type": "string"},
                    "team2": {"type": "string"},
                    "temporada": {"type": "string"},
                    "last_n": {"type": "integer"},
                },
                "required": ["team1", "team2"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_resumen_liga",
            "description": "Resumen general de la liga: partidos, goles, 1X2, xG, tiros.",
            "parameters": {
                "type": "object",
                "properties": {
                    "temporada": {"type": "string", "description": "Temporada, ej. 2024/2025."}
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_top_equipos_por_metrica",
            "description": "Los N mejores equipos por una métrica de la clasificación.",
            "parameters": {
                "type": "object",
                "properties": {
                    "metrica": {
                        "type": "string",
                        "description": "puntos, goles_favor, goles_contra, diferencia_goles, jugados.",
                    },
                    "temporada": {"type": "string"},
                    "top_n": {"type": "integer", "description": "Número de equipos, por defecto 5."},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_peores_equipos_por_metrica",
            "description": "Los N equipos con peores valores en una métrica (más goles en contra, etc.).",
            "parameters": {
                "type": "object",
                "properties": {
                    "metrica": {
                        "type": "string",
                        "description": "puntos, goles_favor, goles_contra, diferencia_goles, jugados.",
                    },
                    "temporada": {"type": "string"},
                    "top_n": {"type": "integer", "description": "Número de equipos, por defecto 5."},
                },
                "required": [],
            },
        },
    },
]
