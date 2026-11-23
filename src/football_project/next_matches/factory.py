from football_project.next_matches.interfaces.next_matches_provider import (
    NextMatchesProvider,
)


def create_next_matches_provider(proveedor: str | None = None) -> NextMatchesProvider:
    """Devuelve el proveedor de próximos partidos de LaLiga.

    Por defecto usa fixturedownload.com (calendario completo, HTTP puro) y
    football-data.co.uk (solo la jornada semanal) queda como alternativa.
    """
    if proveedor not in (None, "fixture_download", "football_data", "mock"):
        raise ValueError(f"Proveedor no soportado: {proveedor}")

    if proveedor == "mock":
        from football_project.next_matches.providers.mock import MockNextMatchesProvider

        return MockNextMatchesProvider()

    if proveedor == "football_data":
        from football_project.next_matches.providers.football_data import (
            FootballDataNextMatchesProvider,
        )

        return FootballDataNextMatchesProvider()

    from football_project.next_matches.providers.fixture_download import (
        FixtureDownloadNextMatchesProvider,
    )

    return FixtureDownloadNextMatchesProvider()

