from football_project.next_matches.interfaces.next_matches_provider import (
    NextMatchesProvider,
)


def create_next_matches_provider(proveedor: str | None = None) -> NextMatchesProvider:
    """Devuelve el proveedor de próximos partidos de LaLiga.

    Usa football-data.co.uk vía HTTP puro (requests, sin navegador).
    """
    if proveedor not in (None, "football_data"):
        raise ValueError(f"Proveedor no soportado: {proveedor}")

    from football_project.next_matches.providers.football_data import (
        FootballDataNextMatchesProvider,
    )

    return FootballDataNextMatchesProvider()
