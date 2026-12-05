from tests.fakes import match_repo
from unittest.mock import Mock

import pandas as pd
import pytest

from football_project.api import cache
from football_project.next_matches import next_matches_generator as next_matches
from football_project.repositories import factory


def frame():
    return pd.DataFrame({
        'fecha_partido': ['2025-01-01'], 'temporada': ['2024/2025'],
        'equipo_local': ['A'], 'equipo_visitante': ['B'],
        'goles_local': [1], 'goles_visitante': [0], 'resultado_final': ['H'],
    })


@pytest.mark.parametrize('kind', ['metrics', 'seasons', 'overview'])
def test_summary_with_and_without_file_is_equal(tmp_path, kind):
    df = frame()
    path = tmp_path / 'matches.csv'
    df.to_csv(path, index=False)
    file_repo = match_repo(path)
    memory_repo = Mock(spec=['get_all', 'stamp'])
    memory_repo.stamp.return_value = None
    memory_repo.get_all.side_effect = lambda: df.copy()
    assert cache.summary(file_repo, kind) == cache.summary(memory_repo, kind)
    assert cache.summary(file_repo, kind) == cache.summary(memory_repo, kind)
    assert memory_repo.get_all.call_count == 2


def test_cached_metrics_read_once_and_preserve_original_columns(tmp_path, monkeypatch):
    path = tmp_path / 'matches.csv'
    # prepare() can add columns; metrics must continue to report raw columns.
    df = frame().drop(columns='temporada')
    df.to_csv(path, index=False)
    repository = match_repo(path)
    read = Mock(wraps=repository.get_all)
    monkeypatch.setattr(repository, 'get_all', read)
    expected = {'filas': 1, 'columnas': list(df.columns)}
    assert cache.summary(repository, 'metrics') == expected
    assert cache.summary(repository, 'metrics') == expected
    assert read.call_count == 1


def test_convenience_generator_forwards_custom_history(tmp_path, monkeypatch):
    provider, repository = object(), object()
    history = object()
    generator = Mock()
    constructor = Mock(return_value=generator)
    monkeypatch.setattr(next_matches, 'NextMatchesGenerator', constructor)
    result = next_matches.generar_next_matches(provider, 3, repository, history)
    constructor.assert_called_once_with(
        provider, repository, historico=history, proveedor_cuotas=None
    )
    generator.generar.assert_called_once_with(limite=3, despues_de=None)
    assert result is None

