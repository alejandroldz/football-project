from fastapi import Depends, HTTPException, Request

from football_project.composicion import hoy_madrid

from football_project.ml_1x2.predictor import cargar_predictor
from football_project.ml_goals.predictor import cargar_predictor as cargar_predictor_goles
from football_project.repositories.ids_modelos import MODELO_1X2, MODELO_GOLES


def get_calendario(request: Request):
    """Calendario completo de la temporada (para la simulación de la liga), compuesto en api/main."""
    return request.app.state.calendario


def get_hoy():
    return hoy_madrid()


def get_datos(request: Request):
    """Repositorios de datos y modelos, compuestos en api/main."""
    cargar = getattr(request.app.state, "cargar_datos", None)
    datos = cargar() if cargar else request.app.state.datos
    esperada = request.headers.get("X-Data-Version")
    if esperada and esperada != getattr(datos, "version_publicada", None):
        raise HTTPException(status_code=409, detail="snapshot_changed")
    return datos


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
    with app.state.modelos_lock:
        guardado = getattr(app.state, nombre, None)
        if guardado is None or guardado[0] != stamp:
            guardado = (stamp, crear())
            setattr(app.state, nombre, guardado)
        return guardado[1]


def predictor_de(app, datos=None):
    """Predictor del modelo ML (recarga cuando el modelo cambia)."""
    datos = datos if datos is not None else app.state.datos
    clave = (datos.modelo, datos.modelo(MODELO_1X2).stamp())
    return _cacheado(app, "predictor", clave, lambda: cargar_predictor(datos))


def get_predictor(request: Request, datos=Depends(get_datos)):
    return predictor_de(request.app, datos)


def goles_de(app, datos=None):
    """Predictor del modelo de goles (503 si aún no existe)."""
    datos = datos if datos is not None else app.state.datos
    repository = datos.modelo(MODELO_GOLES)
    if not repository.exists():
        raise HTTPException(status_code=503, detail="Modelo de goles no disponible")
    clave = (datos.modelo, repository.stamp())
    return _cacheado(app, "goles", clave, lambda: cargar_predictor_goles(datos.modelo))


def get_goals_predictor(request: Request, datos=Depends(get_datos)):
    return goles_de(request.app, datos)


def get_goals_predictor_or_none(request: Request, datos=Depends(get_datos)):
    """Sin modelo de goles el chat sigue sin esas herramientas."""
    try:
        return goles_de(request.app, datos)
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
