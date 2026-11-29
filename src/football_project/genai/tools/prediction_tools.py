from __future__ import annotations

from typing import Any

import pandas as pd

from football_project.ml_1x2.predictors.match_predictor import MatchPredictor
from football_project.repositories.interfaces.next_matches_repository import (
    NextMatchesRepository,
)


class PredictionTools:
    def __init__(self, predictor, next_repository=None):
        self.predictor = predictor
        self.next_repository = next_repository

    def get_model_metrics(self) -> dict[str, Any]:
        manifest = self.predictor.manifest
        return {
            "name": manifest.get("name"),
            "version": manifest.get("version"),
            "model_type": manifest.get("model_type"),
            "metrics": manifest.get("metrics", {}),
            "feature_columns_count": len(manifest.get("feature_columns", [])),
        }

    def predict_match(
        self,
        local: str,
        visitante: str,
        fecha: str | None = None,
    ) -> dict[str, Any]:
        if self.next_repository is None:
            return {"error": "No hay repositorio de próximos partidos disponible."}
        df = self.next_repository.get()
        mask = df["equipo_local"].astype(str).str.contains(local, case=False, na=False) & df[
            "equipo_visitante"
        ].astype(str).str.contains(visitante, case=False, na=False)
        if fecha:
            mask = mask & (df["fecha_partido"].astype(str) == str(fecha))
        candidates = df[mask]
        if candidates.empty:
            return {
                "error": "No se encontró un próximo partido con esos equipos.",
                "available": df[["equipo_local", "equipo_visitante", "fecha_partido"]]
                .head(20)
                .to_dict(orient="records"),
            }
        if len(candidates) > 1:
            return {
                "multiple": True,
                "candidates": candidates[
                    ["equipo_local", "equipo_visitante", "fecha_partido"]
                ].to_dict(orient="records"),
            }
        row = candidates.iloc[0]
        # validate features
        modelo = getattr(self.predictor, "modelo", lambda _: self.predictor)(row)
        expected = modelo.manifest["feature_columns"]
        missing = [c for c in expected if c not in row.index or pd.isna(row.get(c))]
        if missing:
            return {
                "error": "Faltan características necesarias para predecir.",
                "missing_features": missing,
                "reliable": False,
            }
        prediction = self.predictor.predict(row)
        return {
            "local": prediction.local,
            "visitante": prediction.visitante,
            "fecha": str(prediction.fecha),
            "probabilidad_local": float(prediction.probabilidad_local),
            "probabilidad_empate": float(prediction.probabilidad_empate),
            "probabilidad_visitante": float(prediction.probabilidad_visitante),
            "prediction": prediction.prediction,
            "reliable": True,
        }

    def evaluate_predictions(
        self,
        repository=None,
        temporada: str | None = None,
        limit: int | None = 200,
    ) -> dict[str, Any]:
        if repository is None:
            raise ValueError("Se requiere un repositorio de partidos para evaluar.")
        df = repository.get_all() if hasattr(repository, "get_all") else repository
        if temporada:
            df = df[df["temporada"].astype(str) == str(temporada)]
        if limit:
            df = df.tail(int(limit))
        total = 0
        correct = 0
        details = []
        for _, row in df.iterrows():
            try:
                pred = self.predictor.predict(row)
            except Exception:
                continue
            total += 1
            real = str(row.get("resultado_final", "")).upper()
            ok = real == str(pred.prediction).upper()
            if ok:
                correct += 1
            details.append(
                {
                    "local": pred.local,
                    "visitante": pred.visitante,
                    "fecha": str(pred.fecha),
                    "prediction": pred.prediction,
                    "real": real,
                    "correct": ok,
                }
            )
        return {
            "evaluated": total,
            "correct": correct,
            "accuracy": (correct / total) if total else 0.0,
            "details": details[:50],
        }

    def list_next_matches(self, limit: int = 20) -> dict[str, Any]:
        if self.next_repository is None:
            return {"error": "No hay repositorio de próximos partidos disponible."}
        df = self.next_repository.get()
        limit = max(1, min(int(limit), 100))
        return {
            "count": int(len(df)),
            "matches": df.head(limit)[["equipo_local", "equipo_visitante", "fecha_partido"]]
            .to_dict(orient="records"),
        }


def get_model_metrics(predictor) -> dict[str, Any]:
    return PredictionTools(predictor).get_model_metrics()


def predict_match(predictor, next_repository, local, visitante, fecha=None) -> dict[str, Any]:
    return PredictionTools(predictor, next_repository).predict_match(local, visitante, fecha)


def evaluate_predictions(predictor, repository, **kwargs) -> dict[str, Any]:
    return PredictionTools(predictor).evaluate_predictions(repository, **kwargs)


def list_next_matches(predictor, next_repository, limit=20) -> dict[str, Any]:
    return PredictionTools(predictor, next_repository).list_next_matches(limit)


PREDICTION_TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "get_model_metrics",
            "description": "Devuelve métricas disponibles del modelo.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "predict_match",
            "description": "Predice un próximo partido y devuelve probabilidades 1X2.",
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
            "name": "evaluate_predictions",
            "description": "Evalúa predicciones históricas comparando con resultados reales.",
            "parameters": {
                "type": "object",
                "properties": {
                    "temporada": {"type": "string"},
                    "limit": {"type": "integer"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_next_matches",
            "description": "Lista próximos partidos disponibles.",
            "parameters": {
                "type": "object",
                "properties": {"limit": {"type": "integer"}},
                "required": [],
            },
        },
    },
]
