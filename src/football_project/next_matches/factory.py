from football_project.next_matches.interfaces.odds_provider import OddsProvider


def _football_data(sesion, api_key):
    from football_project.next_matches.providers.odds_football_data import FootballDataOddsProvider

    return FootballDataOddsProvider(sesion)


def _the_odds_api(sesion, api_key):
    from football_project.next_matches.providers.odds_the_odds_api import TheOddsApiProvider

    return TheOddsApiProvider(sesion, api_key)


def _mock(sesion, api_key):
    from football_project.next_matches.providers.odds_mock import MockOddsProvider

    return MockOddsProvider()


PROVEEDORES = {"football_data": _football_data, "the_odds_api": _the_odds_api, "mock": _mock}


def create_odds_provider(proveedor: str, sesion, api_key: str) -> OddsProvider:
    """Devuelve el proveedor de cuotas 1X2.

    Valores: football_data (sin clave), the_odds_api (requiere api_key) y mock (tests).
    """
    if proveedor not in PROVEEDORES:
        raise ValueError(f"Proveedor de cuotas no soportado: {proveedor}")
    return PROVEEDORES[proveedor](sesion, api_key)
