import numpy as np
import pandas as pd
from unittest.mock import Mock, patch

from football_project.dataset.scripts.equipos import Equipos
from football_project.next_matches.providers.fixture_download import (
    FixtureDownloadFeed,
    FixtureDownloadNextMatchesProvider,
)
from tests.fakes import FakeRespuesta, FakeSesion, reloj
from football_project.ml_liga.season import simular
from football_project.ml_liga.service import partidos_pendientes


def _tabla(n=20):
    return {f"e{i}": (0, 0, 0) for i in range(n)}


def test_probabilidades_suman_uno_y_son_deterministas():
    tabla = _tabla()
    partidos = [(f"e{i}", f"e{j}", 1.4, 1.1) for i in range(20) for j in range(20) if i != j]
    a = simular(tabla, partidos, n=2_000, semilla=7, bloque=700)
    b = simular(tabla, partidos, n=2_000, semilla=7, bloque=700)
    assert a == b
    for fila in a:
        assert abs(sum(fila["posiciones"]) - 1) < 1e-9
    assert abs(sum(f["titulo"] for f in a) - 1) < 1e-9
    assert abs(sum(f["descenso"] for f in a) - 3) < 1e-9
    assert abs(sum(f["champions"] for f in a) - 4) < 1e-9


def test_equipo_muy_fuerte_gana_y_equipo_muy_flojo_desciende():
    tabla = _tabla(4)
    partidos = []
    for r in range(3):
        for i in range(4):
            for j in range(4):
                if i != j:
                    fuerte = 8.0 if i == 0 else 0.01 if i == 3 else 1.0
                    flojo = 8.0 if j == 0 else 0.01 if j == 3 else 1.0
                    partidos.append((f"e{i}", f"e{j}", fuerte, flojo))
    res = simular(tabla, partidos, n=500, semilla=1)
    por_equipo = {f["equipo"]: f for f in res}
    assert por_equipo["e0"]["titulo"] == 1.0
    assert por_equipo["e3"]["posiciones"][3] == 1.0


def test_sin_partidos_pendientes_la_tabla_actual_se_mantiene():
    tabla = {"a": (10, 5, 1), "b": (7, 3, 3), "c": (7, 2, 3)}
    res = simular(tabla, [], n=50, semilla=1)
    assert [f["equipo"] for f in res] == ["a", "b", "c"]


def test_pendientes_es_calendario_menos_lo_jugado_esta_temporada():
    historico = pd.DataFrame(
        {
            "temporada": ["2025/2026", "2026/2027"],
            "fecha_partido": ["2026-05-01", "2026-08-15"],
            "equipo_local": ["celta", "celta"],
            "equipo_visitante": ["sevilla", "getafe"],
            "goles_local": [1, 2],
            "goles_visitante": [0, 2],
        }
    )
    calendario = pd.DataFrame(
        {
            "fecha_partido": pd.to_datetime(["2026-08-15", "2026-12-01"]),
            "equipo_local": ["celta", "celta"],
            "equipo_visitante": ["getafe", "sevilla"],
        }
    )
    from football_project.api import analytics

    pendientes = partidos_pendientes(analytics.prepare(historico), calendario)
    assert pendientes["equipo_visitante"].tolist() == ["sevilla"]


def test_proveedor_calendario_incluye_partidos_pasados():
    sesion = FakeSesion(FakeRespuesta([
        {"DateUtc": "2000-01-01 20:00:00Z", "HomeTeam": "Real Madrid", "AwayTeam": "Sevilla FC"},
        {"DateUtc": "2100-01-01 20:00:00Z", "HomeTeam": "Athletic Club", "AwayTeam": "Celta"},
    ]))
    ahora = reloj("2026-12-05 12:00")
    proveedor = FixtureDownloadNextMatchesProvider(
        FixtureDownloadFeed(sesion, Equipos(), ahora), Equipos(), ahora
    )
    assert len(proveedor.calendario()) == 2
    assert len(proveedor.obtener_proximos()) == 1
