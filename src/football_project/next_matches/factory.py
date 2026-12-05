from football_project.next_matches.interfaces.odds_provider import OddsProvider


def create_odds_provider(proveedor: str, sesion, api_key: str) -> OddsProvider:
    """Devuelve el proveedor de cuotas 1X2.

    Valores: football_data (sin clave), the_odds_api (requiere api_key) y mock (tests).
    """

    if proveedor == "football_data":
        from football_project.next_matches.providers.odds_football_data import (
            FootballDataOddsProvider,
        )

        return FootballDataOddsProvider(sesion)

    if proveedor == "the_odds_api":
        from football_project.next_matches.providers.odds_the_odds_api import (
            TheOddsApiProvider,
        )

        return TheOddsApiProvider(sesion, api_key)

    if proveedor == "mock":
        from football_project.next_matches.providers.odds_mock import MockOddsProvider

        return MockOddsProvider()

    raise ValueError(f"Proveedor de cuotas no soportado: {proveedor}")
