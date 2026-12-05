import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import pytest

from football_project.deployment import update as update_mod
from football_project.deployment.update import toca_completo


def _manifest(root, fecha):
    model_dir = Path(root) / "models"
    model_dir.mkdir(parents=True, exist_ok=True)
    (model_dir / "manifest.json").write_text(
        json.dumps({"name": "laliga-1x2", "version": fecha.strftime("%Y.%m.%d.%H%M%S%f")})
    )


def test_toca_completo_modelo_reciente(tmp_path):
    ayer = datetime.now(timezone.utc) - timedelta(days=1)
    _manifest(tmp_path, ayer)
    assert toca_completo(tmp_path) is False


def test_toca_completo_modelo_de_siete_dias(tmp_path):
    hace_ocho = datetime.now(timezone.utc) - timedelta(days=8)
    _manifest(tmp_path, hace_ocho)
    assert toca_completo(tmp_path) is True


def test_toca_completo_sin_manifest(tmp_path):
    assert toca_completo(tmp_path) is True


def test_toca_completo_manifest_roto(tmp_path):
    (tmp_path / "models").mkdir()
    (tmp_path / "models" / "manifest.json").write_text("no es json")
    assert toca_completo(tmp_path) is True


def test_toca_completo_justo_siete_dias(tmp_path):
    hace_siete = datetime.now(timezone.utc) - timedelta(days=7)
    _manifest(tmp_path, hace_siete)
    assert toca_completo(tmp_path) is True


def test_toca_completo_usa_fecha_de_ultima_completa(tmp_path):
    """Con una completa reciente registrada no toca aunque el modelo sea viejo."""
    (tmp_path / 'data').mkdir()
    (tmp_path / 'data' / 'ultima_completa.txt').write_text(datetime.now(timezone.utc).isoformat())
    _manifest(tmp_path, datetime.now(timezone.utc) - timedelta(days=30))
    assert toca_completo(tmp_path) is False


def test_main_force_full_y_registra_fecha(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path('data').mkdir()
    llamadas = []
    monkeypatch.setattr(update_mod, 'update', lambda completo: llamadas.append(completo))
    monkeypatch.setenv('FORCE_FULL', 'true')
    update_mod.main()
    assert llamadas == [True]
    assert Path('data/ultima_completa.txt').exists()
    assert toca_completo(tmp_path) is False


def test_main_ligero_no_registra_fecha(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path('data').mkdir()
    _manifest(Path('.'), datetime.now(timezone.utc) - timedelta(days=1))
    llamadas = []
    monkeypatch.setattr(update_mod, 'update', lambda completo: llamadas.append(completo))
    monkeypatch.delenv('FORCE_FULL', raising=False)
    update_mod.main()
    assert llamadas == [False]
    assert not Path('data/ultima_completa.txt').exists()


def test_toca_completo_fichero_corrupto_usa_manifest(tmp_path):
    (tmp_path / 'data').mkdir()
    (tmp_path / 'data' / 'ultima_completa.txt').write_text('no es una fecha')
    _manifest(tmp_path, datetime.now(timezone.utc) - timedelta(days=30))
    assert toca_completo(tmp_path) is True
    _manifest(tmp_path, datetime.now(timezone.utc) - timedelta(days=1))
    assert toca_completo(tmp_path) is False


def test_cambios_detecta_diferencias(tmp_path):
    from football_project.deployment.service import _cambios

    nuevo, viejo = tmp_path / 'nuevo', tmp_path / 'viejo'
    for root in (nuevo, viejo):
        (root / 'data').mkdir(parents=True)
        (root / 'models').mkdir()
        (root / 'data' / 'a.csv').write_text('igual')
    assert _cambios(nuevo, viejo) == []
    (nuevo / 'data' / 'a.csv').write_text('distinto')
    (nuevo / 'data' / 'nuevo.csv').write_text('nuevo')
    cambios = _cambios(nuevo, viejo)
    assert len(cambios) == 2


def test_cambios_ignora_cache_version(tmp_path):
    from football_project.deployment.service import _cambios

    nuevo, viejo = tmp_path / 'nuevo', tmp_path / 'viejo'
    for root in (nuevo, viejo):
        (root / 'data').mkdir(parents=True)
        (root / 'models').mkdir()
    (nuevo / 'data' / 'cache-version.json').write_text('{"version": "a"}')
    (viejo / 'data' / 'cache-version.json').write_text('{"version": "b"}')
    assert _cambios(nuevo, viejo) == []


def test_cambios_detecta_borrados(tmp_path):
    from football_project.deployment.service import _cambios

    nuevo, viejo = tmp_path / 'nuevo', tmp_path / 'viejo'
    for root in (nuevo, viejo):
        (root / 'data').mkdir(parents=True)
        (root / 'models').mkdir()
    (viejo / 'data' / 'viejo.csv').write_text('x')
    assert _cambios(nuevo, viejo) == [Path('data/viejo.csv')]


def test_update_obedece_update_completo(tmp_path, monkeypatch):
    """UPDATE_COMPLETO del servicio manda sobre el estado local."""
    import football_project.deployment.update as update_mod

    monkeypatch.chdir(tmp_path)
    Path('data').mkdir()
    llamadas = []
    monkeypatch.setattr(update_mod, 'update', lambda completo: llamadas.append(completo))
    monkeypatch.setattr(update_mod, 'toca_completo', lambda *a, **k: True)  # diría completo
    monkeypatch.setenv('UPDATE_COMPLETO', 'false')
    update_mod.main()
    assert llamadas == [False]  # y sin embargo corre ligero
