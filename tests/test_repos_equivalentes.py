"""La lógica por encima de los repositorios es la misma con CSV que en memoria."""
import io
from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest

from football_project.dataset import descargar_laliga
from football_project.deployment.update import ULTIMA_COMPLETA, toca_completo
from football_project.next_matches.next_matches_generator import generar_next_matches
from football_project.pipeline import actualizar_datos
from football_project.repositories.datos import Datos
from football_project.repositories.factory import create_datos
from tests.fakes import (
    MemoryMatchRepository,
    MemoryNextMatchesRepository,
    MemoryStateRepository,
)

REAL = pd.read_csv("data/raw/laliga.csv").tail(1500).reset_index(drop=True)
COLUMNAS_RESULTADOS = [
    "temporada", "fecha_partido", "hora_inicio", "equipo_local",
    "equipo_visitante", "goles_local", "goles_visitante", "resultado_final",
]


class Resultados:
    def resultados(self):
        df = REAL[COLUMNAS_RESULTADOS].copy()
        df["fecha_partido"] = pd.to_datetime(df["fecha_partido"])
        return df


class Proximos:
    def obtener_proximos(self, limite=None):
        return pd.DataFrame({
            "fecha_partido": pd.to_datetime(["2099-01-01", "2099-01-02"]),
            "equipo_local": ["Barcelona", "Real Madrid"],
            "equipo_visitante": ["Sevilla", "Betis"],
        })


def _datos_csv(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DATABASE_PROVIDER", "csv")
    from football_project.repositories import config

    monkeypatch.setattr(config.DatabaseConfig, "PROVIDER", "csv")
    return create_datos()


def _datos_memoria():
    return Datos(
        raw=MemoryMatchRepository(),
        elo=MemoryMatchRepository(),
        features=MemoryMatchRepository(),
        proximos=MemoryNextMatchesRepository(),
        estado=MemoryStateRepository(),
    )


def _ejecutar(datos, monkeypatch):
    previo = REAL.iloc[:-5]
    datos.raw.save(previo)
    datos.features.save(previo)
    monkeypatch.setattr(descargar_laliga, "create_results_provider", lambda: Resultados())
    data, features, changed = actualizar_datos(datos, completo=False)
    generar_next_matches(Proximos(), 2, datos.proximos, datos.raw, guardar_como_defecto=True)
    ahora = datetime.now(timezone.utc)
    datos.estado.write(ULTIMA_COMPLETA, (ahora - timedelta(days=8)).isoformat())
    return {
        "changed": changed,
        "raw": datos.raw.get_all(),
        "elo": datos.elo.get_all(),
        "features": datos.features.get_all(),
        "proximos": datos.proximos.get(),
        "toca": toca_completo(datos.estado, _SinModelo(), ahora),
    }


class _SinModelo:
    def load_manifest(self):
        raise FileNotFoundError


def _normal(df):
    """Lo que cambia entre repos es el soporte (texto o memoria), no los datos."""
    return pd.read_csv(io.StringIO(df.to_csv(index=False)))


def test_misma_logica_con_csv_y_en_memoria(tmp_path, monkeypatch):
    memoria = _ejecutar(_datos_memoria(), monkeypatch)
    csv = _ejecutar(_datos_csv(tmp_path, monkeypatch), monkeypatch)
    assert memoria["changed"] is True
    assert len(memoria["raw"]) == len(REAL) and memoria["toca"] is True
    for nombre in ("raw", "elo", "features", "proximos"):
        pd.testing.assert_frame_equal(
            _normal(csv[nombre]), _normal(memoria[nombre]), check_dtype=False, rtol=1e-9, obj=nombre
        )
    assert (csv["changed"], csv["toca"]) == (memoria["changed"], memoria["toca"])


class _Almacen:
    """R2 de mentira: head/get/put con ETag."""

    def __init__(self):
        self.objetos = {}

    def head(self, key):
        return {"ETag": str(hash(self.objetos[key]))} if key in self.objetos else None

    def get(self, key, etag):
        import io

        return io.BytesIO(self.objetos[key])

    def put(self, key, body, info):
        self.objetos[key] = body


def test_estado_r2_y_csv_se_comportan_igual(tmp_path):
    from football_project.repositories.providers.csv_state_repository import CsvStateRepository
    from football_project.repositories.providers.r2_state_repository import R2StateRepository

    for estado in (CsvStateRepository(tmp_path), R2StateRepository("data", _Almacen()), MemoryStateRepository()):
        assert estado.read("a.txt") is None and estado.stamp("a.txt") is None
        estado.write("a.txt", "uno")
        primero = estado.stamp("a.txt")
        assert estado.read("a.txt") == "uno" and primero is not None
        estado.write("a.txt", "dos distinto")
        assert estado.read("a.txt") == "dos distinto" and estado.stamp("a.txt") != primero
