import os

from football_project.next_matches.interfaces.next_matches_provider import (
    NextMatchesProvider,
)
from football_project.next_matches.interfaces.odds_provider import OddsProvider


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


def create_odds_provider(proveedor: str | None = None) -> OddsProvider:
    """Devuelve el proveedor de cuotas 1X2 según ODDS_PROVIDER.

    Valores: football_data (por defecto, sin clave), the_odds_api (requiere
    THE_ODDS_API_KEY) y mock (tests).
    """
    proveedor = proveedor or os.getenv("ODDS_PROVIDER", "football_data")

    if proveedor == "football_data":
        from football_project.next_matches.providers.odds_football_data import (
            FootballDataOddsProvider,
        )

        return FootballDataOddsProvider()

    if proveedor == "the_odds_api":
        from football_project.next_matches.providers.odds_the_odds_api import (
            TheOddsApiProvider,
        )

        return TheOddsApiProvider()

    if proveedor == "mock":
        from football_project.next_matches.providers.odds_mock import MockOddsProvider

        return MockOddsProvider()

    raise ValueError(f"Proveedor de cuotas no soportado: {proveedor}")
