from functools import lru_cache

import requests
from fastapi import Depends, HTTPException, Request

from football_project.composicion import ahora_utc, crear_calendario, hoy_madrid

from football_project.ml_1x2.predictor import cargar_predictor
from football_project.ml_goals.predictor import cargar_predictor as cargar_predictor_goles
from football_project.repositories.ids_modelos import MODELO_1X2, MODELO_GOLES


@lru_cache(maxsize=1)
def get_calendario():
    """Calendario completo de la temporada (para la simulación de la liga)."""
    return crear_calendario(requests.Session(), ahora_utc)


def get_hoy():
    return hoy_madrid()


def get_datos(request: Request):
    """Repositorios de datos y modelos, compuestos en api/main."""
    return request.app.state.datos


def get_repository(datos=Depends(get_datos)):
    """Partidos con sus características."""
    return datos.features


def get_raw_repository(datos=Depends(get_datos)):
    """Histórico crudo."""
    return datos.raw


def get_next_matches_repository(datos=Depends(get_datos)):
    return datos.proximos


def get_prediction_history_repository(datos=Depends(get_datos)):
    return datos.historial


def _cacheado(app, nombre, stamp, crear):
    """Guarda el último objeto creado para este stamp: se rehace solo si el modelo cambia."""
    guardado = getattr(app.state, nombre, None)
    if guardado is None or guardado[0] != stamp:
        guardado = (stamp, crear())
        setattr(app.state, nombre, guardado)
    return guardado[1]


def predictor_de(app):
    """Predictor del modelo ML (recarga cuando el modelo cambia)."""
    datos = app.state.datos
    return _cacheado(app, "predictor", datos.modelo(MODELO_1X2).stamp(), lambda: cargar_predictor(datos))


def get_predictor(request: Request):
    return predictor_de(request.app)


def goles_de(app):
    """Predictor del modelo de goles (503 si aún no existe)."""
    datos = app.state.datos
    repository = datos.modelo(MODELO_GOLES)
    if not repository.exists():
        raise HTTPException(status_code=503, detail="Modelo de goles no disponible")
    return _cacheado(app, "goles", repository.stamp(), lambda: cargar_predictor_goles(datos.modelo))


def get_goals_predictor(request: Request):
    return goles_de(request.app)


def get_goals_predictor_or_none(request: Request):
    """Sin modelo de goles el chat sigue sin esas herramientas."""
    try:
        return goles_de(request.app)
    except HTTPException:
        return None


def get_goals_manifest(datos=Depends(get_datos)):
    try:
        return datos.modelo(MODELO_GOLES).load_manifest()
    except FileNotFoundError as error:
        raise HTTPException(status_code=503, detail="Modelo de goles no disponible") from error


def get_analyst(request: Request):
    return request.app.state.analyst


def get_llm_client(request: Request):
    return request.app.state.llm
