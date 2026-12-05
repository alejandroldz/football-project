from datetime import date
import json
from pathlib import Path
import subprocess
from unittest.mock import Mock

import pandas as pd
import pytest

from football_project import pipeline
from football_project.ml_1x2.contracts.contracts import MatchPrediction


@pytest.fixture
def root(tmp_path):
    for name in ('data/raw', 'data/processed', 'data/next', 'models'):
        (tmp_path / name).mkdir(parents=True)
    (tmp_path / 'data/raw/a.csv').write_text('original')
    (tmp_path / 'models/model.joblib').write_bytes(b'old model')
    return tmp_path


def snapshot(root):
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob('*') if p.is_file()}


def test_no_changes_preserves_every_byte(root, monkeypatch):
    monkeypatch.setattr(subprocess, 'run', lambda *a, **k: None)
    before = snapshot(root)
    assert pipeline.run(root) == []
    assert snapshot(root) == before


@pytest.mark.parametrize('error', [RuntimeError('download'), subprocess.TimeoutExpired('worker', 1)])
def test_worker_failure_preserves_originals(root, monkeypatch, error):
    def fail(*a, **kw):
        (kw['cwd'] / 'data/raw/a.csv').write_text('partial')
        raise error
    monkeypatch.setattr(subprocess, 'run', fail)
    before = snapshot(root)
    with pytest.raises(type(error)):
        pipeline.run(root)
    assert snapshot(root) == before


def test_success_publishes_together(root, monkeypatch):
    def worker(*a, **kw):
        assert kw['check'] is True
        assert kw['timeout'] == 1800
        stage = kw['cwd']
        (stage / 'data/raw/a.csv').write_text('new')
        (stage / 'models/model.joblib').write_bytes(b'new model')
    monkeypatch.setattr(subprocess, 'run', worker)
    paths = pipeline.run(root)
    assert (root / 'data/raw/a.csv').read_text() == 'new'
    assert (root / 'models/model.joblib').read_bytes() == b'new model'
    before = snapshot(root)
    assert pipeline.run(root) == []
    assert snapshot(root) == before


def test_copy_failure_rolls_back(root, monkeypatch):
    def worker(*a, **kw):
        (kw['cwd'] / 'data/raw/a.csv').write_text('new')
        (kw['cwd'] / 'models/model.joblib').write_bytes(b'new')
    monkeypatch.setattr(subprocess, 'run', worker)
    original_copy = pipeline.shutil.copyfile
    def copy(src, dst, *args, **kwargs):
        if Path(dst) == root / 'models/model.joblib':
            raise OSError('disk full')
        return original_copy(src, dst, *args, **kwargs)
    monkeypatch.setattr(pipeline.shutil, 'copyfile', copy)
    before = snapshot(root)
    with pytest.raises(OSError):
        pipeline.run(root)
    assert snapshot(root) == before


def test_missing_history_refuses_full_download(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from football_project.repositories.factory import create_datos
    from tests.fakes import proveedores
    with pytest.raises(FileNotFoundError, match='descarga completa'):
        pipeline.update(True, create_datos(), proveedores())


def test_goals_failure_does_not_block_the_1x2(caplog):
    from unittest.mock import Mock

    from football_project.ml_goals import predictor as goals_predictor, trainer as goals_trainer

    guardados = []

    class Roto:
        def __init__(self, **kw):
            pass

        def train_from_repository(self, repository):
            raise RuntimeError('sin datos')

        def save_bundle(self, results, destino):
            guardados.append(destino)

    goals_trainer.Trainer, original = Roto, goals_trainer.Trainer
    try:
        pipeline._entrenar_goles(Mock(), True, 10, lambda d: Mock())
    finally:
        goals_trainer.Trainer = original
    assert guardados == []
    assert 'el entrenamiento falló' in caplog.text

    def predictor_roto(*a, **k):
        raise FileNotFoundError('sin modelo')

    goals_predictor.cargar_predictor, original = predictor_roto, goals_predictor.cargar_predictor
    try:
        pipeline._guardar_goles(pd.DataFrame({'x': [1]}), Mock(), Mock())
    finally:
        goals_predictor.cargar_predictor = original
    assert 'la validación o el guardado falló' in caplog.text


def test_update_ligero_sin_descarga_ni_reentreno_ni_cuotas_nuevas(monkeypatch):
    """El modo ligero: resultados del proveedor ligero, nunca football-data,
    no reentrena con modelos existentes y reutiliza las cuotas guardadas."""
    from football_project.dataset import descargar_laliga
    from football_project.ml_1x2 import predictor, trainer
    from football_project.ml_goals import predictor as goals_predictor, trainer as goals_trainer
    from football_project.next_matches import next_matches_generator
    from football_project.next_matches import factory as next_factory
    from tests.memoria import PARTIDO, datos_en_memoria

    datos = datos_en_memoria(modelos=('1x2', '1x2/sin_cuotas', 'goals', 'goals/sin_cuotas'))
    old = pd.DataFrame(PARTIDO)
    llamadas = []
    monkeypatch.setattr(descargar_laliga, 'descargar_dataset',
                        Mock(side_effect=AssertionError('football-data no debe llamarse en ligero')))
    monkeypatch.setattr(descargar_laliga, 'actualizar_resultados',
                        lambda raw, proveedor: (llamadas.append('resultados') or (old, False)))
    entrenador_1x2 = Mock()
    monkeypatch.setattr(trainer, 'Trainer', entrenador_1x2)
    entrenador_goles = Mock()
    monkeypatch.setattr(goals_trainer, 'Trainer', entrenador_goles)

    def fixtures(self, limite=None, despues_de=None):
        datos.proximos.save(pd.DataFrame({'feature': [1]}))
    monkeypatch.setattr(next_matches_generator.NextMatchesGenerator, 'generar', fixtures)
    model = Mock()
    model.manifest = {'feature_columns': ['feature']}
    model.predict.return_value = type('Prediction', (), dict(
        local='barcelona', visitante='real madrid', fecha=date(2025, 1, 3), prediction='H',
        probabilidad_local=.5, probabilidad_empate=.3, probabilidad_visitante=.2))()
    monkeypatch.setattr(predictor, 'cargar_predictor', lambda d: predictor.Predictor(model, d.historial))
    goals_model = Mock()
    goals_model.predict.side_effect = lambda row: type('G', (), dict(
        local='barcelona', visitante='real madrid', fecha=date(2025, 1, 3),
        marcadores_probables={'1-1': .1},
        total_mas={'0.5': .9, '1.5': .7, '2.5': .6, '3.5': .3, '4.5': .1},
        local_mas={'1.5': .4}, visitante_mas={'1.5': .3},
        goles_esperados_local=1.5, goles_esperados_visitante=1.1))()
    monkeypatch.setattr(goals_predictor, 'cargar_predictor', lambda m: goals_predictor.Predictor(goals_model))

    from tests.fakes import proveedores
    pipeline.update(False, datos, proveedores(cuotas=Mock(obtener_cuotas=Mock(side_effect=AssertionError('no se piden cuotas nuevas en ligero')))))

    assert llamadas == ['resultados']
    entrenador_1x2.assert_not_called()
    entrenador_goles.assert_not_called()


def test_worker_registra_la_clave_del_partido_duplicado(tmp_path, monkeypatch, caplog):
    """Si el histórico queda con duplicados, el log dice qué partido es."""
    import logging

    from football_project.dataset import descargar_laliga
    from football_project.dataset.config import DatasetConfig
    from football_project.repositories.factory import create_datos
    from tests.fakes import proveedores

    monkeypatch.chdir(tmp_path)
    for path in ('data/raw', 'data/processed'):
        Path(path).mkdir(parents=True)
    old = pd.DataFrame({'temporada': ['2024/2025'], 'fecha_partido': ['2025-01-01'], 'equipo_local': ['A'], 'equipo_visitante': ['B']})
    old.to_csv(DatasetConfig.OUTPUT_RAW, index=False)
    old.to_csv(DatasetConfig.OUTPUT_FEATURES, index=False)
    duplicado = pd.concat([old, old], ignore_index=True)
    monkeypatch.setattr(descargar_laliga, 'descargar_dataset', lambda *a, **k: (duplicado, True))
    with caplog.at_level(logging.ERROR, logger='football_project.pipeline'):
        with pytest.raises(ValueError, match='duplicados'):
            pipeline.update(True, create_datos(), proveedores())
    assert 'A-B' in caplog.text
