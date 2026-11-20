import argparse
from pathlib import Path

import pandas as pd

from football_project.dataset.client import DatasetClient
from football_project.dataset.config import DatasetConfig
from football_project.dataset.descargar_laliga import descargar_dataset
from football_project.dataset.scripts.elo import calcular_elo
from football_project.dataset.scripts.metricas_acumuladas import calcular_metricas


def guardar(df: pd.DataFrame, ruta: Path) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(
        ruta,
        index=False,
        encoding="utf-8-sig",
        date_format="%Y-%m-%d",
    )
    print(f"Archivo generado: {ruta}")


def argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Ejecuta el pipeline completo de datos de LaLiga.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(DatasetConfig.OUTPUT_FEATURES),
        help="Ruta del archivo final con las metricas acumuladas.",
    )
    parser.add_argument(
        "--output-raw",
        type=Path,
        default=Path(DatasetConfig.OUTPUT_RAW),
        help="Ruta del dataset crudo descargado.",
    )
    parser.add_argument(
        "--output-elo",
        type=Path,
        default=Path(DatasetConfig.OUTPUT_ELO),
        help="Ruta del dataset con Elo.",
    )
    return parser.parse_args()


def main() -> None:
    opciones = argumentos()

    # 1. Descarga datos crudos usando el proveedor configurado (football_data por defecto).
    client = DatasetClient()
    df_raw, hubo_cambios = descargar_dataset(client=client)

    # Solo reescribir el CSV crudo si hubo partidos nuevos (evita tocar el disco si no hay nada nuevo).
    if hubo_cambios:
        guardar(df_raw, opciones.output_raw)
    else:
        print("Sin cambios en el dataset crudo: no se reescribe el archivo.")

    # 2. Calcula Elo (desacoplado del proveedor: solo recibe un DataFrame).
    df_elo = calcular_elo(df_raw)
    guardar(df_elo, opciones.output_elo)

    # 3. Calcula metricas historicas (desacoplado del proveedor).
    df_final = calcular_metricas(df_elo)
    guardar(df_final, opciones.output)


if __name__ == "__main__":
    main()
