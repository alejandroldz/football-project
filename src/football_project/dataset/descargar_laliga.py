import logging
import pandas as pd

from football_project.dataset.esquema import (
    CLAVES,
    ORDEN,
    CONSERVAR_MARCADOR,
    DESCANSO,
    MARCADOR,
    SOBRESCRIBIR_MARCADOR,
    fijar_tipos,
    resultado,
)
from football_project.dataset.scripts.equipos import normalizar_equipo

log = logging.getLogger(__name__)


def combinar(
    existente: pd.DataFrame,
    nuevos: pd.DataFrame,
    marcador: str,
) -> tuple[pd.DataFrame, bool]:
    """Combina el histórico con partidos de otra fuente. Devuelve (df, hubo_cambios).

    - Un partido nuevo (fecha + equipos no vistos) se añade.
    - Un partido existente solo rellena las columnas que están vacías, salvo la fecha y la
      hora de inicio: si la fuente las trae distintas (partido aplazado), se corrigen.
    - Si el marcador ya guardado difiere, la política `marcador` decide:
      SOBRESCRIBIR_MARCADOR hace prevalecer el nuevo (fuente de referencia) y
      lo registra; CONSERVAR_MARCADOR conserva el guardado.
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
        clave = (fila.temporada, fila.equipo_local, fila.equipo_visitante)
        i = indice.get(clave)
        if i is None:
            filas_nuevas.append(fila)
            cambios = True
            continue

        # Mismo partido con otra fecha u hora (aplazado): el calendario de la fuente manda,
        # con cualquier política de marcador.
        if existente.at[i, "fecha_partido"] != fila.fecha_partido:
            log.info("Fecha corregida %s %s-%s: %s -> %s", clave[0], clave[1], clave[2],
                     existente.at[i, "fecha_partido"].date(), fila.fecha_partido.date())
            existente.at[i, "fecha_partido"] = fila.fecha_partido
            cambios = True
        hora = getattr(fila, "hora_inicio", None)
        if hora is not None and not pd.isna(hora) and str(existente.at[i, "hora_inicio"]) != str(hora):
            log.info("Hora corregida %s %s-%s: %s -> %s", clave[0], clave[1], clave[2],
                     existente.at[i, "hora_inicio"], hora)
            existente.at[i, "hora_inicio"] = hora
            cambios = True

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
                        f"{clave[0]} {clave[1]}-{clave[2]}: "
                        f"{int(guardado[0])}-{int(guardado[1])} -> {nuevo[0]}-{nuevo[1]}"
                    )
                    if marcador == SOBRESCRIBIR_MARCADOR:
                        log.info("Marcador corregido %s", mensaje)
                        existente.at[i, MARCADOR[0]], existente.at[i, MARCADOR[1]] = nuevo
                        if "resultado_final" in existente.columns:
                            existente.at[i, "resultado_final"] = resultado(*nuevo)
                        # El descanso coherente con el nuevo marcador, si la
                        # fuente lo trae; si no, se deja como estaba.
                        if all(c in nuevos.columns for c in DESCANSO):
                            descanso = [getattr(fila, c) for c in DESCANSO]
                            if not any(pd.isna(g) for g in descanso):
                                existente.at[i, DESCANSO[0]], existente.at[i, DESCANSO[1]] = [
                                    int(g) for g in descanso
                                ]
                                if "resultado_descanso" in existente.columns:
                                    existente.at[i, "resultado_descanso"] = resultado(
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

    existente = existente.sort_values(ORDEN).reset_index(drop=True)
    return existente, cambios


def _leer_existente(raw) -> pd.DataFrame | None:
    try:
        df = raw.get_all()
    except FileNotFoundError:
        return None
    df["fecha_partido"] = pd.to_datetime(df["fecha_partido"])
    if "equipo_local" in df.columns:
        df["equipo_local"] = df["equipo_local"].map(normalizar_equipo)
    if "equipo_visitante" in df.columns:
        df["equipo_visitante"] = df["equipo_visitante"].map(normalizar_equipo)
    return df


def descargar_dataset(
    raw, proveedor, anio_inicio: int, anio_actual: int, incremental: bool
) -> tuple[pd.DataFrame, bool]:
    """Descarga partidos del proveedor completo y los combina con el histórico.
    Los providers ya devuelven el esquema canónico.

    En incremental solo se pide la temporada actual: las anteriores no cambian,
    y un marcador distinto de la fuente corrige al guardado.
    Devuelve (df, hubo_cambios).
    """
    df_existente = _leer_existente(raw) if incremental else None

    if df_existente is not None:
        fecha_corte = df_existente["fecha_partido"].max()
        print(f"Dataset existente: {len(df_existente)} partidos hasta {fecha_corte.date()}")
        anio_inicio = max(anio_inicio, anio_actual)

    df_nuevos = proveedor.descargar(anio_inicio, anio_actual)

    if df_existente is not None:
        df, hubo_cambios = combinar(df_existente, df_nuevos, marcador=SOBRESCRIBIR_MARCADOR)
        if not hubo_cambios:
            print("Sin partidos nuevos")
    else:
        df = df_nuevos
        hubo_cambios = True

    if df.empty:
        raise ValueError("No se descargó ningún partido.")

    df = fijar_tipos(df)

    print(f"\nPartidos totales: {len(df)}")
    print(f"Con ambos xG: {df[['goles_esperados_local', 'goles_esperados_visitante']].notna().all(axis=1).sum()} de {len(df)}")

    return df, hubo_cambios


def hay_resultados_nuevos(raw, proveedor) -> bool:
    """True si la actualización ligera cambiaría algo (partido nuevo con marcador,
    huecos por rellenar o fecha u hora aplazadas). Chequeo barato previo a parar la API."""
    df_existente = _leer_existente(raw)
    if df_existente is None:
        return True
    _, cambios = combinar(df_existente, proveedor.resultados(), marcador=CONSERVAR_MARCADOR)
    return cambios


def actualizar_resultados(raw, proveedor) -> tuple[pd.DataFrame, bool]:
    """Actualización ligera: solo resultados con marcador de la cadena de
    resultados, sin tocar football-data.

    Los partidos nuevos quedan sin estadísticas ni xG hasta la descarga
    completa semanal. Un marcador distinto nunca pisa al ya guardado, pero la fecha y la
    hora de inicio sí se corrigen si el calendario las cambia (partido aplazado).
    Devuelve (df, hubo_cambios).
    """
    df_existente = _leer_existente(raw)
    if df_existente is None:
        raise FileNotFoundError(
            "Se requiere el histórico existente: no se permite descarga completa"
        )

    df, hubo_cambios = combinar(df_existente, proveedor.resultados(), marcador=CONSERVAR_MARCADOR)

    if df.empty:
        raise ValueError("No se descargó ningún partido.")

    return fijar_tipos(df), hubo_cambios
