import argparse
import pandas as pd

import os

import requests

from football_project.composicion import ahora_utc, crear_proveedores
from football_project.dataset.config import DatasetConfig
from football_project.dataset.descargar_laliga import descargar_dataset
from football_project.dataset.esquema import temporada_actual
from football_project.dataset.scripts.elo import calcular_elo
from football_project.dataset.scripts.metricas_acumuladas import calcular_metricas
from football_project.repositories.factory import create_datos


def argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Ejecuta el pipeline completo de datos de LaLiga.",
    )

    return parser.parse_args()


def main() -> None:
    argumentos()

    # Descarga datos crudos usando el proveedor configurado (football_data por defecto).
    datos = create_datos()
    proveedores = crear_proveedores(datos, True, os.environ, requests.Session(), ahora_utc)
    df_raw, hubo_cambios = descargar_dataset(
        datos.raw,
        proveedores.partidos,
        proveedores.anio_inicio,
        temporada_actual(proveedores.reloj()),
        DatasetConfig.INCREMENTAL,
    )

    # Solo reescribir el CSV crudo si hubo partidos nuevos (evita tocar el disco si no hay nada nuevo).
    if hubo_cambios:
        df_elo = calcular_elo(df_raw)
        df_final = calcular_metricas(df_elo)    
        datos.features.save(df_final)
    else:
        print("Sin cambios en el dataset crudo: no se reescribe el archivo.")


if __name__ == "__main__":
    main()
