import requests

from football_project.composicion import CuotasGuardadas, crear_proveedores
from football_project.dataset.providers.football_data_org import (
    FootballDataOrgNextMatchesProvider,
    FootballDataOrgResultsProvider,
)
from football_project.next_matches.providers.fixture_download import (
    FixtureDownloadNextMatchesProvider,
    FixtureDownloadResultsProvider,
)
from football_project.next_matches.providers.odds_football_data import FootballDataOddsProvider
from tests.fakes import reloj
from tests.memoria import datos_en_memoria


def _crear(entorno, completo):
    return crear_proveedores(datos_en_memoria(), completo, entorno, requests.Session(), reloj("2026-12-05"))


def _tipos(cadena):
    return [type(p) for p in cadena._proveedores]


def test_con_clave_football_data_org_va_primero_y_fixturedownload_de_reserva():
    proveedores = _crear({"FOOTBALL_DATA_API_KEY": "clave"}, completo=False)
    assert _tipos(proveedores.resultados) == [FootballDataOrgResultsProvider, FixtureDownloadResultsProvider]
    assert _tipos(proveedores.proximos) == [FootballDataOrgNextMatchesProvider, FixtureDownloadNextMatchesProvider]


def test_sin_clave_solo_fixturedownload():
    proveedores = _crear({}, completo=False)
    assert _tipos(proveedores.resultados) == [FixtureDownloadResultsProvider]
    assert _tipos(proveedores.proximos) == [FixtureDownloadNextMatchesProvider]


def test_cuotas_guardadas_en_ligero_y_de_la_fuente_en_completo():
    assert isinstance(_crear({}, completo=False).cuotas, CuotasGuardadas)
    assert isinstance(_crear({}, completo=True).cuotas, FootballDataOddsProvider)
