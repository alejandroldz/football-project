"""Datos completamente en memoria: la lógica se prueba sin ficheros ni chdir."""
from dataclasses import replace
from datetime import date

import pandas as pd

from football_project.repositories.factory import create_datos
from football_project.repositories.providers.csv_prediction_history_repository import (
    CsvPredictionHistoryRepository,
)
from football_project.repositories.stores.memory import MemoryStore

PARTIDO = {
    "fecha_partido": ["2025-01-01"], "equipo_local": ["barcelona"], "equipo_visitante": ["real madrid"],
    "resultado_final": ["H"], "goles_local": [1], "goles_visitante": [0], "temporada": ["2024/2025"],
}


def datos_en_memoria(hoy=date(2025, 1, 2), historico=None, modelos=()):
    """Datos con un histórico sembrado y los modelos indicados (ids) ya guardados."""
    store = MemoryStore()
    datos = create_datos(store=store)
    datos = replace(datos, historial=CsvPredictionHistoryRepository(store, "data/history/predictions.csv", hoy=lambda: hoy))
    frame = pd.DataFrame(PARTIDO) if historico is None else historico
    datos.raw.save(frame)
    datos.features.save(frame)
    for modelo in modelos:
        datos.modelos(modelo).save({}, {"name": "existing", "version": "2"})
    return datos
