from pathlib import Path

import pytest

from football_project.loader import load
from tests.fakes import match_repo
from football_project.metrics import compute_metrics
from football_project.validate import validate


@pytest.mark.integration
def test_included_laliga_sample_runs_end_to_end() -> None:
    path = Path(__file__).parents[1] / "data" / "raw" / "laliga.csv"

    data = load(match_repo(path))
    validos, errores = validate(data)
    metrics = compute_metrics(validos)

    assert len(data) > 1000
    assert len(validos) > 1000
    assert len(errores) == 0
    assert len(metrics["resultados"]) == 3
