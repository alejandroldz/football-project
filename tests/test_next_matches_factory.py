import pytest

from football_project.next_matches.factory import create_next_matches_provider
from football_project.next_matches.providers.mock import MockNextMatchesProvider


def test_create_mock_provider():
    provider = create_next_matches_provider(proveedor="mock")
    assert isinstance(provider, MockNextMatchesProvider)


def test_create_default_provider():
    provider = create_next_matches_provider()
    from football_project.next_matches.providers.fixture_download import (
        FixtureDownloadNextMatchesProvider,
    )

    assert isinstance(provider, FixtureDownloadNextMatchesProvider)


def test_create_unsupported_provider():
    with pytest.raises(ValueError, match="no soportado"):
        create_next_matches_provider(proveedor="inexistente")


