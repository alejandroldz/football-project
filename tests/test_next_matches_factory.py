import pytest

from football_project.dataset.scripts.equipos import Equipos
from football_project.next_matches.factory import create_odds_provider
from football_project.next_matches.providers.odds_mock import MockOddsProvider


def test_create_mock_odds_provider():
    assert isinstance(create_odds_provider("mock", object(), Equipos(), ""), MockOddsProvider)


def test_create_unsupported_odds_provider():
    with pytest.raises(ValueError, match="no soportado"):
        create_odds_provider("inexistente", object(), Equipos(), "")
