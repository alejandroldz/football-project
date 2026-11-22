from functools import lru_cache
from pathlib import Path

from football_project.genai.client import LLMClient
from football_project.genai.football_analyst import FootballAnalyst
from football_project.ml.predictor import Predictor
from football_project.repositories.factory import create_next_matches_repository, create_repository


@lru_cache(maxsize=1)
def get_repository():
    """Repositorio de partidos históricos (CSV por defecto)."""
    return create_repository()


@lru_cache(maxsize=1)
def get_next_matches_repository():
    """Repositorio de próximos partidos (data/next/)."""
    return create_next_matches_repository()


@lru_cache(maxsize=1)
def get_predictor():
    """Predictor del modelo ML cargado desde models/."""
    model_dir = Path("models")
    return Predictor(model_dir / "model.joblib", model_dir / "manifest.json")


@lru_cache(maxsize=1)
def get_analyst():
    """Analista GenAI (elige proveedor por LLM_PROVIDER en .env; mock en tests)."""
    return FootballAnalyst(LLMClient())


@lru_cache(maxsize=1)
def get_llm_client():
    """Cliente de lenguaje crudo para conversación libre."""
    return LLMClient()
