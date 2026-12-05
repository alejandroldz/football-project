from datetime import date
from unittest.mock import Mock

import pandas as pd
import pytest
from botocore.exceptions import ClientError
from fastapi.testclient import TestClient

from football_project.api import deps, history
from football_project.ml_1x2.contracts.contracts import MatchPrediction
from football_project.ml_1x2.predictor import Predictor
from football_project.repositories.factory import create_medio, create_model_repository, create_repository
from football_project.repositories.implementations.csv import CsvPredictionHistoryRepository
from football_project.repositories.implementations.memory import MemoryPredictionHistoryRepository
from football_project.repositories.implementations.r2 import R2PredictionHistoryRepository
from tests.fakes import FakeR2, app_de_prueba, history_repo


def pred(local="a", visitante="b", fecha=date(2026, 11, 20), probs=(0.6, 0.25, 0.15), label="H"):
    return MatchPrediction(
        local=local, visitante=visitante, fecha=fecha,
        probabilidad_local=probs[0], probabilidad_empate=probs[1],
        probabilidad_visitante=probs[2], prediction=label,
    )


def repo(tmp_path, hoy=date(2026, 11, 29)):
    return history_repo(tmp_path, hoy=lambda: hoy)


def test_get_without_file_is_empty(tmp_path):
    r = repo(tmp_path)
    assert not r.exists()
    assert r.get().empty


def test_save_and_get_roundtrip_with_date_filter(tmp_path):
    r = repo(tmp_path)
    r.save([pred(), pred("c", "d", date(2026, 12, 5))])
    df = r.get()
    assert list(df["local"]) == ["a", "c"]
    assert "origen" not in df.columns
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
    assert isinstance(create_medio("csv", root=tmp_path).historial("data/history/predictions.csv"), CsvPredictionHistoryRepository)
    assert isinstance(create_medio("memory").historial("data/history/predictions.csv"), MemoryPredictionHistoryRepository)
    with pytest.raises(ValueError):
        create_repository("data/raw/laliga.csv", provider="memory")
    with pytest.raises(ValueError):
        create_model_repository("1x2", provider="memory")
    with pytest.raises(ValueError):
        create_medio("otro")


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


PARTIDOS = pd.DataFrame({
    "fecha_partido": ["2026-11-20", "2026-11-21", "2026-11-22"],
    "equipo_local": ["a", "c", "e"],
    "equipo_visitante": ["b", "d", "f"],
    "resultado_final": ["H", "A", "D"],
    "goles_local": [2, 0, 1],
    "goles_visitante": [0, 1, 1],
})


def historial(tmp_path):
    r = repo(tmp_path)
    r.save([pred(), pred("c", "d", date(2026, 11, 21), (0.5, 0.3, 0.2)),
            pred("e", "f", date(2026, 11, 22), (0.2, 0.3, 0.5), "A"),
            pred("g", "h", date(2026, 12, 5))])
    return r


def test_resolver_and_resumen(tmp_path):
    df = history.resolver(historial(tmp_path).get(), PARTIDOS)
    por = df.set_index("local")
    assert por.loc["a", "acierto"] == True  # noqa: E712
    assert por.loc["c", "acierto"] == False  # noqa: E712
    assert pd.isna(por.loc["g", "acierto"])
    assert history.resumen(df) == {"total": 4, "resueltos": 3, "pendientes": 1}


def test_resumen_without_resolved_matches(tmp_path):
    df = history.resolver(historial(tmp_path).get(), PARTIDOS.iloc[0:0])
    r = history.resumen(df)
    assert r == {"total": 4, "resueltos": 0, "pendientes": 4}
    assert history.registros(df)[0]["resultado"] is None


class FakeMatches:
    def stamp(self):
        return None

    def get_all(self):
        return PARTIDOS


def client(tmp_path):
    app = app_de_prueba()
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


def test_frontend_history_page_renders(frontend_page, tmp_path):
    df = history.resolver(historial(tmp_path).get(), PARTIDOS)
    payload = {"partidos": history.registros(df), "resumen": history.resumen(df)}

    at = frontend_page("historial", {"/history": (payload, None)})
    assert not at.exception
    assert any(caption.value == "4 partidos" for caption in at.caption)

    at.pills(key="historial_estado").set_value("Fallados").run()
    assert not at.exception
    assert any(caption.value == "2 partidos" for caption in at.caption)


def test_unchanged_future_prediction_keeps_original_row(tmp_path):
    r = repo(tmp_path)
    r.save([pred("c", "d", date(2026, 12, 5))])
    antes = (tmp_path / 'predictions.csv').read_bytes()
    r.save([pred("c", "d", date(2026, 12, 5))])
    assert (tmp_path / 'predictions.csv').read_bytes() == antes
    r.save([pred("c", "d", date(2026, 12, 5), probs=(0.5, 0.3, 0.2))])
    assert (tmp_path / 'predictions.csv').read_bytes() != antes
    assert float(r.get().loc[0, "probabilidad_local"]) == 0.5


def test_predictor_guardar_writes_all_predictions_once(tmp_path):
    r = repo(tmp_path)
    Predictor(predictor=FakeInner(), historial=r).guardar([pred("a", "b"), pred("c", "d", date(2026, 12, 5))])
    assert len(r.get()) == 2




def pred_goles(local="a", visitante="b", fecha=date(2026, 12, 5), mas_2_5=0.6):
    from football_project.ml_goals.contracts.contracts import GoalsPrediction

    return GoalsPrediction(
        local=local, visitante=visitante, fecha=fecha,
        goles_esperados_local=1.6, goles_esperados_visitante=1.2,
        total_mas={"0.5": 0.9, "1.5": 0.7, "2.5": mas_2_5, "3.5": 0.3, "4.5": 0.1},
        local_mas={"1.5": 0.4}, visitante_mas={"1.5": 0.3},
        marcadores_probables={"1-1": 0.12},
    )


def test_save_goals_se_acopla_a_la_fila_existente(tmp_path):
    r = repo(tmp_path)
    r.save([pred("c", "d", date(2026, 12, 5))])
    r.save_goals([pred_goles("c", "d", date(2026, 12, 5))])
    fila = r.get().iloc[0]
    assert fila["prediction_goles"] == "MAS_2_5"
    assert float(fila["probabilidad_mas_2_5"]) == 0.6
    assert float(fila["goles_esperados_local"]) == 1.6
    r.save_goals([pred_goles("c", "d", date(2026, 12, 5), mas_2_5=0.4)])
    assert r.get().iloc[0]["prediction_goles"] == "MENOS_2_5"


def test_r2_historial_reintenta_si_otro_proceso_crea_el_csv(monkeypatch):
    client = FakeR2()
    historial = R2PredictionHistoryRepository("history.csv", client)
    head = client.head

    def head_con_otro_guardado(key):
        anterior = head(key)
        monkeypatch.setattr(client, "head", head)
        historial.save([pred("c", "d")])
        return anterior

    monkeypatch.setattr(client, "head", head_con_otro_guardado)
    historial.save([pred("a", "b")])

    assert historial.get()["local"].tolist() == ["a", "c"]


@pytest.mark.parametrize("guardar_goles_primero", [True, False])
def test_r2_historial_conserva_goles_y_1x2_en_escrituras_concurrentes(monkeypatch, guardar_goles_primero):
    client = FakeR2()
    historial = R2PredictionHistoryRepository("history.csv", client, hoy=lambda: date(2026, 12, 1))
    fecha = date(2026, 12, 5)
    historial.save([pred(fecha=fecha)])
    get = client.get

    def guardar_1x2():
        historial.save([pred(fecha=fecha, probs=(0.7, 0.2, 0.1))])

    def guardar_goles():
        historial.save_goals([pred_goles(fecha=fecha)])

    primero, segundo = (guardar_goles, guardar_1x2) if guardar_goles_primero else (guardar_1x2, guardar_goles)

    def get_con_otro_guardado(key, etag):
        contenido = get(key, etag)
        monkeypatch.setattr(client, "get", get)
        segundo()
        return contenido

    monkeypatch.setattr(client, "get", get_con_otro_guardado)
    primero()

    fila = historial.get().iloc[0]
    assert fila["probabilidad_local"] == 0.7
    assert fila["prediction_goles"] == "MAS_2_5"


@pytest.mark.parametrize(("status", "intentos"), [(412, 3), (403, 1)])
def test_r2_historial_acota_los_reintentos_a_conflictos(monkeypatch, status, intentos):
    client = FakeR2()
    historial = R2PredictionHistoryRepository("history.csv", client)
    error = ClientError({"ResponseMetadata": {"HTTPStatusCode": status}}, "PutObject")
    put = Mock(side_effect=error)
    monkeypatch.setattr(client, "put", put)

    with pytest.raises(ClientError) as fallo:
        historial.save([pred()])

    assert fallo.value is error
    assert put.call_count == intentos


def test_save_goals_no_crea_filas_ni_toca_jugados(tmp_path):
    r = repo(tmp_path)
    r.save([pred(fecha=date(2026, 11, 20))])  # ya jugado
    antes = (tmp_path / 'predictions.csv').read_bytes()
    r.save_goals([pred_goles(fecha=date(2026, 11, 20)), pred_goles("x", "y", date(2026, 12, 5))])
    assert (tmp_path / 'predictions.csv').read_bytes() == antes  # ni el jugado ni el desconocido cambian nada
    r.save_goals([])
    assert (tmp_path / 'predictions.csv').read_bytes() == antes



def test_save_goals_sin_historial_no_crea_archivo(tmp_path):
    r = repo(tmp_path)
    r.save_goals([pred_goles()])
    assert not r.exists()


def test_save_1x2_conserva_las_columnas_de_goles(tmp_path):
    r = repo(tmp_path)
    r.save([pred("c", "d", date(2026, 12, 5))])
    r.save_goals([pred_goles("c", "d", date(2026, 12, 5))])
    r.save([pred("c", "d", date(2026, 12, 5))])  # sin cambios: no se toca
    fila = r.get().iloc[0]
    assert fila["prediction_goles"] == "MAS_2_5"
    r.save([pred("c", "d", date(2026, 12, 5), probs=(0.5, 0.3, 0.2))])  # 1X2 cambia
    fila = r.get().iloc[0]
    assert float(fila["probabilidad_local"]) == 0.5
    assert fila["prediction_goles"] == "MAS_2_5"  # los goles sobreviven


def test_resolver_acierto_goles(tmp_path):
    r = repo(tmp_path, hoy=date(2026, 11, 19))
    r.save([pred(fecha=date(2026, 11, 20)), pred("c", "d", date(2026, 11, 21), (0.5, 0.3, 0.2)),
            pred("g", "h", date(2026, 12, 5))])
    r.save_goals([pred_goles(fecha=date(2026, 11, 20), mas_2_5=0.6),
                  pred_goles("c", "d", date(2026, 11, 21), mas_2_5=0.3)])
    df = history.resolver(r.get(), PARTIDOS)
    por = df.set_index("local")
    assert por.loc["a", "acierto_goles"] == False  # noqa: E712  (dijo MAS 2.5 y fue 2-0)
    assert por.loc["c", "acierto_goles"] == True  # noqa: E712  (dijo MENOS y fue 0-1)
    assert pd.isna(por.loc["g", "acierto_goles"]) or por.loc["g", "acierto_goles"] is pd.NA


def test_resolver_sin_columnas_de_goles_no_las_inventa(tmp_path):
    df = history.resolver(historial(tmp_path).get(), PARTIDOS)
    assert "prediction_goles" not in df.columns
    registro = history.registros(df)[0]
    assert "prediction_goles" not in registro
    assert registro["acierto_goles"] is None


def test_history_endpoint_con_goles(tmp_path):
    r = repo(tmp_path, hoy=date(2026, 11, 19))
    r.save([pred(fecha=date(2026, 11, 20)), pred("c", "d", date(2026, 11, 21), (0.5, 0.3, 0.2))])
    r.save_goals([pred_goles("c", "d", date(2026, 11, 21))])
    c = client(tmp_path)
    c.app.dependency_overrides[deps.get_prediction_history_repository] = lambda: r
    partidos = c.get("/history").json()["partidos"]
    fila = next(p for p in partidos if p["local"] == "c")
    assert fila["prediction_goles"] == "MAS_2_5"
    assert fila["acierto_goles"] is False  # dijo MAS 2.5 y fue 0-1 (MENOS)
