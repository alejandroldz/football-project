from unittest.mock import MagicMock, patch

import pandas as pd

from types import SimpleNamespace

from football_project.dataset.main import main


def test_main_monkeypatched(monkeypatch, tmp_path):
    fake_df = pd.DataFrame({"a": [1, 2]})
    called = {}

    def fake_descargar_dataset(raw, proveedor, anio_inicio, anio_actual, incremental):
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
    from tests.fakes import proveedores
    monkeypatch.setattr(
        "football_project.dataset.main.crear_proveedores", lambda *a, **k: proveedores()
    )
    monkeypatch.setattr(
        "football_project.dataset.main.calcular_elo", fake_calcular_elo
    )
    monkeypatch.setattr(
        "football_project.dataset.main.calcular_metricas", fake_calcular_metricas
    )
    monkeypatch.setattr(
        "football_project.dataset.main.create_datos", lambda: SimpleNamespace(raw=None, features=fake_repo)
    )

    monkeypatch.setattr("sys.argv", ["dataset-main"])
    try:
        main()
    except SystemExit:
        pass

    assert called.get("descargar") is True
    assert called.get("elo") is True
    assert called.get("metricas") is True

