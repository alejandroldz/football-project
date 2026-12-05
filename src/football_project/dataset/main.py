import argparse
from pathlib import Path

import pandas as pd

from football_project.dataset.client import DatasetClient
from football_project.dataset.config import DatasetConfig
from football_project.dataset.descargar_laliga import descargar_dataset
from football_project.dataset.scripts.elo import calcular_elo
from football_project.dataset.scripts.metricas_acumuladas import calcular_metricas
from football_project.repositories.factory import create_datos, create_repository


def argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Ejecuta el pipeline completo de datos de LaLiga.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(DatasetConfig.OUTPUT_FEATURES),
        help="Ruta del archivo.",
    )

    return parser.parse_args()


def main() -> None:
    opciones = argumentos()

    # Descarga datos crudos usando el proveedor configurado (football_data por defecto).
    client = DatasetClient()
    datos = create_datos()
    df_raw, hubo_cambios = descargar_dataset(datos.raw, client=client)

    # Solo reescribir el CSV crudo si hubo partidos nuevos (evita tocar el disco si no hay nada nuevo).
    repositorio = create_repository()
    if hubo_cambios:
        df_elo = calcular_elo(df_raw)
        df_final = calcular_metricas(df_elo)    
        repositorio.save(df_final, opciones.output)   
    else:
        print("Sin cambios en el dataset crudo: no se reescribe el archivo.")


if __name__ == "__main__":
    main()
