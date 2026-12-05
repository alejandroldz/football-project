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


def test_success_publishes_together_and_sets_flag(root, monkeypatch):
    def worker(*a, **kw):
        assert kw['check'] is True
        assert kw['timeout'] == 1800
        stage = kw['cwd']
        (stage / 'data/raw/a.csv').write_text('new')
        (stage / 'models/model.joblib').write_bytes(b'new model')
    monkeypatch.setattr(subprocess, 'run', worker)
    paths = pipeline.run(root)
    assert Path('data/cache-version.json') in paths
    assert (root / 'data/raw/a.csv').read_text() == 'new'
    assert (root / 'models/model.joblib').read_bytes() == b'new model'
    assert json.loads((root / 'data/cache-version.json').read_text())['version']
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
    with pytest.raises(FileNotFoundError, match='descarga completa'):
        pipeline.update()


@pytest.mark.parametrize('changed', [True, False])
def test_worker_uses_services_in_order(tmp_path, monkeypatch, changed):
    from football_project.dataset import descargar_laliga
    from football_project.dataset.config import DatasetConfig
    from football_project.ml_1x2 import trainer, predictor
    from football_project.ml_goals import predictor as goals_predictor, trainer as goals_trainer
    from football_project.repositories.factory import create_model_repository
    from football_project.next_matches import next_matches_generator
    from football_project.repositories.factory import create_repository
    monkeypatch.chdir(tmp_path)
    for path in ('data/raw', 'data/processed', 'data/next', 'models'):
        Path(path).mkdir(parents=True)
    Path('models/manifest.json').write_text('{"name":"existing", "version":"2"}')
    if not changed:
        Path('models/sin_cuotas').mkdir()
        for model_file in ('models/model.joblib', 'models/sin_cuotas/model.joblib'):
            Path(model_file).write_bytes(b'model')
        for carpeta in ('models/goals', 'models/goals/sin_cuotas'):
            create_model_repository(carpeta).save({}, {})
    old = pd.DataFrame({'fecha_partido':['2025-01-01'], 'equipo_local':['Barcelona'],
                        'equipo_visitante':['Real Madrid'], 'resultado_final':['H'],
                        'goles_local':[1], 'goles_visitante':[0], 'temporada':['2024/2025']})
    old.to_csv(DatasetConfig.OUTPUT_RAW, index=False)
    old.to_csv(DatasetConfig.OUTPUT_FEATURES, index=False)
    data = pd.concat([old, old.assign(fecha_partido='2025-01-02')], ignore_index=True) if changed else old
    events = []
    def download(**kw):
        assert kw == {'incremental': True}
        events.append('download')
        return data, changed
    monkeypatch.setattr(descargar_laliga, 'descargar_dataset', download)
    fake_trainer = Mock()
    fake_trainer.train_from_repository.side_effect = lambda repo, **kw: events.append('train') or {}
    fake_trainer.save_bundle.side_effect = lambda result, path: events.append('save')
    factory = Mock(return_value=fake_trainer)
    monkeypatch.setattr(trainer, 'Trainer', factory)
    def fixtures(self, limite=None, despues_de=None, guardar_como_defecto=False):
        assert limite == pipeline.PROXIMOS_PARTIDOS
        assert guardar_como_defecto is True
        assert len(pd.read_csv(self._historico)) == len(data)
        events.append('fixtures')
        path = Path('data/next/next_matches.csv')
        pd.DataFrame({'feature':[1]}).to_csv(path,index=False)
        return path
    monkeypatch.setattr(next_matches_generator.NextMatchesGenerator, 'generar', fixtures)
    model = Mock()
    model.manifest = {'feature_columns':['feature']}
    model.predict.return_value = type('Prediction', (), dict(probabilidad_local=.5, probabilidad_empate=.3, probabilidad_visitante=.2))()
    monkeypatch.setattr(predictor, 'Predictor', lambda *a: model)
    fake_goals_trainer = Mock()
    fake_goals_trainer.train_from_repository.side_effect = lambda repo, **kw: events.append('train_goles') or {}
    fake_goals_trainer.save_bundle.side_effect = lambda result, repository: events.append('save_goles')
    goals_factory = Mock(return_value=fake_goals_trainer)
    monkeypatch.setattr(goals_trainer, 'Trainer', goals_factory)
    goals_model = Mock()
    goals_model.predict.side_effect = lambda row: events.append('predict_goles') or type('G', (), dict(
        local='Barcelona', visitante='Real Madrid', fecha=date(2025, 1, 3),
        marcadores_probables={"1-1": .1}, total_mas={'0.5': .9, '1.5': .7, '2.5': .6, '3.5': .3, '4.5': .1}, local_mas={'1.5': .4}, visitante_mas={'1.5': .3},
        goles_esperados_local=1.5, goles_esperados_visitante=1.1))()
    monkeypatch.setattr(goals_predictor, 'Predictor', lambda *a: goals_model)
    from football_project.repositories.providers.csv_prediction_history_repository import (
        CsvPredictionHistoryRepository,
    )
    historial = CsvPredictionHistoryRepository(tmp_path / 'historial', hoy=lambda: date(2025, 1, 2))
    historial.save([MatchPrediction(local='Barcelona', visitante='Real Madrid', fecha=date(2025, 1, 3),
                                    probabilidad_local=.5, probabilidad_empate=.3,
                                    probabilidad_visitante=.2, prediction='H')])
    monkeypatch.setattr(
        'football_project.repositories.factory.create_prediction_history_repository',
        lambda: historial,
    )
    pipeline.update()
    fila = historial.get().iloc[0]
    assert fila['prediction_goles'] == 'MAS_2_5'
    assert float(fila['probabilidad_mas_2_5']) == .6
    assert events == (['download','train','save','train','save','train_goles','train_goles','save_goles','save_goles','fixtures','predict_goles']
                      if changed else ['download','fixtures','predict_goles'])
    if changed:
        assert [c.kwargs['con_cuotas'] for c in factory.call_args_list] == [True, False]
        assert [c.kwargs['con_cuotas'] for c in goals_factory.call_args_list] == [True, False]
        assert factory.call_args.kwargs['name'] == 'existing'
        assert factory.call_args.kwargs['version'] != '2'
        assert len(create_repository(path=DatasetConfig.OUTPUT_FEATURES).get_all()) == 2
    else:
        factory.assert_not_called()
        goals_factory.assert_not_called()


def test_worker_refuses_shrinking_dataset(tmp_path, monkeypatch):
    from football_project.dataset import descargar_laliga
    from football_project.dataset.config import DatasetConfig
    monkeypatch.chdir(tmp_path)
    for path in ('data/raw', 'data/processed'):
        Path(path).mkdir(parents=True)
    old = pd.DataFrame({'fecha_partido':['2025-01-01'], 'equipo_local':['A'], 'equipo_visitante':['B']})
    old.to_csv(DatasetConfig.OUTPUT_RAW,index=False)
    old.to_csv(DatasetConfig.OUTPUT_FEATURES,index=False)
    monkeypatch.setattr(descargar_laliga, 'descargar_dataset', lambda **k: (old.iloc[:0], True))
    with pytest.raises(ValueError, match='reducido'):
        pipeline.update()


def test_goals_failure_does_not_block_the_1x2(tmp_path, monkeypatch, caplog):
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

    monkeypatch.setattr(goals_trainer, 'Trainer', Roto)
    pipeline._entrenar_goles(Mock(), True, 10, tmp_path)
    assert guardados == []
    assert 'el entrenamiento falló' in caplog.text

    def predictor_roto(*a):
        raise FileNotFoundError('sin modelo')

    monkeypatch.setattr(goals_predictor, 'Predictor', predictor_roto)
    pipeline._guardar_goles(pd.DataFrame({'x': [1]}), tmp_path)
    assert 'la validación o el guardado falló' in caplog.text


def test_update_ligero_sin_descarga_ni_reentreno_ni_cuotas_nuevas(tmp_path, monkeypatch):
    """El modo ligero: resultados del proveedor ligero, nunca football-data,
    no reentrena con modelos existentes y reutiliza las cuotas guardadas."""
    from unittest.mock import Mock

    from football_project.dataset import descargar_laliga
    from football_project.dataset.config import DatasetConfig
    from football_project.ml_1x2 import predictor, trainer
    from football_project.ml_goals import predictor as goals_predictor, trainer as goals_trainer
    from football_project.next_matches import next_matches_generator
    from football_project.next_matches import factory as next_factory
    from football_project.repositories.factory import create_model_repository

    monkeypatch.chdir(tmp_path)
    for path in ('data/raw', 'data/processed', 'data/next', 'models/sin_cuotas'):
        Path(path).mkdir(parents=True)
    Path('models/manifest.json').write_text('{"name":"existing", "version":"2"}')
    for model_file in ('models/model.joblib', 'models/sin_cuotas/model.joblib'):
        Path(model_file).write_bytes(b'model')
    for carpeta in ('models/goals', 'models/goals/sin_cuotas'):
        create_model_repository(carpeta).save({}, {})

    old = pd.DataFrame({'fecha_partido': ['2025-01-01'], 'equipo_local': ['barcelona'],
                        'equipo_visitante': ['real madrid'], 'resultado_final': ['H'],
                        'goles_local': [1], 'goles_visitante': [0], 'temporada': ['2024/2025']})
    old.to_csv(DatasetConfig.OUTPUT_RAW, index=False)
    old.to_csv(DatasetConfig.OUTPUT_FEATURES, index=False)

    llamadas = []
    monkeypatch.setattr(descargar_laliga, 'descargar_dataset',
                        Mock(side_effect=AssertionError('football-data no debe llamarse en ligero')))
    monkeypatch.setattr(descargar_laliga, 'actualizar_resultados',
                        lambda: (llamadas.append('resultados') or (old, False)))
    monkeypatch.setattr(next_factory, 'create_odds_provider',
                        Mock(side_effect=AssertionError('no se piden cuotas nuevas en ligero')))
    entrenador_1x2 = Mock()
    monkeypatch.setattr(trainer, 'Trainer', entrenador_1x2)
    entrenador_goles = Mock()
    monkeypatch.setattr(goals_trainer, 'Trainer', entrenador_goles)

    def fixtures(self, limite=None, despues_de=None, guardar_como_defecto=False):
        path = Path('data/next/next_matches.csv')
        pd.DataFrame({'feature': [1]}).to_csv(path, index=False)
        return path
    monkeypatch.setattr(next_matches_generator.NextMatchesGenerator, 'generar', fixtures)
    model = Mock()
    model.manifest = {'feature_columns': ['feature']}
    model.predict.return_value = type('Prediction', (), dict(
        probabilidad_local=.5, probabilidad_empate=.3, probabilidad_visitante=.2))()
    monkeypatch.setattr(predictor, 'Predictor', lambda *a: model)
    goals_model = Mock()
    goals_model.predict.side_effect = lambda row: type('G', (), dict(
        local='barcelona', visitante='real madrid', fecha=date(2025, 1, 3),
        marcadores_probables={'1-1': .1},
        total_mas={'0.5': .9, '1.5': .7, '2.5': .6, '3.5': .3, '4.5': .1},
        local_mas={'1.5': .4}, visitante_mas={'1.5': .3},
        goles_esperados_local=1.5, goles_esperados_visitante=1.1))()
    monkeypatch.setattr(goals_predictor, 'Predictor', lambda *a: goals_model)

    pipeline.update(completo=False)

    assert llamadas == ['resultados']
    entrenador_1x2.assert_not_called()
    entrenador_goles.assert_not_called()


def test_worker_registra_la_clave_del_partido_duplicado(tmp_path, monkeypatch, caplog):
    """Si el histórico queda con duplicados, el log dice qué partido es."""
    import logging

    from football_project.dataset import descargar_laliga
    from football_project.dataset.config import DatasetConfig

    monkeypatch.chdir(tmp_path)
    for path in ('data/raw', 'data/processed'):
        Path(path).mkdir(parents=True)
    old = pd.DataFrame({'fecha_partido': ['2025-01-01'], 'equipo_local': ['A'], 'equipo_visitante': ['B']})
    old.to_csv(DatasetConfig.OUTPUT_RAW, index=False)
    old.to_csv(DatasetConfig.OUTPUT_FEATURES, index=False)
    duplicado = pd.concat([old, old], ignore_index=True)
    monkeypatch.setattr(descargar_laliga, 'descargar_dataset', lambda **k: (duplicado, True))
    with caplog.at_level(logging.ERROR, logger='football_project.pipeline'):
        with pytest.raises(ValueError, match='duplicados'):
            pipeline.update()
    assert 'A-B' in caplog.text
