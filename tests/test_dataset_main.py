from unittest.mock import MagicMock, patch

import pandas as pd

from football_project.dataset.main import argumentos, main


def test_argumentos_defaults(monkeypatch):
    import sys

    monkeypatch.setattr(sys, "argv", ["dataset-main"])
    ns = argumentos()
    from football_project.dataset.config import DatasetConfig

    assert str(ns.output).replace("\\", "/") == DatasetConfig.OUTPUT_FEATURES


def test_main_monkeypatched(monkeypatch, tmp_path):
    fake_df = pd.DataFrame({"a": [1, 2]})
    called = {}

    def fake_descargar_dataset(raw, client=None, incremental=None):
        called["descargar"] = True
        return fake_df, True

    def fake_calcular_elo(df):
        called["elo"] = True
        return df

    def fake_calcular_metricas(df):
        called["metricas"] = True
        return df

    fake_repo = MagicMock()
    fake_repo.save.return_value = tmp_path / "out.csv"

    monkeypatch.setattr(
        "football_project.dataset.main.descargar_dataset", fake_descargar_dataset
    )
    monkeypatch.setattr(
        "football_project.dataset.main.calcular_elo", fake_calcular_elo
    )
    monkeypatch.setattr(
        "football_project.dataset.main.calcular_metricas", fake_calcular_metricas
    )
    monkeypatch.setattr(
        "football_project.dataset.main.create_repository", lambda: fake_repo
    )

    monkeypatch.setattr("sys.argv", ["dataset-main", "--output", str(tmp_path / "out.csv")])
    try:
        main()
    except SystemExit:
        pass

    assert called.get("descargar") is True
    assert called.get("elo") is True
    assert called.get("metricas") is True

