import argparse
import pandas as pd

import os

import requests

from football_project.composicion import ahora_utc, crear_proveedores
from football_project.next_matches.next_matches_generator import NextMatchesGenerator
from football_project.repositories.factory import create_datos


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

    return parser.parse_args()


def main() -> None:
    opciones = argumentos()

    datos = create_datos()
    despues_de = None

    try:
        df_feat = datos.features.get_all()
    except FileNotFoundError:
        df_feat = None

    if df_feat is not None and "fecha_partido" in df_feat.columns:
        despues_de = pd.to_datetime(df_feat["fecha_partido"], errors="coerce").max()

    proveedores = crear_proveedores(datos, True, os.environ, requests.Session(), ahora_utc)
    NextMatchesGenerator(
        proveedores.proximos,
        datos.proximos,
        historico=datos.raw,
        proveedor_cuotas=proveedores.cuotas,
    ).generar(limite=opciones.limite, despues_de=despues_de)


if __name__ == "__main__":
    main()
