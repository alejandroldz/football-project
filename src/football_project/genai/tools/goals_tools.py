from __future__ import annotations

from typing import Any


class GoalsTools:
    """Predicciones del modelo de goles para los próximos partidos."""

    def __init__(self, predictor, next_repository):
        self.predictor = predictor
        self.next_repository = next_repository

    def _predecir(self, row) -> dict[str, Any]:
        return self.predictor.predict(row).model_dump(mode="json")

    def predict_goals(
        self, local: str, visitante: str, fecha: str | None = None
    ) -> dict[str, Any]:
        df = self.next_repository.get()
        mask = df["equipo_local"].astype(str).str.contains(
            local, case=False, regex=False, na=False
        ) & df["equipo_visitante"].astype(str).str.contains(
            visitante, case=False, regex=False, na=False
        )
        if fecha:
            mask = mask & (df["fecha_partido"].astype(str) == str(fecha))
        candidatos = df[mask]
        if candidatos.empty:
            return {"error": "No se encontró un próximo partido con esos equipos."}
        if len(candidatos) > 1:
            return {
                "multiple": True,
                "candidates": candidatos[
                    ["equipo_local", "equipo_visitante", "fecha_partido"]
                ].to_dict(orient="records"),
            }
        try:
            return self._predecir(candidatos.iloc[0])
        except ValueError as exc:
            return {"error": str(exc)}

    def list_next_matches_goals(self, limit: int = 10) -> dict[str, Any]:
        df = self.next_repository.get(limite=max(1, min(int(limit), 20)))
        partidos = []
        for _, row in df.iterrows():
            try:
                partidos.append(self._predecir(row))
            except ValueError:
                continue  # un partido incompleto no rompe el resto
        return {"count": len(partidos), "matches": partidos}


GOALS_TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "predict_goals",
            "description": "Predicción de goles de un próximo partido: marcadores probables y probabilidades de más/menos goles.",
            "parameters": {
                "type": "object",
                "properties": {
                    "local": {"type": "string"},
                    "visitante": {"type": "string"},
                    "fecha": {"type": "string"},
                },
                "required": ["local", "visitante"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_next_matches_goals",
            "description": "Predicción de goles (marcadores probables y más/menos) de los próximos partidos.",
            "parameters": {
                "type": "object",
                "properties": {"limit": {"type": "integer"}},
                "required": [],
            },
        },
    },
]
