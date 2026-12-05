"""Lo común a todos los repositorios: cómo se convierten los datos a bytes y las reglas de negocio.

Son funciones sueltas. Cada repositorio (carpeta, R2, memoria) las llama y pone solo
el leer y el guardar de su medio. El formato de los archivos es el mismo en los tres.
"""
import hashlib
import json
from datetime import date, datetime, timezone
from io import BytesIO
from typing import Sequence
from zoneinfo import ZoneInfo

import joblib
import pandas as pd

from football_project.ml_1x2.contracts.contracts import MatchPrediction
from football_project.ml_goals.contracts.contracts import GoalsPrediction
from football_project.repositories.interfaces.prediction_history_repository import (
    COLUMNAS_GOLES,
    LINEA_GOLES,
    PREDICCION_MAS,
    PREDICCION_MENOS,
)

CLAVE = ["fecha", "local", "visitante"]
PROBS = ["probabilidad_local", "probabilidad_empate", "probabilidad_visitante", "prediction"]
COLUMNAS = [*CLAVE, "probabilidad_local", "probabilidad_empate", "probabilidad_visitante", "prediction", "predicted_at"]


def hoy_madrid() -> date:
    return datetime.now(ZoneInfo("Europe/Madrid")).date()


def sello_de_bytes(data: bytes | None):
    """Marca que cambia cuando cambia el contenido (None si no hay)."""
    return None if data is None else hashlib.md5(data).hexdigest()


# --- Tablas CSV (partidos y próximos partidos) ---------------------------------

def tabla_a_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False, date_format="%Y-%m-%d").encode("utf-8-sig")


def partidos_de_bytes(data: bytes | None, origen) -> pd.DataFrame:
    """Ausente y vacío son lo mismo, en cualquier medio: no hay datos."""
    if data is None:
        raise FileNotFoundError(f"CSV file not found at {origen}")
    try:
        df = pd.read_csv(BytesIO(data), encoding="utf-8-sig")
    except pd.errors.EmptyDataError:
        df = pd.DataFrame()
    if df.empty:
        raise FileNotFoundError(f"CSV file at {origen} has no data")
    return df


def buscar_partido(partidos: pd.DataFrame, local: str, visitante: str, fecha: str | date) -> pd.Series:
    fecha_value = fecha.isoformat() if isinstance(fecha, date) else fecha
    match = partidos[
        (partidos["equipo_local"] == local)
        & (partidos["equipo_visitante"] == visitante)
        & (partidos["fecha_partido"].astype(str) == fecha_value)
    ]
    if match.empty:
        raise Exception(f"No match found for local={local}, visitante={visitante}, fecha={fecha_value}")
    return match.iloc[0]


def proximos_de_bytes(data: bytes | None, origen, limite: int | None) -> pd.DataFrame:
    if data is None:
        raise FileNotFoundError(f"No hay próximos partidos guardados en {origen}")
    df = pd.read_csv(BytesIO(data), encoding="utf-8-sig")
    return df if limite is None else df.head(int(limite))


# --- Modelos y estado -----------------------------------------------------------

def modelo_a_bytes(modelo) -> bytes:
    buffer = BytesIO()
    joblib.dump(modelo, buffer)
    return buffer.getvalue()


def modelo_de_bytes(data: bytes | None, origen):
    if data is None:
        raise FileNotFoundError(f"Model file not found at {origen}")
    return joblib.load(BytesIO(data))


def manifiesto_a_bytes(manifiesto: dict) -> bytes:
    return json.dumps(manifiesto, indent=4).encode("utf-8")


def manifiesto_de_bytes(data: bytes | None, origen) -> dict:
    if data is None:
        raise FileNotFoundError(f"Manifest file not found at {origen}")
    return json.loads(data.decode("utf-8"))


def texto_a_bytes(texto: str) -> bytes:
    return texto.encode("utf-8")


def texto_de_bytes(data: bytes | None) -> str | None:
    return None if data is None else data.decode("utf-8")


# --- Historial de predicciones --------------------------------------------------
# La clave es (fecha, local, visitante) y no (temporada, local, visitante): cada predicción
# es de un partido en una fecha, y si se aplaza se predice de nuevo para la fecha nueva.
# Mientras el partido no se ha jugado la
# predicción se actualiza si cambia; una vez pasada su fecha, o si no cambia, se
# conserva la fila original (con su predicted_at).

def historial_a_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8-sig")


def historial_de_bytes(data: bytes | None, desde: date | None = None, hasta: date | None = None) -> pd.DataFrame:
    if data is None:
        return pd.DataFrame(columns=COLUMNAS)
    df = pd.read_csv(BytesIO(data), encoding="utf-8-sig", dtype={"fecha": str})
    fechas = pd.to_datetime(df["fecha"]).dt.date
    if desde is not None:
        df = df[fechas >= desde]
        fechas = fechas[df.index]
    if hasta is not None:
        df = df[fechas <= hasta]
    return df.sort_values(CLAVE).reset_index(drop=True)


def historial_con_1x2(actuales: pd.DataFrame, predictions: Sequence[MatchPrediction], hoy: date) -> pd.DataFrame:
    """El historial que resulta de añadir estas predicciones 1X2."""
    ahora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    nuevas = pd.DataFrame(
        [
            {
                "fecha": p.fecha.isoformat(),
                "local": p.local,
                "visitante": p.visitante,
                "probabilidad_local": round(p.probabilidad_local, 6),
                "probabilidad_empate": round(p.probabilidad_empate, 6),
                "probabilidad_visitante": round(p.probabilidad_visitante, 6),
                "prediction": p.prediction,
                "predicted_at": ahora,
            }
            for p in predictions
        ],
        columns=COLUMNAS,
    )
    if not actuales.empty:
        antiguas = actuales.set_index(CLAVE)
        nuevas = nuevas.set_index(CLAVE)
        # Las columnas de goles sobreviven a una reescritura del 1X2.
        extra = [c for c in COLUMNAS_GOLES if c in antiguas.columns]
        if extra:
            nuevas[extra] = antiguas[extra].reindex(nuevas.index)
        comunes = nuevas.index.intersection(antiguas.index)
        jugadas = comunes[comunes.get_level_values("fecha") < hoy.isoformat()]
        iguales = comunes[
            (antiguas.loc[comunes, PROBS].round(6) == nuevas.loc[comunes, PROBS].round(6)).all(axis=1).to_numpy()
        ]
        nuevas = nuevas.drop(jugadas.union(iguales)).reset_index()
        actuales = antiguas.drop(nuevas.set_index(CLAVE).index.intersection(antiguas.index)).reset_index()
    return pd.concat([actuales, nuevas], ignore_index=True).sort_values(CLAVE)


def historial_con_goles(actuales: pd.DataFrame, predictions: Sequence[GoalsPrediction], hoy: date) -> pd.DataFrame | None:
    """El historial con las predicciones de goles de partidos aún no jugados; None si nada cambia."""
    nuevas = pd.DataFrame(
        [
            {
                "fecha": p.fecha.isoformat(),
                "local": p.local,
                "visitante": p.visitante,
                "goles_esperados_local": round(p.goles_esperados_local, 4),
                "goles_esperados_visitante": round(p.goles_esperados_visitante, 4),
                "probabilidad_mas_2_5": round(p.total_mas[str(LINEA_GOLES)], 6),
                "prediction_goles": PREDICCION_MAS if p.total_mas[str(LINEA_GOLES)] >= 0.5 else PREDICCION_MENOS,
            }
            for p in predictions
        ],
        columns=[*CLAVE, *COLUMNAS_GOLES],
    )
    if nuevas.empty or actuales.empty:
        return None
    df = actuales.set_index(CLAVE)
    nuevas = nuevas.set_index(CLAVE)
    comunes = nuevas.index.intersection(df.index)
    futuras = comunes[comunes.get_level_values("fecha") >= hoy.isoformat()]
    if futuras.empty:
        return None
    for columna in COLUMNAS_GOLES:
        if columna not in df.columns:
            df[columna] = pd.NA
    df.loc[futuras, COLUMNAS_GOLES] = nuevas.loc[futuras, COLUMNAS_GOLES]
    return df.reset_index().sort_values(CLAVE)
