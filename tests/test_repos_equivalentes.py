"""Contrato: la lógica es la misma con cualquier almacén (carpeta, R2 o memoria)."""
import io
import os
from datetime import date, datetime, timedelta, timezone

import pandas as pd
import pytest

from football_project.dataset import descargar_laliga
from football_project.deployment.update import ULTIMA_COMPLETA, toca_completo
from football_project.next_matches.next_matches_generator import generar_next_matches
from football_project.pipeline import actualizar_datos
from tests.fakes import proveedores
from football_project.repositories.datos import Datos
from football_project.repositories.factory import create_medio
from football_project.repositories.ids_modelos import CARPETAS
from football_project.repositories.implementations.csv import ficheros
from football_project.repositories.implementations.r2 import objetos as objetos_r2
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


def _medios(tmp_path):
    """Los tres medios, siempre elegidos por la factory."""
    return {
        "carpeta": lambda: create_medio("csv", root=tmp_path),
        "r2": lambda: create_medio("r2", client=FakeR2()),
        "memoria": lambda: create_medio("memory"),
    }


@pytest.fixture(params=["carpeta", "r2", "memoria"])
def medio(request, tmp_path):
    return _medios(tmp_path)[request.param]()


class _SinModelo:
    def load_manifest(self):
        raise FileNotFoundError


def _datos(medio):
    return Datos(
        raw=medio.partidos("data/raw/laliga.csv"),
        elo=medio.partidos("data/raw/laliga_elo.csv"),
        features=medio.partidos("data/processed/laliga_features.csv"),
        proximos=medio.proximos("data/next/next_matches.csv"),
        estado=medio.estado("data"),
        historial=medio.historial("data/history/predictions.csv"),
        modelo=lambda carpeta: _SinModelo(),
    )


def _normal(df):
    """Lo que cambia entre almacenes es el soporte, no los datos."""
    return pd.read_csv(io.StringIO(df.to_csv(index=False)))


def _ejecutar(datos, monkeypatch):
    previo = REAL.iloc[:-5]
    datos.raw.save(previo)
    datos.features.save(previo)
    _, _, changed = actualizar_datos(datos, False, proveedores(resultados=Resultados()))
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
    resultados = {nombre: _ejecutar(_datos(crear()), monkeypatch) for nombre, crear in _medios(tmp_path).items()}
    base = resultados["memoria"]
    assert base["changed"] is True and base["toca"] is True
    assert len(base["raw"]) == len(REAL)
    for nombre, otro in resultados.items():
        for clave in ("raw", "elo", "features", "proximos"):
            pd.testing.assert_frame_equal(otro[clave], base[clave], check_dtype=False, rtol=1e-9, obj=f"{nombre}:{clave}")
        assert (otro["changed"], otro["toca"]) == (base["changed"], base["toca"])


def test_contrato_de_repositorios_de_partidos(medio):
    frame = pd.DataFrame({
        "fecha_partido": ["2026-12-05"], "equipo_local": ["A"], "equipo_visitante": ["B"],
    })
    repo = medio.partidos("data/matches.csv")
    with pytest.raises(FileNotFoundError):
        repo.get_all()
    assert repo.stamp()[1] is None
    repo.save(frame)
    antes = repo.stamp()
    pd.testing.assert_frame_equal(repo.get_all(), frame)
    assert repo.get_match("A", "B", "2026-12-05")["equipo_local"] == "A"
    repo.save(frame.assign(equipo_local="C"))
    assert repo.stamp() != antes


def test_contrato_de_proximos_historial_y_estado(medio):
    frame = pd.DataFrame({
        "fecha_partido": ["2026-12-05", "2026-12-06"], "equipo_local": ["A", "C"], "equipo_visitante": ["B", "D"],
    })
    proximos = medio.proximos("data/next/next_matches.csv")
    assert not proximos.exists()
    proximos.save(frame)
    assert proximos.exists()
    pd.testing.assert_frame_equal(proximos.get(), frame)
    assert len(proximos.get(1)) == 1

    historial = medio.historial("data/history/predictions.csv", hoy=lambda: date(2026, 12, 5))
    assert historial.get().empty and not historial.exists()
    historial.save_goals([])
    assert not historial.exists()
    historial.save([])
    assert historial.exists() and historial.get().empty

    estado = medio.estado("data")
    assert estado.read("a.txt") is None and estado.stamp("a.txt") is None
    estado.write("a.txt", "uno")
    primero = estado.stamp("a.txt")
    assert estado.read("a.txt") == "uno"
    estado.write("a.txt", "dos distinto")
    assert estado.read("a.txt") == "dos distinto" and estado.stamp("a.txt") != primero


def _goles(fecha, local, visitante, mas):
    from football_project.ml_goals.contracts.contracts import GoalsPrediction

    return GoalsPrediction(
        local=local, visitante=visitante, fecha=fecha, goles_esperados_local=1.5,
        goles_esperados_visitante=1.0, total_mas={"2.5": mas}, local_mas={"1.5": .4},
        visitante_mas={"1.5": .3}, marcadores_probables={"1-1": .1},
    )


def test_reglas_del_historial_en_todos_los_almacenes(medio):
    from football_project.ml_1x2.contracts.contracts import MatchPrediction

    def pred(fecha, local, p):
        return MatchPrediction(
            local=local, visitante="Z", fecha=fecha, probabilidad_local=p,
            probabilidad_empate=(1 - p) / 2, probabilidad_visitante=(1 - p) / 2, prediction="H",
        )

    hoy = date(2026, 12, 5)
    historial = medio.historial("data/history/predictions.csv", hoy=lambda: hoy)
    pasado, futuro = date(2026, 12, 1), date(2026, 12, 9)
    historial.save([pred(pasado, "A", .5), pred(futuro, "B", .5)])
    historial.save_goals([_goles(pasado, "A", "Z", .9), _goles(futuro, "B", "Z", .9)])
    # Reescritura: el partido pasado no cambia, el futuro se actualiza y conserva sus goles.
    historial.save([pred(pasado, "A", .8), pred(futuro, "B", .6)])
    df = historial.get().set_index("local")
    assert df.loc["A", "probabilidad_local"] == .5
    assert df.loc["B", "probabilidad_local"] == .6
    assert df.loc["B", "prediction_goles"] == "MAS_2_5"
    # Goles: solo se escriben y actualizan los partidos futuros.
    historial.save_goals([_goles(pasado, "A", "Z", .1), _goles(futuro, "B", "Z", .1)])
    df = historial.get().set_index("local")
    assert pd.isna(df.loc["A", "prediction_goles"])
    assert df.loc["B", "prediction_goles"] == "MENOS_2_5"


def test_escritura_local_cambia_el_sello_y_no_deja_restos(tmp_path):
    import os

    ruta = tmp_path / "data/a.csv"
    ficheros.escribir(ruta, b"uno")
    antes = ficheros.sello(ruta)
    os.utime(ruta, ns=(1, 1))
    ficheros.escribir(ruta, b"dos")  # mismo tamaño
    os.utime(ruta, ns=(1, 1))  # mismo mtime
    assert ficheros.sello(ruta) != antes
    assert [p.name for p in ruta.parent.iterdir()] == ["a.csv"]


def test_sello_por_etag_en_r2():
    client = FakeR2()
    assert objetos_r2.sello(client, "k") is None
    objetos_r2.escribir(client, "k", b"uno")
    primero = objetos_r2.sello(client, "k")
    objetos_r2.escribir(client, "k", b"dos")
    assert objetos_r2.sello(client, "k") != primero
    assert objetos_r2.leer(client, "k") == b"dos"


def test_mismo_formato_publicado_en_carpeta_y_r2(tmp_path):
    """Las rutas y los bytes publicados no dependen del medio."""
    client = FakeR2()
    carpeta, r2 = create_medio("csv", root=tmp_path), create_medio("r2", client=client)
    for medio_ in (carpeta, r2):
        medio_.partidos("data/raw/laliga.csv").save(REAL.head(3))
        medio_.estado("data").write("ultima", "x")
        medio_.modelo("models").save({"x": 1}, {"name": "n"})
    assert (tmp_path / "data/raw/laliga.csv").read_bytes() == objetos_r2.leer(client, "data/raw/laliga.csv")
    assert (tmp_path / "data/ultima").read_bytes() == objetos_r2.leer(client, "data/ultima")
    assert (tmp_path / "models/manifest.json").read_bytes() == objetos_r2.leer(client, "models/manifest.json")
    assert sorted(client.objects) == ["data/raw/laliga.csv", "data/ultima", "models/manifest.json", "models/model.joblib"]


def test_r2_repository_real_con_cliente_s3_simulado(monkeypatch):
    import hashlib

    import boto3
    from botocore.exceptions import ClientError

    from football_project.repositories.implementations.r2.cliente import R2Client

    class S3:
        def __init__(self):
            self.objetos = {}

        def head_object(self, Bucket, Key):
            if Key not in self.objetos:
                raise ClientError({"ResponseMetadata": {"HTTPStatusCode": 404}}, "HeadObject")
            return {"ETag": hashlib.md5(self.objetos[Key]).hexdigest()}

        def put_object(self, Bucket, Key, Body, IfMatch=None, IfNoneMatch=None, **kw):
            actual = self.head_object(Bucket, Key)["ETag"] if Key in self.objetos else None
            if (IfNoneMatch and actual) or (IfMatch and IfMatch != actual):
                raise RuntimeError("PreconditionFailed")
            self.objetos[Key] = Body if isinstance(Body, bytes) else Body.read()

        def get_object(self, Bucket, Key, IfMatch):
            assert IfMatch == self.head_object(Bucket, Key)["ETag"]
            return {"Body": io.BytesIO(self.objetos[Key])}

    s3 = S3()
    for nombre in ("R2_ENDPOINT_URL", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY"):
        monkeypatch.setenv(nombre, "x")
    monkeypatch.setenv("R2_BUCKET", "b")
    monkeypatch.setattr(boto3, "client", lambda *a, **k: s3)
    client = R2Client(prefix="v1/")
    objetos_r2.escribir(client, "data/a.csv", b"uno")
    objetos_r2.escribir(client, "data/a.csv", b"dos")
    assert objetos_r2.leer(client, "data/a.csv") == b"dos"
    assert list(s3.objetos) == ["v1/data/a.csv"]
    assert objetos_r2.leer(client, "data/otro.csv") is None


def test_contrato_de_modelos_en_todos_los_almacenes(medio):

    for modelo in CARPETAS:
        repo = medio.modelo(CARPETAS[modelo])
        assert not repo.exists()
        with pytest.raises(FileNotFoundError):
            repo.load()
        with pytest.raises(FileNotFoundError):
            repo.load_manifest()
        repo.save({"x": 1}, {"name": "n"})
        antes = repo.stamp()
        assert repo.exists()
        assert repo.load() == ({"x": 1}, {"name": "n"})
        repo.save({"x": list(range(500))}, {"name": "n"})
        assert repo.stamp() != antes


def _abridor(medio):
    """Abre cada modelo por id, siempre el mismo repositorio (como hace create_datos)."""
    abiertos = {}
    return lambda id: abiertos.setdefault(id, medio.modelo(CARPETAS[id]))


def test_entrenar_guardar_y_predecir_en_todos_los_almacenes(medio, goles_entrenado, partidos_goles):
    """El mismo modelo entrenado se guarda y se carga igual en carpeta, R2 y memoria."""
    from football_project.ml_goals.predictor import cargar_predictor

    abrir = _abridor(medio)
    resultados, _ = goles_entrenado
    from football_project.ml_goals.trainers.goals_trainer import GoalsTrainer

    GoalsTrainer("goles", "1").save_bundle(resultados, abrir("goals"))
    predictor = cargar_predictor(lambda modelo: abrir(modelo))
    fila = partidos_goles.iloc[0]
    esperado = cargar_predictor(lambda modelo: goles_entrenado[1] if modelo == "goals" else abrir(modelo)).predict(fila)
    assert predictor.predict(fila) == esperado


def test_las_quince_clases_implementan_todos_los_metodos_de_su_interfaz(tmp_path):
    from football_project.repositories.implementations import csv, memory, r2
    from football_project.repositories.interfaces.match_repository import MatchRepository
    from football_project.repositories.interfaces.model_repository import ModelRepository
    from football_project.repositories.interfaces.next_matches_repository import NextMatchesRepository
    from football_project.repositories.interfaces.prediction_history_repository import PredictionHistoryRepository
    from football_project.repositories.interfaces.state_repository import StateRepository

    interfaces = {
        "MatchRepository": MatchRepository, "NextMatchesRepository": NextMatchesRepository,
        "PredictionHistoryRepository": PredictionHistoryRepository,
        "StateRepository": StateRepository, "ModelRepository": ModelRepository,
    }
    clases = 0
    for modulo in (csv, r2, memory):
        for nombre, interfaz in interfaces.items():
            clase = next(c for n, c in vars(modulo).items() if n.endswith(nombre) and isinstance(c, type) and c.__module__.startswith(modulo.__name__))
            assert interfaz in clase.__bases__, nombre
            metodos = [m for m, v in vars(interfaz).items() if callable(v) and not m.startswith("_")]
            assert metodos
            for metodo in metodos:  # un Protocol no obliga: ninguna clase puede quedarse con el método vacío de la interfaz
                assert getattr(clase, metodo) is not getattr(interfaz, metodo), (clase, metodo)
            clases += 1
    assert clases == 15


def test_el_archivo_de_carpeta_es_legible_y_no_deja_temporales(tmp_path):
    ficheros.escribir(tmp_path / "a" / "x.csv", b"1")
    assert (tmp_path / "a" / "x.csv").read_bytes() == b"1"
    if os.name == "posix":
        assert (tmp_path / "a" / "x.csv").stat().st_mode & 0o777 == 0o644
    assert [p.name for p in (tmp_path / "a").iterdir()] == ["x.csv"]
