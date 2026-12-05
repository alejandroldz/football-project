"""Entorno fijo para las pruebas.

Las pruebas no deben depender del `.env` de cada máquina (por ejemplo, si el
desarrollador cambia de proveedor de cuotas).
"""

import os
from pathlib import Path

import pytest

ENTORNO_FIJO = {
    "ODDS_PROVIDER": "football_data",
}

os.environ.update(ENTORNO_FIJO)


@pytest.fixture(autouse=True)
def _entorno_de_pruebas(monkeypatch):
    for nombre, valor in ENTORNO_FIJO.items():
        monkeypatch.setenv(nombre, valor)


@pytest.fixture
def frontend_page(monkeypatch):
    """Abre una página desde la entrada real de Streamlit con la API simulada."""
    from streamlit.testing.v1 import AppTest

    frontend = Path(__file__).resolve().parents[1] / "frontend"
    monkeypatch.syspath_prepend(str(frontend))
    import common

    def open_page(page, responses):
        routes = {"/health": ({"status": "ok"}, None), "/league/overview": (None, None)}
        routes.update(responses)
        monkeypatch.setattr(common, "_call", lambda path, **kwargs: routes[path])
        app = AppTest.from_file(str(frontend / "streamlit_app.py"), default_timeout=30).run()
        assert not app.exception
        return app.switch_page(f"app_pages/{page}.py").run()

    common.clear_cache()
    yield open_page
    common.clear_cache()


# --- Fixtures compartidas del modelo de goles ---------------------------------


@pytest.fixture(scope="session")
def _partidos_goles_base():
    """Histórico sintético (400 partidos) con las columnas que usa ml_goals."""
    import numpy as np
    import pandas as pd

    from football_project.ml_goals.trainers.goals_trainer import FEATURES

    n = 400
    rng = np.random.default_rng(0)
    d = pd.DataFrame(rng.normal(size=(n, len(FEATURES))), columns=FEATURES)
    d["prob_local_mercado"] = rng.uniform(0.2, 0.6, n)
    d["prob_empate_mercado"] = 0.25
    d["prob_visitante_mercado"] = 1 - d["prob_local_mercado"] - 0.25
    elo = d["elo_diferencia_ajustada_pre"].clip(-1, 1)
    d["goles_local"] = rng.poisson(np.exp(0.3 + 0.4 * elo))
    d["goles_visitante"] = rng.poisson(np.exp(0.1 - 0.3 * elo))
    d["fecha_partido"] = pd.date_range("2024-01-01", periods=n).astype(str)
    d["partidos_temporada_local_pre"] = 10
    equipos = np.array(["a", "b", "c", "d"])
    d["equipo_local"] = equipos[np.arange(n) % 4]
    d["equipo_visitante"] = equipos[(np.arange(n) + 1) % 4]
    return d


@pytest.fixture
def partidos_goles(_partidos_goles_base):
    """Copia del histórico sintético: cada test puede modificarla."""
    return _partidos_goles_base.copy()


@pytest.fixture(scope="session")
def goles_entrenado(_partidos_goles_base, tmp_path_factory):
    """Modelo de goles entrenado una vez: (resultados, repositorio de modelos)."""
    from football_project.ml_goals.trainers.goals_trainer import GoalsTrainer
    from tests.fakes import model_repo

    trainer = GoalsTrainer("goles", "1", con_cuotas=True)
    results = trainer.train(_partidos_goles_base)
    repo = model_repo(tmp_path_factory.mktemp("goles"))
    trainer.save_bundle(results, repo)
    return results, repo


@pytest.fixture
def prediccion_goles():
    """Fábrica de `GoalsPrediction` válidas."""
    from datetime import date

    from football_project.ml_goals.contracts.contracts import GoalsPrediction

    def crear(local="A", visitante="B"):
        return GoalsPrediction(
            local=local, visitante=visitante, fecha=date(2025, 1, 1),
            goles_esperados_local=1.6, goles_esperados_visitante=1.1,
            total_mas={"2.5": 0.5}, local_mas={"1.5": 0.4}, visitante_mas={"1.5": 0.3},
            marcadores_probables={"1-1": 0.12, "1-0": 0.1},
        )

    return crear


@pytest.fixture(autouse=True)
def _sin_datos_cacheados():
    from football_project.api import deps

    deps.get_datos.cache_clear()
    yield
    deps.get_datos.cache_clear()
