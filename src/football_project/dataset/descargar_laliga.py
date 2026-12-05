import logging
from pathlib import Path

import pandas as pd

from football_project.dataset.client import DatasetClient
from football_project.dataset.config import DatasetConfig
from football_project.dataset.factory import create_results_provider
from football_project.dataset.providers.football_data import ENTERAS
from football_project.repositories.factory import create_repository
from football_project.dataset.scripts.equipos import normalizar_equipo

log = logging.getLogger(__name__)

OUTPUT_FILE = Path(DatasetConfig.OUTPUT_RAW)

CLAVES = ["fecha_partido", "equipo_local", "equipo_visitante"]
MARCADOR = ["goles_local", "goles_visitante"]
DESCANSO = ["goles_local_descanso", "goles_visitante_descanso"]


def _resultado(gl, gv):
    return "H" if gl > gv else ("A" if gl < gv else "D")


def combinar(
    existente: pd.DataFrame,
    nuevos: pd.DataFrame,
    sobrescribir_marcador: bool = False,
) -> tuple[pd.DataFrame, bool]:
    """Combina el histórico con partidos de otra fuente. Devuelve (df, hubo_cambios).

    - Un partido nuevo (fecha + equipos no vistos) se añade.
    - Un partido existente solo rellena las columnas que están vacías.
    - Si el marcador ya guardado difiere: con sobrescribir_marcador=True
      prevalece el nuevo (fuente de referencia) y se registra; si no, se
      conserva el guardado.
    """
    existente = existente.copy()
    nuevos = nuevos.copy()
    existente["fecha_partido"] = pd.to_datetime(existente["fecha_partido"])
    nuevos["fecha_partido"] = pd.to_datetime(nuevos["fecha_partido"])
    nuevos = nuevos.drop_duplicates(CLAVES)

    for columna in nuevos.columns:
        if columna not in existente.columns:
            existente[columna] = pd.NA

    indice = {
        clave: i
        for i, clave in enumerate(existente[CLAVES].itertuples(index=False, name=None))
    }

    cambios = False
    filas_nuevas = []
    for fila in nuevos.itertuples(index=False):
        clave = (fila.fecha_partido, fila.equipo_local, fila.equipo_visitante)
        i = indice.get(clave)
        if i is None:
            filas_nuevas.append(fila)
            cambios = True
            continue

        # El marcador se trata como una unidad: los dos goles a la vez.
        if all(columna in nuevos.columns for columna in MARCADOR):
            nuevo = [getattr(fila, columna) for columna in MARCADOR]
            guardado = [existente.at[i, columna] for columna in MARCADOR]
            if not any(pd.isna(g) for g in nuevo):
                nuevo = [int(g) for g in nuevo]
                if any(pd.isna(g) for g in guardado):
                    existente.at[i, MARCADOR[0]], existente.at[i, MARCADOR[1]] = nuevo
                    cambios = True
                elif [int(g) for g in guardado] != nuevo:
                    mensaje = (
                        f"{clave[0].date()} {clave[1]}-{clave[2]}: "
                        f"{int(guardado[0])}-{int(guardado[1])} -> {nuevo[0]}-{nuevo[1]}"
                    )
                    if sobrescribir_marcador:
                        log.info("Marcador corregido %s", mensaje)
                        existente.at[i, MARCADOR[0]], existente.at[i, MARCADOR[1]] = nuevo
                        if "resultado_final" in existente.columns:
                            existente.at[i, "resultado_final"] = _resultado(*nuevo)
                        # El descanso coherente con el nuevo marcador, si la
                        # fuente lo trae; si no, se deja como estaba.
                        if all(c in nuevos.columns for c in DESCANSO):
                            descanso = [getattr(fila, c) for c in DESCANSO]
                            if not any(pd.isna(g) for g in descanso):
                                existente.at[i, DESCANSO[0]], existente.at[i, DESCANSO[1]] = [
                                    int(g) for g in descanso
                                ]
                                if "resultado_descanso" in existente.columns:
                                    existente.at[i, "resultado_descanso"] = _resultado(
                                        int(descanso[0]), int(descanso[1])
                                    )
                        cambios = True
                    else:
                        log.warning("Marcador distinto %s; se conserva el guardado", mensaje)

        for columna, valor in zip(nuevos.columns, fila):
            if columna in CLAVES or columna in MARCADOR or pd.isna(valor):
                continue
            if pd.isna(existente.at[i, columna]):
                existente.at[i, columna] = valor
                cambios = True

    if filas_nuevas:
        anadidos = pd.DataFrame(filas_nuevas, columns=nuevos.columns)
        existente = pd.concat([existente, anadidos], ignore_index=True)

    existente = existente.sort_values(CLAVES).reset_index(drop=True)
    return existente, cambios


def _fijar_tipos(df: pd.DataFrame) -> pd.DataFrame:
    for columna in ENTERAS:
        if columna in df.columns:
            df[columna] = df[columna].astype("Int64")
    return df


def _leer_existente(path: Path | None = None) -> pd.DataFrame | None:
    try:
        df = create_repository(path=path or OUTPUT_FILE).get_all()
    except FileNotFoundError:
        return None
    df["fecha_partido"] = pd.to_datetime(df["fecha_partido"])
    if "equipo_local" in df.columns:
        df["equipo_local"] = df["equipo_local"].map(normalizar_equipo)
    if "equipo_visitante" in df.columns:
        df["equipo_visitante"] = df["equipo_visitante"].map(normalizar_equipo)
    return df


def descargar_dataset(client: DatasetClient | None = None, incremental: bool | None = None) -> tuple[pd.DataFrame, bool]:
    """Descarga partidos del proveedor completo (football-data) y los combina
    con el histórico. Los providers ya devuelven el esquema canónico.

    En incremental solo se pide la temporada actual: las anteriores no cambian.
    Devuelve (df, hubo_cambios).
    """
    if client is None:
        client = DatasetClient()

    if incremental is None:
        incremental = DatasetConfig.INCREMENTAL

    fecha_hoy = pd.Timestamp(pd.Timestamp.now().date())
    anio_actual = fecha_hoy.year if fecha_hoy.month >= 8 else fecha_hoy.year - 1

    df_existente = _leer_existente() if incremental else None

    anio_inicio = DatasetConfig.ANIO_INICIO
    if df_existente is not None:
        fecha_corte = df_existente["fecha_partido"].max()
        print(f"Dataset existente: {len(df_existente)} partidos hasta {fecha_corte.date()}")
        anio_inicio = max(DatasetConfig.ANIO_INICIO, anio_actual)

    df_nuevos = client.descargar_dataset(anio_inicio, anio_actual)

    if df_existente is not None:
        df, hubo_cambios = combinar(df_existente, df_nuevos, sobrescribir_marcador=True)
        if not hubo_cambios:
            print("Sin partidos nuevos")
    else:
        df = df_nuevos
        hubo_cambios = True

    if df.empty:
        raise ValueError("No se descargó ningún partido.")

    df = _fijar_tipos(df)

    print(f"\nPartidos totales: {len(df)}")
    print(f"Con ambos xG: {df[['goles_esperados_local', 'goles_esperados_visitante']].notna().all(axis=1).sum()} de {len(df)}")

    return df, hubo_cambios


def hay_resultados_nuevos(raw: Path | None = None, proveedor=None) -> bool:
    """True si la actualización ligera cambiaría algo (partido nuevo con
    marcador o huecos por rellenar). Chequeo barato previo a parar la API."""
    df_existente = _leer_existente(raw)
    if df_existente is None:
        return True
    if proveedor is None:
        proveedor = create_results_provider()
    _, cambios = combinar(df_existente, proveedor.resultados())
    return cambios


def actualizar_resultados(proveedor=None) -> tuple[pd.DataFrame, bool]:
    """Actualización ligera: solo resultados con marcador de la cadena de
    resultados (football-data.org y, si falla, fixturedownload), sin tocar
    football-data.

    Los partidos nuevos quedan sin estadísticas ni xG hasta la descarga
    completa semanal; un marcador distinto nunca pisa al ya guardado.
    Devuelve (df, hubo_cambios).
    """
    df_existente = _leer_existente()
    if df_existente is None:
        raise FileNotFoundError(
            "Se requiere el histórico existente: no se permite descarga completa"
        )

    if proveedor is None:
        proveedor = create_results_provider()

    df_nuevos = proveedor.resultados()
    df, hubo_cambios = combinar(df_existente, df_nuevos, sobrescribir_marcador=False)

    if df.empty:
        raise ValueError("No se descargó ningún partido.")

    return _fijar_tipos(df), hubo_cambios
