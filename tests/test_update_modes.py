import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pandas as pd
import pytest

from football_project.deployment import update as update_mod
from football_project.deployment.update import toca_completo
from tests.fakes import model_repo, state_repo


@pytest.mark.parametrize("completa", [False, True])
@pytest.mark.parametrize("publicacion_fallida", [False, True])
def test_api_activa_mientras_se_publica(monkeypatch, completa, publicacion_fallida):
    from football_project.deployment import service
    from football_project.repositories.snapshot import ACTIVE_PREFIX_FILE

    eventos = []
    directorio = None
    store = Mock()
    store.head.return_value = {"ETag": "anterior"}
    store.prefix.return_value = "anterior/"
    datos = SimpleNamespace(estado=None, modelo=lambda _: None)

    def start(programa, *args, **kwargs):
        nonlocal directorio
        prefix = None
        if programa == "uvicorn":
            directorio = Path(kwargs["env"]["SNAPSHOT_STATE_DIR"])
            prefix = (directorio / ACTIVE_PREFIX_FILE).read_text(encoding="utf-8")
            eventos.append(("arranque", prefix))
        return SimpleNamespace(prefix=prefix, poll=lambda: 0 if programa.endswith(".update") else None)

    def publish(*args):
        eventos.append(("publicación", None))
        if publicacion_fallida:
            raise OSError("R2 no disponible")
        return "nueva", "nueva/"

    def siguiente_vuelta(segundos):
        if ("publicación", None) in eventos:
            esperado = "anterior/" if publicacion_fallida else "nueva/"
            assert (directorio / ACTIVE_PREFIX_FILE).read_text(encoding="utf-8") == esperado
            raise KeyboardInterrupt

    store.publish.side_effect = publish
    monkeypatch.setenv("FORCE_FULL", "false")
    monkeypatch.setattr(service, "create_snapshot_store", lambda: store)
    monkeypatch.setattr(service, "_datos", lambda _: datos)
    monkeypatch.setattr(service, "toca_completo", lambda *_: completa)
    monkeypatch.setattr(service, "_hay_que_actualizar", lambda *_: True)
    monkeypatch.setattr(service, "_cambios", lambda *_: [Path("data/partidos.csv")])
    monkeypatch.setattr(service, "read_duration", lambda _: None)
    monkeypatch.setattr(service, "write_duration", Mock())
    monkeypatch.setattr(service, "Maintenance", Mock())
    monkeypatch.setattr(service, "start", start)
    monkeypatch.setattr(service, "stop", lambda p: eventos.append(("parada", p.prefix)) if p and p.prefix else None)
    monkeypatch.setattr(service, "wait_for_api", lambda p: eventos.append(("lista", p.prefix)))
    monkeypatch.setattr(service.time, "sleep", siguiente_vuelta)

    with pytest.raises(KeyboardInterrupt):
        service.main()

    esperados = [("arranque", "anterior/"), ("parada", "anterior/"),
                 ("arranque", "anterior/"), ("lista", "anterior/"), ("publicación", None)]
    assert eventos[:-1] == esperados


def _toca(root):
    return toca_completo(
        state_repo(Path(root) / "data"),
        model_repo(root, "models"),
    )


def _manifest(root, fecha):
    model_dir = Path(root) / "models"
    model_dir.mkdir(parents=True, exist_ok=True)
    (model_dir / "manifest.json").write_text(
        json.dumps({"name": "laliga-1x2", "version": fecha.strftime("%Y.%m.%d.%H%M%S%f")})
    )


def test_toca_completo_modelo_reciente(tmp_path):
    ayer = datetime.now(timezone.utc) - timedelta(days=1)
    _manifest(tmp_path, ayer)
    assert _toca(tmp_path) is False


def test_toca_completo_modelo_de_siete_dias(tmp_path):
    hace_ocho = datetime.now(timezone.utc) - timedelta(days=8)
    _manifest(tmp_path, hace_ocho)
    assert _toca(tmp_path) is True


def test_toca_completo_sin_manifest(tmp_path):
    assert _toca(tmp_path) is True


def test_toca_completo_manifest_roto(tmp_path):
    (tmp_path / "models").mkdir()
    (tmp_path / "models" / "manifest.json").write_text("no es json")
    assert _toca(tmp_path) is True


def test_toca_completo_justo_siete_dias(tmp_path):
    hace_siete = datetime.now(timezone.utc) - timedelta(days=7)
    _manifest(tmp_path, hace_siete)
    assert _toca(tmp_path) is True


def test_toca_completo_usa_fecha_de_ultima_completa(tmp_path):
    """Con una completa reciente registrada no toca aunque el modelo sea viejo."""
    (tmp_path / 'data').mkdir()
    (tmp_path / 'data' / 'ultima_completa.txt').write_text(datetime.now(timezone.utc).isoformat())
    _manifest(tmp_path, datetime.now(timezone.utc) - timedelta(days=30))
    assert _toca(tmp_path) is False


def test_main_force_full_y_registra_fecha(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path('data').mkdir()
    llamadas = []
    monkeypatch.setattr(update_mod, 'update', lambda completo, datos, proveedores: llamadas.append(completo))
    monkeypatch.setenv('FORCE_FULL', 'true')
    update_mod.main()
    assert llamadas == [True]
    assert Path('data/ultima_completa.txt').exists()
    assert _toca(tmp_path) is False


def test_main_ligero_no_registra_fecha(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path('data').mkdir()
    _manifest(Path('.'), datetime.now(timezone.utc) - timedelta(days=1))
    llamadas = []
    monkeypatch.setattr(update_mod, 'update', lambda completo, datos, proveedores: llamadas.append(completo))
    monkeypatch.delenv('FORCE_FULL', raising=False)
    update_mod.main()
    assert llamadas == [False]
    assert not Path('data/ultima_completa.txt').exists()


def test_cuotas_guardadas():
    from football_project.composicion import CuotasGuardadas

    class Repo:
        def __init__(self, df):
            self._df = df

        def get(self):
            if self._df is None:
                raise FileNotFoundError
            return self._df

    # Sin archivo: proveedor vacío, sin cuotas.
    vacio = CuotasGuardadas(Repo(None)).obtener_cuotas()
    assert len(vacio) == 0

    # Filas sin cuota completa se descartan.
    df = pd.DataFrame({
        'cuota_local': [2.0, None], 'cuota_empate': [3.0, 3.5], 'cuota_visitante': [4.0, 4.5],
    })
    cuotas = CuotasGuardadas(Repo(df)).obtener_cuotas()
    assert len(cuotas) == 1


def test_ligero_reentrena_si_falta_el_modelo(monkeypatch):
    """El modo ligero no reentrena por cambios, pero sí si falta un modelo."""
    from unittest.mock import Mock

    from football_project import pipeline
    from football_project.dataset import descargar_laliga
    from football_project.ml_1x2 import predictor, trainer
    from football_project.ml_goals import predictor as goals_predictor, trainer as goals_trainer
    from football_project.next_matches import next_matches_generator
    from tests.memoria import PARTIDO, datos_en_memoria

    # Falta el modelo 1X2 (solo hay manifiesto): debe entrenarse aunque sea ligero.
    datos = datos_en_memoria(modelos=('goals', 'goals/sin_cuotas'))
    old = pd.DataFrame(PARTIDO)
    monkeypatch.setattr(descargar_laliga, 'actualizar_resultados', lambda raw, proveedor: (old, False))
    fake_trainer = Mock()
    fake_trainer.train_from_repository.return_value = {}
    entrenados = []
    fake_trainer.save_bundle.side_effect = lambda result, repo: entrenados.append(repo)
    monkeypatch.setattr(trainer, 'Trainer', Mock(return_value=fake_trainer))
    monkeypatch.setattr(goals_trainer, 'Trainer', Mock())
    model = Mock()
    model.manifest = {'feature_columns': ['x']}
    model.predict.return_value = type('P', (), dict(
        probabilidad_local=.5, probabilidad_empate=.3, probabilidad_visitante=.2))()
    monkeypatch.setattr(predictor, 'cargar_predictor', lambda d: predictor.Predictor(model, Mock()))
    monkeypatch.setattr(goals_predictor, 'cargar_predictor', Mock(side_effect=FileNotFoundError))
    monkeypatch.setattr(next_matches_generator.NextMatchesGenerator, 'generar',
                        lambda self, **kw: datos.proximos.save(pd.DataFrame({'x': [1]})))
    # El nombre del modelo viene del manifiesto del 1X2 existente.
    datos.modelo('1x2').save({}, {'name': 'existing', 'version': '2'})
    repo = datos.modelo('1x2')
    repo.objetos.pop(repo.artifact)  # falta el modelo, queda el manifiesto

    from tests.fakes import proveedores
    pipeline.update(False, datos, proveedores())

    assert len(entrenados) == 2


def test_toca_completo_fichero_corrupto_usa_manifest(tmp_path):
    (tmp_path / 'data').mkdir()
    (tmp_path / 'data' / 'ultima_completa.txt').write_text('no es una fecha')
    _manifest(tmp_path, datetime.now(timezone.utc) - timedelta(days=30))
    assert _toca(tmp_path) is True
    _manifest(tmp_path, datetime.now(timezone.utc) - timedelta(days=1))
    assert _toca(tmp_path) is False


def test_cambios_detecta_diferencias(tmp_path):
    from football_project.deployment.service import _cambios

    nuevo, viejo = tmp_path / 'nuevo', tmp_path / 'viejo'
    for root in (nuevo, viejo):
        (root / 'data').mkdir(parents=True)
        (root / 'models').mkdir()
        (root / 'data' / 'a.csv').write_text('igual')
    assert _cambios(nuevo, viejo) == []
    (nuevo / 'data' / 'a.csv').write_text('distinto')
    (nuevo / 'data' / 'nuevo.csv').write_text('nuevo')
    cambios = _cambios(nuevo, viejo)
    assert len(cambios) == 2


def test_cambios_detecta_borrados(tmp_path):
    from football_project.deployment.service import _cambios

    nuevo, viejo = tmp_path / 'nuevo', tmp_path / 'viejo'
    for root in (nuevo, viejo):
        (root / 'data').mkdir(parents=True)
        (root / 'models').mkdir()
    (viejo / 'data' / 'viejo.csv').write_text('x')
    assert _cambios(nuevo, viejo) == [Path('data/viejo.csv')]


def test_update_obedece_update_completo(tmp_path, monkeypatch):
    """UPDATE_COMPLETO del servicio manda sobre el estado local."""
    import football_project.deployment.update as update_mod

    monkeypatch.chdir(tmp_path)
    Path('data').mkdir()
    llamadas = []
    monkeypatch.setattr(update_mod, 'update', lambda completo, datos, proveedores: llamadas.append(completo))
    monkeypatch.setattr(update_mod, 'toca_completo', lambda *a, **k: True)  # diría completo
    monkeypatch.setenv('UPDATE_COMPLETO', 'false')
    update_mod.main()
    assert llamadas == [False]  # y sin embargo corre ligero


def test_hay_que_actualizar_completa_siempre(tmp_path):
    from football_project.deployment import service

    assert service._hay_que_actualizar(tmp_path, completa=True) is True


def test_hay_que_actualizar_ligera_segun_novedades(tmp_path, monkeypatch):
    from football_project.deployment import service

    monkeypatch.setattr(service, "hay_resultados_nuevos", lambda raw, proveedor: True)
    assert service._hay_que_actualizar(tmp_path, completa=False) is True
    monkeypatch.setattr(service, "hay_resultados_nuevos", lambda raw, proveedor: False)
    assert service._hay_que_actualizar(tmp_path, completa=False) is False


def test_hay_que_actualizar_error_no_para_la_api(tmp_path, monkeypatch):
    """Si el pre-chequeo falla la ligera se salta el ciclo sin parar la API."""
    from football_project.deployment import service

    def roto(raw, proveedor):
        raise RuntimeError("red caida")

    monkeypatch.setattr(service, "hay_resultados_nuevos", roto)
    assert service._hay_que_actualizar(tmp_path, completa=False) is False
