import json
from pathlib import Path
import pandas as pd

from football_project.dataset.scripts.equipos import normalizar_equipo
from football_project.next_matches.providers.fixture_download import (
    FixtureDownloadFeed,
    FixtureDownloadResultsProvider,
)
from tests.fakes import FakeRespuesta, FakeSesion, reloj

FIXTURE = Path(__file__).parent / "fixture_feed_laliga.json"

# Los 20 equipos de la temporada 2026/2027 según fixturedownload (feed real
# grabado el 5 dic 2026) y según football-data ya normalizados (laliga.csv).
NOMBRES_FIXTUREDOWNLOAD = [
    "Athletic Club", "Atlético de Madrid", "CA Osasuna", "Celta",
    "Deportivo Alavés", "Elche CF", "FC Barcelona", "Getafe CF", "Levante UD",
    "Málaga CF", "R. Racing Club", "RC Deportivo", "RCD Espanyol de Barcelona",
    "Rayo Vallecano", "Real Betis", "Real Madrid", "Real Sociedad",
    "Sevilla FC", "Valencia CF", "Villarreal CF",
]
NOMBRES_FOOTBALL_DATA = {
    "alaves", "athletic bilbao", "atletico madrid", "barcelona", "celta",
    "deportivo la coruna", "elche", "espanyol", "getafe", "levante", "malaga",
    "osasuna", "racing santander", "rayo vallecano", "real betis",
    "real madrid", "real sociedad", "sevilla", "valencia", "villarreal",
}


def _proveedor():
    sesion = FakeSesion(FakeRespuesta(json.loads(FIXTURE.read_text(encoding="utf-8"))))
    feed = FixtureDownloadFeed(sesion, reloj("2026-12-05 12:00"))
    proveedor = FixtureDownloadResultsProvider(feed)
    return proveedor, proveedor.resultados()


def test_resultados_esquema_canonico():
    _, df = _proveedor()
    assert list(df.columns) == [
        "temporada", "fecha_partido", "hora_inicio",
        "equipo_local", "equipo_visitante",
        "goles_local", "goles_visitante", "resultado_final",
    ]
    # El partido sin marcador (Rayo - Athletic) no es un resultado.
    assert len(df) == 3
    assert str(df["goles_local"].dtype) == "Int64"


def test_resultados_valores():
    _, df = _proveedor()
    alaves = df[df["equipo_local"] == "alaves"].iloc[0]
    assert alaves["goles_local"] == 3 and alaves["goles_visitante"] == 0
    assert alaves["resultado_final"] == "H"
    assert alaves["fecha_partido"] == pd.Timestamp("2026-08-15")
    racing = df[df["equipo_local"] == "racing santander"].iloc[0]
    assert racing["resultado_final"] == "D"
    sevilla = df[df["equipo_local"] == "sevilla"].iloc[0]
    assert sevilla["resultado_final"] == "A" or sevilla["resultado_final"] == "H"
    assert set(df["resultado_final"]) <= {"H", "D", "A"}


def test_los_20_equipos_coinciden_con_football_data():
    """Cada nombre del feed fixturedownload normaliza a un equipo conocido de
    football-data: sin correspondencia, sus partidos se perderían al combinar."""
    normalizados = {normalizar_equipo(nombre) for nombre in NOMBRES_FIXTUREDOWNLOAD}
    assert normalizados == NOMBRES_FOOTBALL_DATA


# --- Cadena fija: football-data.org y, si falla, fixturedownload ---

from football_project.dataset.providers.resultados import ProveedoresEncadenados
from football_project.dataset.providers.football_data_org import (
    FootballDataOrgNextMatchesProvider,
    FootballDataOrgResultsProvider,
)


class _Fallo:
    def resultados(self):
        raise RuntimeError("caido")


class _Exito:
    def __init__(self, df):
        self._df = df

    def resultados(self):
        return self._df


def test_cadena_usa_el_primero_si_funciona():
    df = pd.DataFrame({"x": [1]})
    cadena = ProveedoresEncadenados([_Exito(df), _Fallo()])
    assert cadena.resultados() is df


def test_cadena_cae_en_la_reserva_si_el_primero_falla():
    df = pd.DataFrame({"x": [2]})
    cadena = ProveedoresEncadenados([_Fallo(), _Exito(df)])
    assert cadena.resultados() is df


def test_cadena_falla_si_fallan_todos():
    import pytest

    cadena = ProveedoresEncadenados([_Fallo(), _Fallo()])
    with pytest.raises(RuntimeError, match="caido"):
        cadena.resultados()


# --- football-data.org: respuesta grabada con la forma real de la API v4 ---

RESPUESTA_FDO = {
    "matches": [
        {
            "utcDate": "2026-08-15T17:30:00Z",
            "status": "FINISHED",
            "homeTeam": {"name": "Deportivo Alavés"},
            "awayTeam": {"name": "Getafe CF"},
            "score": {"winner": "HOME_TEAM", "fullTime": {"home": 3, "away": 0}},
            "season": {"startDate": "2026-08-01", "endDate": "2027-06-30"},
        },
        {
            "utcDate": "2026-08-16T15:00:00Z",
            "status": "FINISHED",
            "homeTeam": {"name": "Club Atlético de Madrid"},
            "awayTeam": {"name": "Rayo Vallecano de Madrid"},
            "score": {"winner": "AWAY_TEAM", "fullTime": {"home": 1, "away": 2}},
            "season": {"startDate": "2026-08-01", "endDate": "2027-06-30"},
        },
        {
            "utcDate": "2026-12-09T19:00:00Z",
            "status": "TIMED",
            "homeTeam": {"name": "Real Madrid CF"},
            "awayTeam": {"name": "FC Barcelona"},
            "score": {"winner": None, "fullTime": {"home": None, "away": None}},
            "season": {"startDate": "2026-08-01", "endDate": "2027-06-30"},
        },
    ]
}


class _RespuestaFDO:
    def raise_for_status(self):
        pass

    def json(self):
        return RESPUESTA_FDO


class _SesionFDO:
    def get(self, url, headers=None, params=None, timeout=None):
        assert headers["X-Auth-Token"] == "clave"
        assert params["status"] == "FINISHED"
        return _RespuestaFDO()


def test_fdo_sin_clave_no_disponible():
    import pytest

    with pytest.raises(RuntimeError, match="sin clave"):
        FootballDataOrgResultsProvider(_SesionFDO(), "").resultados()


def test_fdo_resultados_canonicos():
    proveedor = FootballDataOrgResultsProvider(_SesionFDO(), "clave")
    df = proveedor.resultados()
    assert list(df.columns) == [
        "temporada", "fecha_partido", "hora_inicio",
        "equipo_local", "equipo_visitante",
        "goles_local", "goles_visitante", "resultado_final",
    ]
    assert len(df) == 2  # el partido sin jugar no es resultado
    alaves = df[df["equipo_local"] == "alaves"].iloc[0]
    assert (alaves["goles_local"], alaves["goles_visitante"], alaves["resultado_final"]) == (3, 0, "H")
    atleti = df[df["equipo_local"] == "atletico madrid"].iloc[0]
    assert atleti["equipo_visitante"] == "rayo vallecano"
    assert atleti["resultado_final"] == "A"
    assert set(df["temporada"]) == {"2026/2027"}


def test_fdo_los_20_equipos_tienen_correspondencia():
    """Nombres reales de la API v4 de football-data.org (temporada 2026/27, consulta del 5 dic 2026):
    cada uno normaliza a un equipo canónico de football-data."""
    nombres_fdo = [
        "Athletic Club", "CA Osasuna", "Club Atlético de Madrid",
        "Deportivo Alavés", "Elche CF", "FC Barcelona", "Getafe CF",
        "Levante UD", "Málaga CF", "RC Celta de Vigo", "RC Deportivo La Coruña",
        "RCD Espanyol de Barcelona", "Rayo Vallecano de Madrid",
        "Real Betis Balompié", "Real Madrid CF",
        "Real Racing Club de Santander", "Real Sociedad de Fútbol",
        "Sevilla FC", "Valencia CF", "Villarreal CF",
    ]
    normalizados = {normalizar_equipo(nombre) for nombre in nombres_fdo}
    assert normalizados == NOMBRES_FOOTBALL_DATA


def test_cadena_salta_si_devuelve_vacio():
    df = pd.DataFrame({"x": [3]})
    cadena = ProveedoresEncadenados([_Exito(pd.DataFrame()), _Exito(df)])
    assert cadena.resultados() is df


def test_cadena_vacio_en_todos_devuelve_vacio():
    cadena = ProveedoresEncadenados([_Exito(pd.DataFrame()), _Exito(pd.DataFrame())])
    assert cadena.resultados().empty


def test_fdo_proximos_solo_los_no_jugados_y_normalizados():
    class Sesion:
        def get(self, url, headers=None, params=None, timeout=None):
            assert params["status"] == "SCHEDULED,TIMED"
            return _RespuestaFDO()

    df = FootballDataOrgNextMatchesProvider(Sesion(), "clave", reloj("2026-08-01")).obtener_proximos()
    assert list(df.columns) == ["fecha_partido", "equipo_local", "equipo_visitante"]
    assert len(df) == 3  # el doble de la respuesta grabada no filtra por estado: lo hace la API
    despues = FootballDataOrgNextMatchesProvider(Sesion(), "clave", reloj("2026-12-01")).obtener_proximos()
    assert len(despues) == 1  # los que ya empezaron no son próximos
    assert df.iloc[0]["equipo_local"] == "alaves"
    assert FootballDataOrgNextMatchesProvider(Sesion(), "clave", reloj("2026-08-01")).obtener_proximos(1).shape[0] == 1


def test_cadena_tambien_sirve_para_proximos():
    class Proximos:
        def __init__(self, df):
            self._df = df

        def obtener_proximos(self, limite=None):
            if self._df is None:
                raise RuntimeError("caido")
            return self._df

    df = pd.DataFrame({"x": [1]})
    assert ProveedoresEncadenados([Proximos(None), Proximos(df)]).obtener_proximos(10) is df


def _fdo(partidos):
    return FakeSesion(FakeRespuesta({"matches": partidos}))


def _partido(local, visitante, utc, marcador=None):
    return {
        "utcDate": utc, "status": "FINISHED" if marcador else "TIMED", "season": {"startDate": "2026-08-15"},
        "homeTeam": {"name": local}, "awayTeam": {"name": visitante},
        "score": {"fullTime": {"home": marcador[0] if marcador else None,
                               "away": marcador[1] if marcador else None}},
    }


def test_fdo_ignora_equipo_desconocido():
    sesion = _fdo([_partido("Alavés", "Equipo Fantasma", "2026-08-20T19:00:00Z"),
                   _partido("Alavés", "Rayo Vallecano", "2026-08-21T19:00:00Z")])
    df = FootballDataOrgNextMatchesProvider(sesion, "clave", reloj("2026-08-01")).obtener_proximos()
    assert len(df) == 1 and df.iloc[0]["equipo_visitante"] == "rayo vallecano"


def test_fdo_resultados_sin_marcador_no_cuentan():
    sesion = _fdo([_partido("Alavés", "Rayo Vallecano", "2026-08-21T19:00:00Z")])
    assert FootballDataOrgResultsProvider(sesion, "clave").resultados().empty


def test_fdo_la_hora_se_pasa_a_madrid():
    sesion = _fdo([_partido("Alavés", "Rayo Vallecano", "2026-08-21T22:30:00Z")])
    df = FootballDataOrgNextMatchesProvider(sesion, "clave", reloj("2026-08-01")).obtener_proximos()
    # 22:30 UTC en agosto son las 00:30 del día siguiente en Madrid
    assert df.iloc[0]["fecha_partido"] == pd.Timestamp("2026-08-22")


def test_fdo_sin_clave_no_llama_a_la_api():
    import pytest

    sesion = _fdo([])
    with pytest.raises(RuntimeError):
        FootballDataOrgNextMatchesProvider(sesion, "", reloj("2026-08-01")).obtener_proximos()
    assert sesion.llamadas == []


def test_las_fuentes_escriben_la_temporada_igual_que_el_historico():
    """La clave del partido incluye la temporada: las tres fuentes (football-data,
    football-data.org y fixturedownload) y el histórico guardado usan 'AAAA/AAAA+1'."""
    import re

    guardada = pd.read_csv("data/raw/laliga.csv")["temporada"].iloc[-1]
    assert re.fullmatch(r"\d{4}/\d{4}", guardada)

    _, fixture = _proveedor()
    sesion = FakeSesion(FakeRespuesta({"matches": [_partido("Alavés", "Rayo Vallecano", "2026-08-21T19:00:00Z", (1, 0))]}))
    fdo = FootballDataOrgResultsProvider(sesion, "clave").resultados()
    assert set(fixture["temporada"]) == set(fdo["temporada"]) == {"2026/2027"}

    from football_project.dataset.providers import football_data
    fuente = open(football_data.__file__).read()
    assert 'f"{anio}/{anio + 1}"' in fuente  # football-data.co.uk, la fuente del histórico
