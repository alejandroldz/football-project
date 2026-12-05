"""Actualización ligera del historial: pasa al histórico los partidos que ya
tienen marcador y los quita de próximos partidos.

Solo usa resultados (marcador) y el Elo, que se recalcula barato a partir de
los goles. Estadísticas, xG, métricas, modelos, cuotas y predicciones no se
tocan: se rehacen en la actualización completa.
"""
import logging
from pathlib import Path

import pandas as pd

from football_project.dataset.scripts.equipos import normalizar_equipo

log = logging.getLogger(__name__)

CLAVES = ["fecha_partido", "equipo_local", "equipo_visitante"]
COLUMNAS_ELO = [
    "elo_local_pre",
    "elo_visitante_pre",
    "elo_diferencia_pre",
    "elo_expectativa_local_pre",
]


def _claves_por_fila(df: pd.DataFrame) -> list:
    valores = df[CLAVES].copy()
    valores["fecha_partido"] = pd.to_datetime(valores["fecha_partido"]).dt.strftime("%Y-%m-%d")
    return list(valores.astype(str).itertuples(index=False, name=None))


def _claves(df: pd.DataFrame) -> set:
    return set(_claves_por_fila(df))


def validar_historico(viejo: pd.DataFrame, nuevo: pd.DataFrame) -> None:
    """El histórico nunca encoge, ni pierde partidos, ni repite ninguno."""
    if len(nuevo) < len(viejo) or nuevo.duplicated(CLAVES).any() or not _claves(viejo) <= _claves(nuevo):
        for fila in nuevo[nuevo.duplicated(CLAVES, keep=False)].itertuples(index=False):
            log.error(
                "Partido duplicado: %s %s-%s",
                fila.fecha_partido, fila.equipo_local, fila.equipo_visitante,
            )
        raise ValueError("Histórico reducido o con partidos duplicados")


def partidos_nuevos(viejo: pd.DataFrame, nuevo: pd.DataFrame) -> pd.DataFrame:
    """Partidos de `nuevo` que no estaban en `viejo`."""
    vistos = _claves(viejo)
    return nuevo[[clave not in vistos for clave in _claves_por_fila(nuevo)]]


def actualizar_features(features: pd.DataFrame, elo: pd.DataFrame) -> pd.DataFrame:
    """Añade a las features los partidos de `elo` que faltan (con las demás
    columnas vacías) y deja el Elo de todos los partidos coherente con `elo`."""
    features = features.copy()
    elo = elo.copy()
    features["fecha_partido"] = pd.to_datetime(features["fecha_partido"])
    elo["fecha_partido"] = pd.to_datetime(elo["fecha_partido"])
    vistos = _claves(features)
    faltan = elo[[clave not in vistos for clave in _claves_por_fila(elo)]]
    features = pd.concat([features, faltan], ignore_index=True)
    features = features.sort_values(CLAVES).reset_index(drop=True)
    elo = elo.drop_duplicates(CLAVES).set_index(CLAVES)[COLUMNAS_ELO]
    indice = pd.MultiIndex.from_frame(features[CLAVES])
    for columna in COLUMNAS_ELO:
        features[columna] = elo[columna].reindex(indice).to_numpy()
    return features


def sin_jugados(proximos: pd.DataFrame, jugados: pd.DataFrame) -> pd.DataFrame:
    """Quita de próximos partidos los cruces que acaban de jugarse. Dentro de
    los próximos (una sola vuelta) un cruce local-visitante no se repite, así
    que basta el par de equipos: también vale si el partido cambió de fecha."""
    pares = {
        (normalizar_equipo(local), normalizar_equipo(visitante))
        for local, visitante in zip(jugados["equipo_local"], jugados["equipo_visitante"])
    }
    jugado = [
        (normalizar_equipo(local), normalizar_equipo(visitante)) in pares
        for local, visitante in zip(proximos["equipo_local"], proximos["equipo_visitante"])
    ]
    return proximos[[not j for j in jugado]]


def actualizar_historial() -> bool:
    """Pasa al historial los partidos nuevos con marcador. Devuelve si cambió algo."""
    from football_project.dataset.config import DatasetConfig
    from football_project.dataset.descargar_laliga import actualizar_resultados
    from football_project.dataset.scripts.elo import calcular_elo
    from football_project.repositories.factory import (
        create_next_matches_repository,
        create_repository,
    )

    raw = create_repository(path=Path(DatasetConfig.OUTPUT_RAW))
    features = create_repository(path=Path(DatasetConfig.OUTPUT_FEATURES))
    viejo = raw.get_all()
    log.info("1/2 Resultados nuevos frente a %s partidos guardados", len(viejo))
    nuevo, cambios = actualizar_resultados()
    validar_historico(viejo, nuevo)
    if not cambios:
        log.info("Sin novedades: no se escribe nada")
        return False

    raw.save(nuevo)
    elo = calcular_elo(nuevo)
    features.save(elo, DatasetConfig.OUTPUT_ELO)
    features.save(actualizar_features(features.get_all(), elo))

    jugados = partidos_nuevos(viejo, nuevo)
    log.info("2/2 %s partidos pasan al historial", len(jugados))
    if not jugados.empty:
        proximos = create_next_matches_repository()
        try:
            actuales = proximos.get()
        except FileNotFoundError:
            return True
        proximos.save(sin_jugados(actuales, jugados))
    return True
