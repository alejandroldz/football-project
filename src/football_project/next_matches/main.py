import argparse
from pathlib import Path

from football_project.next_matches.config import NEXT_DIR
from football_project.next_matches.factory import create_next_matches_provider
from football_project.next_matches.next_matches_generator import NextMatchesGenerator
from football_project.repositories.factory import create_next_matches_repository


def argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Genera el CSV de próximos partidos de LaLiga con ELO y métricas acumuladas.",
    )
    parser.add_argument(
        "-n",
        "--limite",
        type=int,
        default=None,
        help="Número máximo de próximos partidos a devolver (ordenados por fecha).",
    )
    parser.add_argument(
        "--base-dir",
        type=Path,
        default=NEXT_DIR,
        help="Carpeta base del repositorio de próximos partidos (por defecto data/next/).",
    )
    return parser.parse_args()


def main() -> None:
    opciones = argumentos()
    proveedor = create_next_matches_provider()
    repositorio = create_next_matches_repository(base_dir=opciones.base_dir)
    NextMatchesGenerator(proveedor, repositorio).generar(limite=opciones.limite)


if __name__ == "__main__":
    main()
