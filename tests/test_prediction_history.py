from datetime import date

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from football_project.api import deps, history
from football_project.api.app import create_app
from football_project.ml.contracts.contracts import MatchPrediction
from football_project.ml.predictor import Predictor
from football_project.repositories.factory import create_prediction_history_repository
from football_project.repositories.providers.csv_prediction_history_repository import (
    CsvPredictionHistoryRepository,
)


def pred(local="a", visitante="b", fecha=date(2026, 11, 20), probs=(0.6, 0.25, 0.15), label="H"):
    return MatchPrediction(
        local=local, visitante=visitante, fecha=fecha,
        probabilidad_local=probs[0], probabilidad_empate=probs[1],
        probabilidad_visitante=probs[2], prediction=label,
    )


def repo(tmp_path, hoy=date(2026, 11, 29)):
    return CsvPredictionHistoryRepository(tmp_path, hoy=lambda: hoy)


def test_get_without_file_is_empty(tmp_path):
    r = repo(tmp_path)
    assert not r.exists()
    assert r.get().empty


def test_save_and_get_roundtrip_with_date_filter(tmp_path):
    r = repo(tmp_path)
    r.save([pred(), pred("c", "d", date(2026, 12, 5))], origen="backfill")
    df = r.get()
    assert list(df["local"]) == ["a", "c"]
    assert set(df["origen"]) == {"backfill"}
    assert list(r.get(desde=date(2026, 12, 1))["local"]) == ["c"]
    assert list(r.get(hasta=date(2026, 11, 30))["local"]) == ["a"]
    assert list(r.get(desde=date(2026, 12, 1), hasta=date(2026, 11, 1))["local"]) == []


def test_future_prediction_is_updated_but_played_one_is_kept(tmp_path):
    r = repo(tmp_path)
    r.save([pred(fecha=date(2026, 11, 20)), pred("c", "d", date(2026, 12, 5))])
    r.save([pred(fecha=date(2026, 11, 20), probs=(0.1, 0.1, 0.8), label="A"),
            pred("c", "d", date(2026, 12, 5), probs=(0.1, 0.1, 0.8), label="A")])
    df = r.get().set_index("local")
    assert df.loc["a", "prediction"] == "H"
    assert df.loc["c", "prediction"] == "A"
    assert len(df) == 2


def test_factory_returns_csv_repository(tmp_path):
    assert isinstance(create_prediction_history_repository(base_dir=tmp_path), CsvPredictionHistoryRepository)
    with pytest.raises(ValueError):
        create_prediction_history_repository("otro")


class FakeInner:
    manifest = {"feature_columns": []}

    def predict(self, row):
        return pred(row["equipo_local"], row["equipo_visitante"])

    def predict_request(self, input_data, local, visitante, fecha):
        return pred(local, visitante, fecha)


class Dummy:
    def model_dump(self):
        return {}


def test_predictor_saves_only_when_asked(tmp_path):
    r = repo(tmp_path)
    p = Predictor(predictor=FakeInner(), historial=r)
    row = pd.Series({"equipo_local": "a", "equipo_visitante": "b"})
    assert p.predict(row) == pred()
    assert not r.exists()
    assert p.predict(row, guardar=True) == pred()
    assert len(r.get()) == 1
    p.predict_request(Dummy(), "c", "d", date(2026, 12, 5), guardar=True)
    assert len(r.get()) == 2


def test_predictor_default_repository_is_created_lazily(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    p = Predictor(predictor=FakeInner())
    p.predict(pd.Series({"equipo_local": "a", "equipo_visitante": "b"}), guardar=True)
    assert (tmp_path / "data/history/predictions.csv").is_file()


PARTIDOS = pd.DataFrame({
    "fecha_partido": ["2026-11-20", "2026-11-21", "2026-11-22"],
    "equipo_local": ["a", "c", "e"],
    "equipo_visitante": ["b", "d", "f"],
    "resultado_final": ["H", "A", "D"],
    "goles_local": [2, 0, 1],
    "goles_visitante": [0, 1, 1],
    "prob_local_mercado": [0.5, 0.5, 0.3],
    "prob_empate_mercado": [0.3, 0.3, 0.3],
    "prob_visitante_mercado": [0.2, 0.2, 0.4],
})


def historial(tmp_path):
    r = repo(tmp_path)
    r.save([pred(), pred("c", "d", date(2026, 11, 21), (0.5, 0.3, 0.2)),
            pred("e", "f", date(2026, 11, 22), (0.2, 0.3, 0.5), "A"),
            pred("g", "h", date(2026, 12, 5))], origen="backfill")
    return r


def test_resolver_and_resumen(tmp_path):
    df = history.resolver(historial(tmp_path).get(), PARTIDOS)
    por = df.set_index("local")
    assert por.loc["a", "acierto"] == True  # noqa: E712
    assert por.loc["c", "acierto"] == False  # noqa: E712
    assert pd.isna(por.loc["g", "acierto"])
    assert por.loc["e", "mercado"] == "A"
    r = history.resumen(df)
    assert (r["total"], r["resueltos"], r["pendientes"], r["aciertos"]) == (4, 3, 1, 1)
    assert r["accuracy"] == 33.3
    assert r["racha"] == -2
    assert 0 < r["brier"] < 2 and r["log_loss"] > 0
    assert r["acumulado"][-1]["partidos"] == 3
    assert sum(c["partidos"] for c in r["calibracion"]) == 3
    assert r["por_origen"][0]["origen"] == "backfill"
    assert r["mercado"]["partidos"] == 3


def test_resumen_without_resolved_matches(tmp_path):
    df = history.resolver(historial(tmp_path).get(), PARTIDOS.iloc[0:0])
    r = history.resumen(df)
    assert r["resueltos"] == 0 and r["accuracy"] is None and r["acumulado"] == []
    assert history.registros(df)[0]["resultado"] is None


class FakeMatches:
    def get_all(self):
        return PARTIDOS


def client(tmp_path):
    deps.get_repository.cache_clear()
    app = create_app()
    app.dependency_overrides[deps.get_repository] = lambda: FakeMatches()
    app.dependency_overrides[deps.get_prediction_history_repository] = lambda: historial(tmp_path)
    app.dependency_overrides[deps.get_predictor] = lambda: None
    return TestClient(app)


def test_history_endpoint(tmp_path):
    body = client(tmp_path).get("/history").json()
    assert len(body["partidos"]) == 4
    assert body["resumen"]["resueltos"] == 3
    filtrado = client(tmp_path).get("/history", params={"desde": "2026-11-21", "hasta": "2026-11-21"}).json()
    assert [p["local"] for p in filtrado["partidos"]] == ["c"]
    assert filtrado["partidos"][0]["acierto"] is False


def test_history_endpoint_empty(tmp_path):
    c = client(tmp_path)
    c.app.dependency_overrides[deps.get_prediction_history_repository] = lambda: repo(tmp_path / "vacio")
    body = c.get("/history").json()
    assert body["partidos"] == [] and body["resumen"]["total"] == 0


def test_frontend_history_page_renders(monkeypatch, tmp_path):
    from pathlib import Path

    from streamlit.testing.v1 import AppTest

    df = history.resolver(historial(tmp_path).get(), PARTIDOS)
    payload = {"partidos": history.registros(df), "resumen": history.resumen(df)}
    root = Path(__file__).resolve().parents[1] / "frontend"
    import sys

    monkeypatch.syspath_prepend(str(root))
    import common

    monkeypatch.setattr(common, "_call", lambda *a, **k: (payload, None))
    common.load_history.clear()
    at = AppTest.from_file(str(root / "app_pages/historial.py"), default_timeout=30).run()
    assert not at.exception
    assert any("Acierto" in m.label for m in at.metric)
    at.selectbox(key="historial_estado").select("Fallados").run()
    assert not at.exception
    common.load_history.clear()


def test_unchanged_future_prediction_keeps_original_row(tmp_path):
    r = repo(tmp_path)
    r.save([pred("c", "d", date(2026, 12, 5))])
    antes = r.path.read_bytes()
    r.save([pred("c", "d", date(2026, 12, 5))])
    assert r.path.read_bytes() == antes
    r.save([pred("c", "d", date(2026, 12, 5), probs=(0.5, 0.3, 0.2))])
    assert r.path.read_bytes() != antes
    assert float(r.get().loc[0, "probabilidad_local"]) == 0.5


def test_predictor_guardar_writes_all_predictions_once(tmp_path):
    r = repo(tmp_path)
    Predictor(predictor=FakeInner(), historial=r).guardar([pred("a", "b"), pred("c", "d", date(2026, 12, 5))])
    assert len(r.get()) == 2
