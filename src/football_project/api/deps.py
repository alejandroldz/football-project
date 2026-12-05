from functools import lru_cache

import requests
from fastapi import HTTPException

from football_project.composicion import ahora_utc, crear_calendario, hoy_madrid

from football_project.genai.client import LLMClient
from football_project.genai.football_analyst import FootballAnalyst
from football_project.ml_1x2.predictor import cargar_predictor
from football_project.ml_goals.predictor import cargar_predictor as cargar_predictor_goles
from football_project.repositories.factory import create_datos
from football_project.repositories.ids_modelos import MODELO_1X2, MODELO_GOLES


@lru_cache(maxsize=1)
def get_calendario():
    """Calendario completo de la temporada (para la simulación de la liga)."""
    return crear_calendario(requests.Session(), ahora_utc)


def get_hoy():
    return hoy_madrid()


@lru_cache(maxsize=1)
def get_datos():
    """Repositorios de datos y modelos."""
    return create_datos()


def get_repository():
    """Partidos con sus características."""
    return get_datos().features


def get_raw_repository():
    """Histórico crudo."""
    return get_datos().raw


def get_next_matches_repository():
    return get_datos().proximos


def get_prediction_history_repository():
    return get_datos().historial


def get_predictor():
    """Predictor del modelo ML (recarga cuando el modelo cambia)."""
    datos = get_datos()
    return _load_predictor(datos.modelo(MODELO_1X2).stamp())


@lru_cache(maxsize=2)
def _load_predictor(stamp):
    return cargar_predictor(get_datos())


get_predictor.cache_clear = _load_predictor.cache_clear


def get_goals_predictor():
    """Predictor del modelo de goles (503 si aún no existe)."""
    repository = get_datos().modelo(MODELO_GOLES)
    if not repository.exists():
        raise HTTPException(status_code=503, detail="Modelo de goles no disponible")
    return _load_goals_predictor(repository.stamp())


def get_goals_manifest():
    try:
        return get_datos().modelo(MODELO_GOLES).load_manifest()
    except FileNotFoundError as error:
        raise HTTPException(status_code=503, detail="Modelo de goles no disponible") from error


@lru_cache(maxsize=2)
def _load_goals_predictor(stamp):
    return cargar_predictor_goles(get_datos().modelo)


get_goals_predictor.cache_clear = _load_goals_predictor.cache_clear



@lru_cache(maxsize=1)
def get_analyst():
    """Analista GenAI (elige proveedor por LLM_PROVIDER en .env; mock en tests)."""
    return FootballAnalyst(LLMClient())


@lru_cache(maxsize=1)
def get_llm_client():
    """Cliente de lenguaje crudo para conversación libre."""
    return LLMClient()
