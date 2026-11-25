import os
from pathlib import Path
from unittest.mock import Mock

import pandas as pd
from fastapi.testclient import TestClient

from football_project.api import cache, deps
from football_project.api.app import create_app
from football_project.repositories.providers.csv_repository import CsvMatchRepository


def repo(tmp_path):
    path = tmp_path / 'matches.csv'
    frame = pd.DataFrame({'fecha_partido':['2025-01-01'], 'temporada':['2024/2025'],
                          'equipo_local':['A'], 'equipo_visitante':['B'],
                          'goles_local':[1], 'goles_visitante':[0], 'resultado_final':['H']})
    frame.to_csv(path, index=False)
    return CsvMatchRepository(path), frame


def test_cache_hits_and_csv_change(tmp_path, monkeypatch):
    repository, frame = repo(tmp_path)
    original = repository.get_all
    counter = Mock(wraps=original)
    monkeypatch.setattr(repository, 'get_all', counter)
    first = cache.summary(repository, 'seasons')
    assert cache.summary(repository, 'seasons') == first
    assert counter.call_count == 1
    frame = pd.concat([frame, frame.assign(fecha_partido='2025-01-02')])
    frame.to_csv(repository.path, index=False)
    assert cache.summary(repository, 'seasons') != first
    assert counter.call_count == 2


def test_flag_invalidates_history_and_summary(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'data').mkdir()
    repository, _ = repo(tmp_path)
    counter = Mock(wraps=repository.get_all)
    monkeypatch.setattr(repository, 'get_all', counter)
    cache.summary(repository, 'overview')
    cache.summary(repository, 'overview')
    assert counter.call_count == 1
    Path('data/cache-version.json').write_text('{"version":"new"}')
    cache.summary(repository, 'overview')
    assert counter.call_count == 2


def test_returned_summary_is_not_mutable_cache(tmp_path):
    repository, _ = repo(tmp_path)
    cache.summary(repository, 'seasons')['temporadas'].clear()
    assert cache.summary(repository, 'seasons')['temporadas']


def test_predictor_reloaded_on_model_or_flag_change(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path('models').mkdir(parents=True); Path('data').mkdir()
    Path('models/model.joblib').write_bytes(b'one')
    Path('models/manifest.json').write_text('{}')
    factory = Mock(side_effect=lambda *a: object())
    monkeypatch.setattr(deps, 'Predictor', factory)
    deps.get_predictor.cache_clear()
    one = deps.get_predictor()
    assert deps.get_predictor() is one
    Path('models/model.joblib').write_bytes(b'two longer')
    two = deps.get_predictor()
    assert two is not one
    Path('data/cache-version.json').write_text('changed')
    assert deps.get_predictor() is not two
    assert factory.call_count == 3


def test_model_is_warmed_at_startup():
    app = create_app()
    loader = Mock(return_value=object())
    app.dependency_overrides[deps.get_predictor] = loader
    with TestClient(app) as client:
        assert loader.call_count == 1
        assert client.get('/health').status_code == 200
