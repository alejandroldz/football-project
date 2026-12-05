import json
from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest

from football_project.deployment.update import toca_completo


def _manifest(model_dir, fecha):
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
    tmp_path.mkdir(exist_ok=True)
    (tmp_path / "manifest.json").write_text("no es json")
    assert toca_completo(tmp_path) is True
