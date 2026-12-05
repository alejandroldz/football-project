from functools import lru_cache
from pathlib import Path

from fastapi import HTTPException

from football_project.genai.client import LLMClient
from football_project.genai.football_analyst import FootballAnalyst
from football_project.ml_1x2.predictor import Predictor
from football_project.ml_goals.config import MODELS_DIR as GOALS_DIR
from football_project.ml_goals.predictor import Predictor as GoalsPredictor
from football_project.repositories.factory import (
    create_raw_repository,
    create_model_repository,
    create_next_matches_repository,
    create_prediction_history_repository,
    create_repository,
)


@lru_cache(maxsize=1)
def get_repository():
    """Repositorio de partidos históricos (CSV por defecto)."""
    return create_repository()


@lru_cache(maxsize=1)
def get_raw_repository():
    """Repositorio del histórico crudo."""
    return create_raw_repository()


@lru_cache(maxsize=1)
def get_next_matches_repository():
    """Repositorio de próximos partidos (data/next/)."""
    return create_next_matches_repository()


@lru_cache(maxsize=1)
def get_prediction_history_repository():
    """Repositorio del historial de predicciones (data/history/)."""
    return create_prediction_history_repository()


def get_predictor():
    """Predictor del modelo ML cargado desde models/."""
    model_dir = Path("models")
    stamp = create_model_repository(model_dir).stamp()
    return _load_predictor(model_dir, stamp)


@lru_cache(maxsize=2)
def _load_predictor(model_dir, stamp):
    return Predictor(model_dir / "model.joblib", model_dir / "manifest.json")


get_predictor.cache_clear = _load_predictor.cache_clear


def get_goals_predictor():
    """Predictor del modelo de goles cargado desde models/goals/ (503 si aún no existe)."""
    repository = create_model_repository(GOALS_DIR)
    if not repository.exists():
        raise HTTPException(status_code=503, detail="Modelo de goles no disponible")
    return _load_goals_predictor(GOALS_DIR, repository.stamp())


def get_goals_manifest():
    try:
        return create_model_repository(GOALS_DIR).load_manifest()
    except FileNotFoundError as error:
        raise HTTPException(status_code=503, detail="Modelo de goles no disponible") from error


@lru_cache(maxsize=2)
def _load_goals_predictor(model_dir, stamp):
    return GoalsPredictor(model_dir)


get_goals_predictor.cache_clear = _load_goals_predictor.cache_clear


@lru_cache(maxsize=1)
def get_analyst():
    """Analista GenAI (elige proveedor por LLM_PROVIDER en .env; mock en tests)."""
    return FootballAnalyst(LLMClient())


@lru_cache(maxsize=1)
def get_llm_client():
    """Cliente de lenguaje crudo para conversación libre."""
    return LLMClient()
