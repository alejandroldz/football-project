from functools import lru_cache
from pathlib import Path

from football_project.api.cache import cache_flag
from football_project.genai.client import LLMClient
from football_project.genai.football_analyst import FootballAnalyst
from football_project.ml.predictor import Predictor
from football_project.repositories.factory import (
    create_next_matches_repository,
    create_prediction_history_repository,
    create_repository,
)


@lru_cache(maxsize=1)
def get_repository():
    """Repositorio de partidos históricos (CSV por defecto)."""
    return create_repository()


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
    paths = (model_dir / "model.joblib", model_dir / "manifest.json")
    stamp = tuple((p.stat().st_mtime_ns, p.stat().st_size, p.stat().st_ino) for p in paths)
    return _load_predictor(model_dir, (stamp, cache_flag()))


@lru_cache(maxsize=2)
def _load_predictor(model_dir, stamp):
    return Predictor(model_dir / "model.joblib", model_dir / "manifest.json")


get_predictor.cache_clear = _load_predictor.cache_clear


@lru_cache(maxsize=1)
def get_analyst():
    """Analista GenAI (elige proveedor por LLM_PROVIDER en .env; mock en tests)."""
    return FootballAnalyst(LLMClient())


@lru_cache(maxsize=1)
def get_llm_client():
    """Cliente de lenguaje crudo para conversación libre."""
    return LLMClient()
