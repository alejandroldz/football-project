import pandas as pd
from unittest.mock import MagicMock, patch
import pytest

from football_project.dataset.descargar_laliga import descargar_dataset


class FakeDatasetClient:
    def __init__(self, df):
        self._df = df

    def descargar_dataset(self, anio_inicio, anio_fin):
        return self._df.copy()


def test_descargar_dataset_incremental_no_existing(tmp_path, monkeypatch):
    df_nuevos = pd.DataFrame(
        {
            "Date": pd.to_datetime(["2024-08-01", "2024-08-02"]),
            "HomeTeam": ["A", "B"],
            "AwayTeam": ["C", "D"],
            "FTHG": [2, 1],
            "FTAG": [1, 0],
            "FTR": ["H", "H"],
            "HxG": [1.5, 0.8],
            "AxG": [1.0, 0.5],
            "temporada": ["2024/2025", "2024/2025"],
        }
    )
    client = FakeDatasetClient(df_nuevos)

    with patch(
        "football_project.dataset.descargar_laliga.DatasetConfig"
    ) as mock_config:
        mock_config.INCREMENTAL = False
        mock_config.ANIO_INICIO = 2014
        df, hubo = descargar_dataset(client=client, incremental=False)
        assert hubo is True
        assert len(df) == 2


def test_descargar_dataset_empty_raises():
    client = FakeDatasetClient(pd.DataFrame())
    with pytest.raises(ValueError, match="No se descarg"):
        descargar_dataset(client=client, incremental=False)


def test_descargar_dataset_nuevos_empty_with_existing(tmp_path, monkeypatch):
    output_file = tmp_path / "laliga.csv"
    existing = pd.DataFrame(
        {
            "fecha_partido": pd.to_datetime(["2024-08-01"]),
            "equipo_local": ["A"],
            "equipo_visitante": ["B"],
            "goles_local": [2],
            "goles_visitante": [1],
            "goles_esperados_local": [1.5],
            "goles_esperados_visitante": [1.0],
            "resultado_final": ["H"],
            "temporada": ["2024/2025"],
        }
    )
    existing.to_csv(output_file, index=False, encoding="utf-8-sig")

    df_nuevos = pd.DataFrame(
        {
            "Date": pd.to_datetime(["2024-07-01"]),
            "HomeTeam": ["C"],
            "AwayTeam": ["D"],
            "FTHG": [1],
            "FTAG": [0],
            "FTR": ["H"],
            "HxG": [0.8],
            "AxG": [0.5],
            "temporada": ["2024/2025"],
        }
    )
    client = FakeDatasetClient(df_nuevos)

    with patch(
        "football_project.dataset.descargar_laliga.OUTPUT_FILE", output_file
    ):
        with patch(
            "football_project.dataset.descargar_laliga.DatasetConfig"
        ) as mock_config:
            mock_config.INCREMENTAL = True
            mock_config.ANIO_INICIO = 2014
            df, hubo = descargar_dataset(client=client, incremental=True)
            assert hubo is False
            assert len(df) == 1


def test_descargar_dataset_with_existing(tmp_path, monkeypatch):
    # Existing CSV
    output_file = tmp_path / "laliga.csv"
    existing = pd.DataFrame(
        {
            "fecha_partido": pd.to_datetime(["2024-08-01"]),
            "equipo_local": ["A"],
            "equipo_visitante": ["B"],
            "goles_local": [2],
            "goles_visitante": [1],
            "resultado_final": ["H"],
            "temporada": ["2024/2025"],
        }
    )
    existing.to_csv(output_file, index=False, encoding="utf-8-sig")

    df_nuevos = pd.DataFrame(
        {
            "Date": pd.to_datetime(["2024-08-02"]),
            "HomeTeam": ["C"],
            "AwayTeam": ["D"],
            "FTHG": [1],
            "FTAG": [0],
            "FTR": ["H"],
            "HxG": [0.8],
            "AxG": [0.5],
            "temporada": ["2024/2025"],
        }
    )
    client = FakeDatasetClient(df_nuevos)

    with patch(
        "football_project.dataset.descargar_laliga.OUTPUT_FILE", output_file
    ):
        with patch(
            "football_project.dataset.descargar_laliga.DatasetConfig"
        ) as mock_config:
            mock_config.INCREMENTAL = True
            mock_config.ANIO_INICIO = 2014
            df, hubo = descargar_dataset(client=client, incremental=True)
            assert hubo is True
            assert len(df) >= 1



def test_incremental_recovers_missing_matches_on_last_date(tmp_path, monkeypatch):
    """Una jornada publicada parcialmente se completa sin duplicar los ya guardados."""
    from football_project.dataset import descargar_laliga as module
    output = tmp_path / 'laliga.csv'
    full = pd.DataFrame({
        'Date': pd.to_datetime(['2025-01-05'] * 5),
        'HomeTeam': ['A', 'B', 'C', 'D', 'E'],
        'AwayTeam': ['F', 'G', 'H', 'I', 'J'],
        'FTHG': [1] * 5, 'FTAG': [0] * 5, 'FTR': ['H'] * 5,
        'HxG': [1.] * 5, 'AxG': [.5] * 5, 'temporada': ['2024/2025'] * 5,
    })
    existing = full.iloc[:3].rename(columns=module.COLUMNAS_RENOMBRAR)
    existing.to_csv(output, index=False)
    monkeypatch.setattr(module, 'OUTPUT_FILE', output)
    recovered, changed = descargar_dataset(FakeDatasetClient(full), incremental=True)
    assert changed is True
    assert len(recovered) == 5
    assert not recovered.duplicated(['fecha_partido','equipo_local','equipo_visitante']).any()
    recovered.to_csv(output,index=False)
    repeated, changed = descargar_dataset(FakeDatasetClient(full), incremental=True)
    assert changed is False
    assert len(repeated) == 5


def test_descargar_dataset_ingiere_partido_publicado_tarde(tmp_path):
    """Un partido anterior al último guardado (pero reciente) publicado más tarde se añade."""
    output_file = tmp_path / "laliga.csv"
    pd.DataFrame(
        {
            "fecha_partido": pd.to_datetime(["2026-11-29"]),
            "equipo_local": ["celta"],
            "equipo_visitante": ["villarreal"],
            "goles_local": [1],
            "goles_visitante": [2],
            "goles_esperados_local": [0.9],
            "goles_esperados_visitante": [1.1],
            "resultado_final": ["A"],
            "temporada": ["2026/2027"],
        }
    ).to_csv(output_file, index=False, encoding="utf-8-sig")
    tarde = pd.DataFrame(
        {
            "Date": pd.to_datetime(["2026-11-28"]),
            "HomeTeam": ["real madrid"],
            "AwayTeam": ["alaves"],
            "FTHG": [1],
            "FTAG": [2],
            "FTR": ["A"],
            "HxG": [1.0],
            "AxG": [1.0],
            "temporada": ["2026/2027"],
        }
    )
    with patch("football_project.dataset.descargar_laliga.OUTPUT_FILE", output_file):
        with patch("football_project.dataset.descargar_laliga.DatasetConfig") as mock_config:
            mock_config.INCREMENTAL = True
            mock_config.ANIO_INICIO = 2014
            df, hubo = descargar_dataset(client=FakeDatasetClient(tarde), incremental=True)
    assert hubo is True
    assert len(df) == 2
