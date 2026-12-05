import importlib
import os
from unittest.mock import patch

import football_project.dataset.config as cfg


def _config(entorno):
    with patch.dict(os.environ, entorno, clear=True), patch("dotenv.load_dotenv"):
        importlib.reload(cfg)
        return cfg.DatasetConfig


def test_dataset_config_defaults():
    config = _config({})
    assert config.ANIO_INICIO == 2014
    assert config.PROVEEDOR == "football_data"
    assert config.INCREMENTAL is True


def test_proveedor_acepta_la_errata_como_alias():
    assert _config({"DATASET_PROVIVER": "understat"}).PROVEEDOR == "understat"
    assert _config({"DATASET_PROVIDER": "mock", "DATASET_PROVIVER": "understat"}).PROVEEDOR == "mock"
