from __future__ import annotations

from typing import Any

import pandas as pd


ALLOWED_COLUMNS = None  # resolved at runtime from dataframe
DEFAULT_LIMIT = 50
MAX_LIMIT = 200


def _df(repository) -> pd.DataFrame:
    if hasattr(repository, "get_all"):
        return repository.get_all().copy()
    if isinstance(repository, pd.DataFrame):
        return repository.copy()
    raise TypeError("Se esperaba un repositorio con get_all() o un DataFrame")


class DataTools:
    def __init__(self, repository):
        self.repository = repository

    def get_dataset_info(self) -> dict[str, Any]:
        df = _df(self.repository)
        return {
            "rows": int(len(df)),
            "columns": list(df.columns),
            "dtypes": {str(c): str(t) for c, t in df.dtypes.items()},
            "sample": df.head(3).to_dict(orient="records"),
        }

    def query_matches(
        self,
        equipo_local: str | None = None,
        equipo_visitante: str | None = None,
        temporada: str | None = None,
        fecha_desde: str | None = None,
        fecha_hasta: str | None = None,
        resultado: str | None = None,
        columns: list[str] | None = None,
        sort_by: str | None = None,
        ascending: bool = True,
        limit: int = DEFAULT_LIMIT,
        aggregate: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        df = _df(self.repository)
        # filters
        if equipo_local:
            df = df[df["equipo_local"].astype(str).str.contains(equipo_local, case=False, na=False)]
        if equipo_visitante:
            df = df[df["equipo_visitante"].astype(str).str.contains(equipo_visitante, case=False, na=False)]
        if temporada:
            df = df[df["temporada"].astype(str) == str(temporada)]
        if fecha_desde:
            df = df[pd.to_datetime(df["fecha_partido"], errors="coerce") >= pd.to_datetime(fecha_desde)]
        if fecha_hasta:
            df = df[pd.to_datetime(df["fecha_partido"], errors="coerce") <= pd.to_datetime(fecha_hasta)]
        if resultado:
            df = df[df["resultado_final"].astype(str).str.upper() == str(resultado).upper()]

        # columns validation
        if columns:
            invalid = [c for c in columns if c not in df.columns and c not in _df(self.repository).columns]
            # validate against original schema
            original_cols = list(_df(self.repository).columns)
            invalid = [c for c in columns if c not in original_cols]
            if invalid:
                raise ValueError(f"Columnas no permitidas: {invalid}")
            df = df[columns]

        if sort_by:
            if sort_by not in df.columns:
                raise ValueError(f"Columna de orden no válida: {sort_by}")
            df = df.sort_values(sort_by, ascending=ascending)

        limit = max(1, min(int(limit or DEFAULT_LIMIT), MAX_LIMIT))

        if aggregate:
            group_by = aggregate.get("group_by", [])
            metrics = aggregate.get("metrics", [])
            if not group_by:
                raise ValueError("aggregate requiere group_by")
            for c in group_by:
                if c not in df.columns:
                    raise ValueError(f"Columna de agrupación no válida: {c}")
            agg_dict = {}
            for m in metrics:
                # format: "column:func"
                if ":" in m:
                    col, func = m.split(":", 1)
                    if col not in df.columns:
                        raise ValueError(f"Columna de agregación no válida: {col}")
                    agg_dict.setdefault(col, []).append(func)
            grouped = df.groupby(group_by).agg(agg_dict) if agg_dict else df.groupby(group_by).size().to_frame("count")
            grouped = grouped.reset_index()
            records = grouped.head(limit).to_dict(orient="records")
            return {"rows": int(len(grouped)), "data": records}

        records = df.head(limit).to_dict(orient="records")
        return {"rows": int(len(df)), "limit": limit, "data": records}

    def get_team_stats(
        self,
        team: str,
        temporada: str | None = None,
        last_n: int | None = None,
    ) -> dict[str, Any]:
        df = _df(self.repository)
        if temporada:
            df = df[df["temporada"].astype(str) == str(temporada)]
        mask = (df["equipo_local"].astype(str).str.contains(team, case=False, na=False)) | (
            df["equipo_visitante"].astype(str).str.contains(team, case=False, na=False)
        )
        df = df[mask].copy()
        if last_n:
            df = df.sort_values("fecha_partido").tail(int(last_n))

        played = len(df)
        wins = draws = losses = 0
        gf = ga = 0
        clean_sheets = 0
        for _, r in df.iterrows():
            local = str(r["equipo_local"]).lower() == str(team).lower()
            gl = int(r["goles_local"])
            gv = int(r["goles_visitante"])
            if local:
                gf += gl
                ga += gv
                if gv == 0:
                    clean_sheets += 1
                res = r["resultado_final"]
                if res == "H":
                    wins += 1
                elif res == "D":
                    draws += 1
                else:
                    losses += 1
            else:
                gf += gv
                ga += gl
                if gl == 0:
                    clean_sheets += 1
                res = r["resultado_final"]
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
            "goals_for": gf,
            "goals_against": ga,
            "goal_difference": gf - ga,
            "avg_goals_for": (gf / played) if played else 0.0,
            "avg_goals_against": (ga / played) if played else 0.0,
            "clean_sheets": clean_sheets,
            "win_rate": (wins / played) if played else 0.0,
        }

    def compare_teams(
        self,
        team1: str,
        team2: str,
        temporada: str | None = None,
        last_n: int | None = None,
    ) -> dict[str, Any]:
        s1 = self.get_team_stats(team1, temporada=temporada, last_n=last_n)
        s2 = self.get_team_stats(team2, temporada=temporada, last_n=last_n)
        return {"team1": s1, "team2": s2}

    def get_head_to_head(
        self,
        team1: str,
        team2: str,
        limit: int = 10,
    ) -> dict[str, Any]:
        df = _df(self.repository)
        mask = (
            ((df["equipo_local"].astype(str).str.contains(team1, case=False, na=False)) &
              (df["equipo_visitante"].astype(str).str.contains(team2, case=False, na=False))) |
            ((df["equipo_local"].astype(str).str.contains(team2, case=False, na=False)) &
              (df["equipo_visitante"].astype(str).str.contains(team1, case=False, na=False)))
        )
        df = df[mask].sort_values("fecha_partido").tail(int(limit))
        return {"matches": int(len(df)), "data": df.to_dict(orient="records")}

    def get_team_matches(
        self,
        team: str,
        limit: int = 10,
        temporada: str | None = None,
    ) -> dict[str, Any]:
        df = _df(self.repository)
        if temporada:
            df = df[df["temporada"].astype(str) == str(temporada)]
        mask = (df["equipo_local"].astype(str).str.contains(team, case=False, na=False)) | (
            df["equipo_visitante"].astype(str).str.contains(team, case=False, na=False)
        )
        df = df[mask].sort_values("fecha_partido").tail(int(limit))
        return {"matches": int(len(df)), "data": df.to_dict(orient="records")}


# module-level convenience wrappers
def get_dataset_info(repository) -> dict[str, Any]:
    return DataTools(repository).get_dataset_info()


def query_matches(repository, **kwargs) -> dict[str, Any]:
    return DataTools(repository).query_matches(**kwargs)


def get_team_stats(repository, team, **kwargs) -> dict[str, Any]:
    return DataTools(repository).get_team_stats(team, **kwargs)


def compare_teams(repository, team1, team2, **kwargs) -> dict[str, Any]:
    return DataTools(repository).compare_teams(team1, team2, **kwargs)


def get_head_to_head(repository, team1, team2, **kwargs) -> dict[str, Any]:
    return DataTools(repository).get_head_to_head(team1, team2, **kwargs)


def get_team_matches(repository, team, **kwargs) -> dict[str, Any]:
    return DataTools(repository).get_team_matches(team, **kwargs)


DATA_TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "get_dataset_info",
            "description": "Devuelve columnas, tipos y descripción de los datos disponibles.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "query_matches",
            "description": "Consulta partidos con filtros controlados.",
            "parameters": {
                "type": "object",
                "properties": {
                    "equipo_local": {"type": "string"},
                    "equipo_visitante": {"type": "string"},
                    "temporada": {"type": "string"},
                    "fecha_desde": {"type": "string"},
                    "fecha_hasta": {"type": "string"},
                    "resultado": {"type": "string", "enum": ["H", "D", "A"]},
                    "columns": {"type": "array", "items": {"type": "string"}},
                    "sort_by": {"type": "string"},
                    "ascending": {"type": "boolean"},
                    "limit": {"type": "integer"},
                    "aggregate": {"type": "object"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_team_stats",
            "description": "Calcula estadísticas de un equipo.",
            "parameters": {
                "type": "object",
                "properties": {
                    "team": {"type": "string"},
                    "temporada": {"type": "string"},
                    "last_n": {"type": "integer"},
                },
                "required": ["team"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "compare_teams",
            "description": "Compara estadísticas de dos equipos.",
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
            "name": "get_head_to_head",
            "description": "Consulta enfrentamientos directos entre dos equipos.",
            "parameters": {
                "type": "object",
                "properties": {
                    "team1": {"type": "string"},
                    "team2": {"type": "string"},
                    "limit": {"type": "integer"},
                },
                "required": ["team1", "team2"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_team_matches",
            "description": "Devuelve los últimos partidos de un equipo.",
            "parameters": {
                "type": "object",
                "properties": {
                    "team": {"type": "string"},
                    "limit": {"type": "integer"},
                    "temporada": {"type": "string"},
                },
                "required": ["team"],
            },
        },
    },
]
