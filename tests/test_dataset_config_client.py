import os
from unittest.mock import patch

from football_project.dataset.config import DatasetConfig
from football_project.dataset.client import DatasetClient
from football_project.dataset.providers.mock import MockMatchDataProvider
import pandas as pd


def test_dataset_config_defaults():
    with patch.dict(os.environ, {}, clear=True):
        # Force re-read of env
        import importlib

        import football_project.dataset.config as cfg

        importlib.reload(cfg)
        assert cfg.DatasetConfig.ANIO_INICIO == 2014
        assert cfg.DatasetConfig.PROVEEDOR == "football_data"
        assert cfg.DatasetConfig.INCREMENTAL is True


def test_dataset_client_descargar_dataset():
    df = pd.DataFrame({"a": [1, 2]})
    provider = MockMatchDataProvider(df=df)
    client = DatasetClient(proveedor=provider)
    out = client.descargar_dataset(2020, 2021)
    assert out.equals(df)


def test_dataset_client_descargar_dataset_empty():
    provider = MockMatchDataProvider()
    client = DatasetClient(proveedor=provider)
    out = client.descargar_dataset(2020, 2021)
    assert out.empty

