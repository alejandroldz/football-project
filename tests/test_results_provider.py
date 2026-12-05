import json
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from football_project.dataset.scripts.equipos import normalizar_equipo
from football_project.next_matches.providers.fixture_download import (
    FixtureDownloadNextMatchesProvider,
)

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


class _Respuesta:
    def raise_for_status(self):
        pass

    def json(self):
        return json.loads(FIXTURE.read_text())


def _proveedor():
    with patch(
        "football_project.next_matches.providers.fixture_download.requests.get",
        return_value=_Respuesta(),
    ):
        proveedor = FixtureDownloadNextMatchesProvider()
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
