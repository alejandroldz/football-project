"""Contrato: la lógica es la misma con cualquier almacén (carpeta, R2 o memoria)."""
import io
from datetime import date, datetime, timedelta, timezone

import pandas as pd
import pytest

from football_project.dataset import descargar_laliga
from football_project.deployment.update import ULTIMA_COMPLETA, toca_completo
from football_project.next_matches.next_matches_generator import generar_next_matches
from football_project.pipeline import actualizar_datos
from football_project.repositories.datos import Datos
from football_project.repositories.providers.csv_next_matches_repository import (
    CsvNextMatchesRepository,
)
from football_project.repositories.providers.csv_prediction_history_repository import (
    CsvPredictionHistoryRepository,
)
from football_project.repositories.providers.csv_repository import CsvMatchRepository
from football_project.repositories.providers.store_state_repository import (
    StoreStateRepository,
)
from football_project.repositories.stores.local import LocalStore
from football_project.repositories.stores.memory import MemoryStore
from football_project.repositories.stores.r2 import R2Store
from tests.fakes import FakeR2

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


def _almacenes(tmp_path):
    return {
        "carpeta": lambda: LocalStore(tmp_path),
        "r2": lambda: R2Store(FakeR2()),
        "memoria": MemoryStore,
    }


@pytest.fixture(params=["carpeta", "r2", "memoria"])
def store(request, tmp_path):
    return _almacenes(tmp_path)[request.param]()


class _SinModelo:
    def load_manifest(self):
        raise FileNotFoundError


def _datos(store):
    return Datos(
        raw=CsvMatchRepository(store, "data/raw/laliga.csv"),
        elo=CsvMatchRepository(store, "data/raw/laliga_elo.csv"),
        features=CsvMatchRepository(store, "data/processed/laliga_features.csv"),
        proximos=CsvNextMatchesRepository(store, "data/next/next_matches.csv"),
        estado=StoreStateRepository(store, "data"),
        historial=CsvPredictionHistoryRepository(store, "data/history/predictions.csv"),
        modelos=lambda carpeta: _SinModelo(),
    )


def _normal(df):
    """Lo que cambia entre almacenes es el soporte, no los datos."""
    return pd.read_csv(io.StringIO(df.to_csv(index=False)))


def _ejecutar(datos, monkeypatch):
    previo = REAL.iloc[:-5]
    datos.raw.save(previo)
    datos.features.save(previo)
    monkeypatch.setattr(descargar_laliga, "create_results_provider", lambda: Resultados())
    _, _, changed = actualizar_datos(datos, completo=False)
    generar_next_matches(Proximos(), 2, datos.proximos, datos.raw)
    ahora = datetime.now(timezone.utc)
    datos.estado.write(ULTIMA_COMPLETA, (ahora - timedelta(days=8)).isoformat())
    return {
        "changed": changed,
        "raw": _normal(datos.raw.get_all()),
        "elo": _normal(datos.elo.get_all()),
        "features": _normal(datos.features.get_all()),
        "proximos": _normal(datos.proximos.get()),
        "toca": toca_completo(datos.estado, _SinModelo(), ahora),
    }


def test_misma_logica_en_todos_los_almacenes(tmp_path, monkeypatch):
    resultados = {nombre: _ejecutar(_datos(crear()), monkeypatch) for nombre, crear in _almacenes(tmp_path).items()}
    base = resultados["memoria"]
    assert base["changed"] is True and base["toca"] is True
    assert len(base["raw"]) == len(REAL)
    for nombre, otro in resultados.items():
        for clave in ("raw", "elo", "features", "proximos"):
            pd.testing.assert_frame_equal(otro[clave], base[clave], check_dtype=False, rtol=1e-9, obj=f"{nombre}:{clave}")
        assert (otro["changed"], otro["toca"]) == (base["changed"], base["toca"])


def test_contrato_de_repositorios_de_partidos(store):
    frame = pd.DataFrame({
        "fecha_partido": ["2026-12-05"], "equipo_local": ["A"], "equipo_visitante": ["B"],
    })
    repo = CsvMatchRepository(store, "data/matches.csv")
    with pytest.raises(FileNotFoundError):
        repo.get_all()
    assert repo.stamp()[1] is None
    repo.save(frame)
    antes = repo.stamp()
    pd.testing.assert_frame_equal(repo.get_all(), frame)
    assert repo.get_match("A", "B", "2026-12-05")["equipo_local"] == "A"
    repo.save(frame.assign(equipo_local="C"))
    assert repo.stamp() != antes


def test_contrato_de_proximos_historial_y_estado(store):
    frame = pd.DataFrame({
        "fecha_partido": ["2026-12-05", "2026-12-06"], "equipo_local": ["A", "C"], "equipo_visitante": ["B", "D"],
    })
    proximos = CsvNextMatchesRepository(store, "data/next/next_matches.csv")
    assert not proximos.exists()
    proximos.save(frame)
    assert proximos.exists()
    pd.testing.assert_frame_equal(proximos.get(), frame)
    assert len(proximos.get(1)) == 1

    historial = CsvPredictionHistoryRepository(store, "data/history/predictions.csv", hoy=lambda: date(2026, 12, 5))
    assert historial.get().empty and not historial.exists()
    historial.save_goals([])
    assert not historial.exists()
    historial.save([])
    assert historial.exists() and historial.get().empty

    estado = StoreStateRepository(store, "data")
    assert estado.read("a.txt") is None and estado.stamp("a.txt") is None
    estado.write("a.txt", "uno")
    primero = estado.stamp("a.txt")
    assert estado.read("a.txt") == "uno"
    estado.write("a.txt", "dos distinto")
    assert estado.read("a.txt") == "dos distinto" and estado.stamp("a.txt") != primero
