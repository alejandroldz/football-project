from unittest.mock import Mock

import pandas as pd
import pytest

from football_project.api import cache
from football_project.next_matches import next_matches_generator as next_matches
from football_project.repositories import factory
from football_project.repositories.providers.csv_repository import CsvMatchRepository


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
    file_repo = CsvMatchRepository(path)
    memory_repo = Mock(spec=['get_all'])
    memory_repo.get_all.side_effect = lambda: df.copy()
    assert cache.summary(file_repo, kind) == cache.summary(memory_repo, kind)
    assert cache.summary(file_repo, kind) == cache.summary(memory_repo, kind)
    assert memory_repo.get_all.call_count == 2


def test_cached_metrics_read_once_and_preserve_original_columns(tmp_path, monkeypatch):
    path = tmp_path / 'matches.csv'
    # prepare() can add columns; metrics must continue to report raw columns.
    df = frame().drop(columns='temporada')
    df.to_csv(path, index=False)
    repository = CsvMatchRepository(path)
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
    generator.generar.assert_called_once_with(limite=3, despues_de=None, guardar_como_defecto=False)
    assert result is generator.generar.return_value


def test_convenience_generator_keeps_existing_defaults(monkeypatch):
    provider, repository = object(), object()
    from football_project.next_matches import factory as provider_factory
    monkeypatch.setattr(provider_factory, 'create_next_matches_provider', lambda: provider)
    monkeypatch.setattr(factory, 'create_next_matches_repository', lambda: repository)
    datos = Mock()
    monkeypatch.setattr(factory, 'create_datos', lambda: datos)
    constructor = Mock()
    monkeypatch.setattr(next_matches, 'NextMatchesGenerator', constructor)
    next_matches.generar_next_matches()
    constructor.assert_called_once_with(
        provider,
        repository,
        historico=datos.raw,
        proveedor_cuotas=None,
    )
    constructor.return_value.generar.assert_called_once_with(limite=None, despues_de=None, guardar_como_defecto=False)
