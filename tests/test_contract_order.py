import json
from pathlib import Path

from football_project.ml_1x2.contracts.contracts import MatchRequest


def test_contrato_en_orden_de_entrenamiento():
    manifest = json.loads(
        Path("models/manifest.json").read_text(encoding="utf-8")
    )
    assert list(MatchRequest.model_fields) == manifest["feature_columns"]
