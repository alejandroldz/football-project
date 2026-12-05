"""Loader del Elo histórico en el front: vía API, degrada sin cachear fallos."""

from pathlib import Path


def _common(monkeypatch):
    root = Path(__file__).resolve().parents[1] / "frontend"
    monkeypatch.syspath_prepend(str(root))
    import common

    return common


def test_load_elo_history_devuelve_dataframe(monkeypatch):
    common = _common(monkeypatch)
    monkeypatch.setattr(
        common,
        "_call",
        lambda *a, **k: (
            {"equipo": "A", "historial": [{"fecha": "2024-08-01", "elo": 1500.0}]},
            None,
        ),
    )
    common._elo_history.clear()
    df = common.load_elo_history("A")
    assert list(df.columns) == ["fecha", "elo"]
    assert df.to_dict("records") == [{"fecha": "2024-08-01", "elo": 1500.0}]
    common._elo_history.clear()


def test_load_elo_history_degrada_sin_cachear_el_fallo(monkeypatch):
    common = _common(monkeypatch)
    monkeypatch.setattr(common, "_call", lambda *a, **k: (None, "API caída"))
    common._elo_history.clear()
    df = common.load_elo_history("A")
    assert df.empty
    assert list(df.columns) == ["fecha", "elo"]

    # La API se recupera: sin limpiar la caché a mano, el loader recupera datos
    # (el fallo anterior no quedó cacheado).
    monkeypatch.setattr(
        common,
        "_call",
        lambda *a, **k: (
            {"equipo": "A", "historial": [{"fecha": "2024-08-01", "elo": 1500.0}]},
            None,
        ),
    )
    df = common.load_elo_history("A")
    assert not df.empty
    common._elo_history.clear()
