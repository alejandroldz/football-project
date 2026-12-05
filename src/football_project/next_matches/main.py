import argparse



from football_project.composicion import crear_proveedores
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
    proveedores = crear_proveedores(datos, True)
    NextMatchesGenerator(
        proveedores.proximos,
        datos.proximos,
        historico=datos.raw,
        proveedor_cuotas=proveedores.cuotas,
    ).generar(limite=opciones.limite)


if __name__ == "__main__":
    main()
