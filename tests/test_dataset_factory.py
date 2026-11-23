import pytest

from football_project.dataset.factory import create_match_dataset_provider
from football_project.dataset.providers.mock import MockMatchDataProvider


def test_create_mock_provider():
    provider = create_match_dataset_provider(proveedor="mock")
    assert isinstance(provider, MockMatchDataProvider)


def test_create_unsupported_provider():
    with pytest.raises(ValueError, match="Unsupported provider"):
        create_match_dataset_provider(proveedor="inexistente")


def test_create_with_session():
    import requests

    sesion = requests.Session()
    provider = create_match_dataset_provider(proveedor="mock", sesion=sesion)
    assert isinstance(provider, MockMatchDataProvider)

