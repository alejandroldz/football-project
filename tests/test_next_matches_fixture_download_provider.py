from football_project.dataset.scripts.equipos import Equipos
from football_project.next_matches.providers.fixture_download import (
    FixtureDownloadFeed,
    FixtureDownloadNextMatchesProvider,
)
from tests.fakes import FakeRespuesta, FakeSesion, reloj


def _partido(fecha, local, visitante):
    return {"DateUtc": fecha, "HomeTeam": local, "AwayTeam": visitante}


def _obtener(partidos, limite=None):
    ahora = reloj("2026-12-05 12:00")
    feed = FixtureDownloadFeed(FakeSesion(FakeRespuesta(partidos)), Equipos(), ahora)
    return FixtureDownloadNextMatchesProvider(feed, Equipos(), ahora).obtener_proximos(limite)


def test_devuelve_los_n_siguientes_normalizados_y_ordenados():
    partidos = [
        _partido("2100-02-01 20:00:00Z", "R. Racing Club", "FC Barcelona"),
        _partido("2000-01-01 20:00:00Z", "Real Madrid", "Sevilla FC"),
        _partido("2100-01-01 20:00:00Z", "Athletic Club", "Celta"),
    ]
    df = _obtener(partidos, limite=1)
    assert df["equipo_local"].tolist() == ["athletic bilbao"]
    assert df["equipo_visitante"].tolist() == ["celta"]

    df = _obtener(partidos)
    assert df["equipo_local"].tolist() == ["athletic bilbao", "racing santander"]


def test_el_reloj_inyectado_decide_cuales_son_proximos():
    partidos = [_partido("2026-12-06 20:00:00Z", "Real Madrid", "Sevilla FC")]
    ahora = reloj("2026-12-07 00:00")
    feed = FixtureDownloadFeed(FakeSesion(FakeRespuesta(partidos)), Equipos(), ahora)
    assert FixtureDownloadNextMatchesProvider(feed, Equipos(), ahora).obtener_proximos().empty


def test_omite_equipos_desconocidos():
    df = _obtener([_partido("2100-01-01 20:00:00Z", "Equipo Raro", "Celta")])
    assert df.empty
