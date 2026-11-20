import pandas as pd
import pytest

from football_project.validate import ValidationError, validate


@pytest.fixture
def valid_match() -> dict[str, str]:
    return {
        "temporada": "2024/2025",
        "fecha_partido": "2024-08-01",
        "equipo_local": "A",
        "equipo_visitante": "B",
        "goles_local": "2",
        "goles_visitante": "1",
        "resultado_final": "H",
    }


def test_validate_separates_valid_and_invalid_matches(
    valid_match: dict[str, str],
) -> None:
    frame = pd.DataFrame(
        [
            valid_match,
            {
                "temporada": "2024/2025",
                "fecha_partido": "2024-08-02",
                "equipo_local": "C",
                "equipo_visitante": "D",
                "goles_local": "-1",
                "goles_visitante": "0",
                "resultado_final": "A",
            },
            {
                "temporada": "2024/2025",
                "fecha_partido": "2024-08-03",
                "equipo_local": "E",
                "equipo_visitante": "F",
                "goles_local": "0",
                "goles_visitante": "0",
                "resultado_final": "H",
            },
        ]
    )

    validos, errores = validate(frame)

    assert len(validos) == 1
    assert len(errores) == 2
    assert validos.iloc[0]["resultado_final"] == "H"
    assert pd.api.types.is_datetime64_any_dtype(validos["fecha_partido"])
    assert pd.api.types.is_numeric_dtype(validos["goles_local"])


@pytest.mark.parametrize("goals", ["-1", None])
def test_validate_rejects_invalid_goals(
    valid_match: dict[str, str], goals: str | None
) -> None:
    valid_match["goles_local"] = goals

    validos, errores = validate(pd.DataFrame([valid_match]))

    assert validos.empty
    assert len(errores) == 1


def test_validate_rejects_missing_required_columns() -> None:
    with pytest.raises(ValidationError, match="Faltan columnas obligatorias"):
        validate(pd.DataFrame({"equipo_local": ["A"]}))
