from datetime import date

from tests.fakes import reloj
import pytest

from football_project.dataset.factory import create_match_dataset_provider
from football_project.dataset.providers.football_data import FootballDataMatchProvider
from football_project.dataset.providers.mock import MockMatchDataProvider
from football_project.dataset.providers.understat import UnderstatMatchProvider


def _crear(nombre):
    return create_match_dataset_provider(nombre, object(), 2014, reloj(date(2026, 12, 5)))


def test_create_mock_provider():
    assert isinstance(_crear("mock"), MockMatchDataProvider)


def test_create_football_data_y_understat():
    assert isinstance(_crear("football_data"), FootballDataMatchProvider)
    assert isinstance(_crear("understat"), UnderstatMatchProvider)


def test_create_unsupported_provider():
    with pytest.raises(ValueError, match="Unsupported provider"):
        _crear("inexistente")
