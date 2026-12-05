import argparse
from pathlib import Path

import pandas as pd

from football_project.repositories.factory import create_datos, create_repository

from football_project.dataset.config import DatasetConfig
from football_project.next_matches.config import NEXT_DIR
from football_project.next_matches.factory import (
    create_next_matches_provider,
    create_odds_provider,
)
from football_project.next_matches.next_matches_generator import NextMatchesGenerator
from football_project.repositories.factory import create_next_matches_repository


def argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Genera el CSV de próximos partidos de LaLiga "
            "con ELO y métricas acumuladas."
        ),
    )

    parser.add_argument(
        "-n",
        "--limite",
        type=int,
        default=None,
        help=(
            "Número máximo de próximos partidos a devolver "
            "(ordenados por fecha)."
        ),
    )

    parser.add_argument(
        "--base-dir",
        type=Path,
        default=NEXT_DIR,
        help=(
            "Carpeta base del repositorio de próximos partidos "
            "(por defecto data/next/)."
        ),
    )

    parser.add_argument(
        "--features",
        type=Path,
        default=Path(DatasetConfig.OUTPUT_FEATURES),
        help=(
            "CSV de features históricas para calcular la fecha del "
            "último partido jugado y saltárselo."
        ),
    )

    return parser.parse_args()


def main() -> None:
    opciones = argumentos()

    proveedor = create_next_matches_provider()
    repositorio = create_next_matches_repository(
        base_dir=opciones.base_dir
    )

    despues_de = None

    if opciones.features:
        try:
            df_feat = create_repository(path=opciones.features).get_all()
        except FileNotFoundError:
            df_feat = None

        if df_feat is not None and "fecha_partido" in df_feat.columns:
            fechas = pd.to_datetime(
                df_feat["fecha_partido"],
                errors="coerce",
            )
            despues_de = fechas.max()

    NextMatchesGenerator(
        proveedor,
        repositorio,
        create_datos().raw,
        proveedor_cuotas=create_odds_provider(),
    ).generar(
        limite=opciones.limite,
        despues_de=despues_de,
    )


if __name__ == "__main__":
    main()
