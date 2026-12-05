import pandas as pd
import pytest
from pathlib import Path
from football_project.repositories.providers.csv_repository import CsvMatchRepository

from football_project.dataset.providers.mock import MockMatchDataProvider
from football_project.next_matches.next_matches_generator import NextMatchesGenerator
from football_project.next_matches.providers.mock import MockNextMatchesProvider
from football_project.next_matches.providers.odds_mock import MockOddsProvider
from football_project.repositories.providers.csv_next_matches_repository import (
    CsvNextMatchesRepository,
)


def test_mock_dataset_returns_injected_df():
    df = pd.DataFrame({"a": [1, 2]})
    provider = MockMatchDataProvider(df=df)
    out = provider.descargar(2020, 2021)
    assert out.equals(df)
    # No debe mutar el original
    out.loc[0, "a"] = 999
    assert provider.descargar(2020, 2021).iloc[0]["a"] == 1


def test_mock_dataset_empty():
    provider = MockMatchDataProvider()
    out = provider.descargar(2020, 2021)
    assert out.empty


def test_mock_dataset_raises_configured_error():
    provider = MockMatchDataProvider(error=RuntimeError("boom"))
    with pytest.raises(RuntimeError, match="boom"):
        provider.descargar(2020, 2021)


def test_mock_next_matches_returns_injected_and_limit():
    df = pd.DataFrame(
        {
            "fecha_partido": pd.to_datetime(["2025-01-01", "2025-01-02"]),
            "equipo_local": ["a", "b"],
            "equipo_visitante": ["c", "d"],
        }
    )
    provider = MockNextMatchesProvider(df=df)
    out = provider.obtener_proximos(limite=1)
    assert len(out) == 1
    assert list(out["equipo_local"]) == ["a"]


def test_mock_next_matches_empty():
    provider = MockNextMatchesProvider()
    out = provider.obtener_proximos()
    assert out.empty
    assert list(out.columns) == ["fecha_partido", "equipo_local", "equipo_visitante"]


def test_mock_next_matches_raises_configured_error():
    provider = MockNextMatchesProvider(error=ValueError("fail"))
    with pytest.raises(ValueError, match="fail"):
        provider.obtener_proximos()


def test_generator_empty_next_matches_raises(tmp_path: Path):
    repo = CsvNextMatchesRepository(base_dir=tmp_path)
    provider = MockNextMatchesProvider(df=pd.DataFrame(columns=["fecha_partido", "equipo_local", "equipo_visitante"]))
    gen = NextMatchesGenerator(provider, repo, historico=CsvMatchRepository(tmp_path / "hist.csv"))
    # histórico mínimo válido
    hist = pd.DataFrame(
        {
            "temporada": ["2024/2025"],
            "fecha_partido": ["2024-08-01"],
            "equipo_local": ["a"],
            "equipo_visitante": ["b"],
            "goles_local": [1],
            "goles_visitante": [0],
        }
    )
    hist.to_csv(tmp_path / "hist.csv", index=False)
    with pytest.raises(ValueError, match="No hay próximos partidos"):
        gen.generar()


def test_generator_handles_unknown_teams_without_crashing(tmp_path: Path):
    hist = pd.DataFrame(
        {
            "temporada": ["2024/2025"],
            "fecha_partido": ["2024-08-01"],
            "equipo_local": ["a"],
            "equipo_visitante": ["b"],
            "goles_local": [1],
            "goles_visitante": [0],
        }
    )
    hist.to_csv(tmp_path / "hist.csv", index=False)
    prox = pd.DataFrame(
        {
            "fecha_partido": pd.to_datetime(["2025-01-01"]),
            "equipo_local": ["equipo_nuevo_x"],
            "equipo_visitante": ["equipo_nuevo_y"],
        }
    )
    repo = CsvNextMatchesRepository(base_dir=tmp_path)
    provider = MockNextMatchesProvider(df=prox)
    gen = NextMatchesGenerator(provider, repo, historico=CsvMatchRepository(tmp_path / "hist.csv"))
    out_path = gen.generar()
    assert out_path.exists()


def test_generator_breaks_on_malformed_next_matches(tmp_path: Path):
    hist = pd.DataFrame(
        {
            "temporada": ["2024/2025"],
            "fecha_partido": ["2024-08-01"],
            "equipo_local": ["a"],
            "equipo_visitante": ["b"],
            "goles_local": [1],
            "goles_visitante": [0],
        }
    )
    hist.to_csv(tmp_path / "hist.csv", index=False)
    # Falta equipo_visitante
    prox = pd.DataFrame(
        {
            "fecha_partido": pd.to_datetime(["2025-01-01"]),
            "equipo_local": ["a"],
        }
    )
    repo = CsvNextMatchesRepository(base_dir=tmp_path)
    provider = MockNextMatchesProvider(df=prox)
    gen = NextMatchesGenerator(provider, repo, historico=CsvMatchRepository(tmp_path / "hist.csv"))
    with pytest.raises(KeyError):
        gen.generar()


def test_generator_breaks_on_malformed_historico(tmp_path: Path):
    hist = pd.DataFrame({"foo": [1]})
    hist.to_csv(tmp_path / "hist.csv", index=False)
    prox = pd.DataFrame(
        {
            "fecha_partido": pd.to_datetime(["2025-01-01"]),
            "equipo_local": ["a"],
            "equipo_visitante": ["b"],
        }
    )
    repo = CsvNextMatchesRepository(base_dir=tmp_path)
    provider = MockNextMatchesProvider(df=prox)
    gen = NextMatchesGenerator(provider, repo, historico=CsvMatchRepository(tmp_path / "hist.csv"))
    with pytest.raises(KeyError):
        gen.generar()


def test_generator_agrega_cuotas_y_probabilidades(tmp_path: Path):
    hist = pd.DataFrame(
        {
            "temporada": ["2024/2025"],
            "fecha_partido": ["2024-08-01"],
            "equipo_local": ["a"],
            "equipo_visitante": ["b"],
            "goles_local": [1],
            "goles_visitante": [0],
        }
    )
    hist.to_csv(tmp_path / "hist.csv", index=False)
    prox = pd.DataFrame(
        {
            "fecha_partido": pd.to_datetime(["2025-01-01"]),
            "equipo_local": ["a"],
            "equipo_visitante": ["b"],
        }
    )
    cuotas = pd.DataFrame(
        {
            "equipo_local": ["a"],
            "equipo_visitante": ["b"],
            "cuota_local": [2.10],
            "cuota_empate": [3.40],
            "cuota_visitante": [3.60],
        }
    )
    repo = CsvNextMatchesRepository(base_dir=tmp_path)
    gen = NextMatchesGenerator(
        MockNextMatchesProvider(df=prox),
        repo,
        historico=CsvMatchRepository(tmp_path / "hist.csv"),
        proveedor_cuotas=MockOddsProvider(cuotas),
    )

    out = pd.read_csv(gen.generar())

    assert {"cuota_local", "cuota_empate", "cuota_visitante"}.issubset(out.columns)
    probabilidades = out[
        ["prob_local_mercado", "prob_empate_mercado", "prob_visitante_mercado"]
    ].iloc[0]
    assert probabilidades.sum() == pytest.approx(1.0)


def test_generator_sin_cuotas_para_algun_partido(tmp_path: Path):
    hist = pd.DataFrame(
        {
            "temporada": ["2024/2025"],
            "fecha_partido": ["2024-08-01"],
            "equipo_local": ["a"],
            "equipo_visitante": ["b"],
            "goles_local": [1],
            "goles_visitante": [0],
        }
    )
    hist.to_csv(tmp_path / "hist.csv", index=False)
    prox = pd.DataFrame(
        {
            "fecha_partido": pd.to_datetime(["2025-01-01"]),
            "equipo_local": ["a"],
            "equipo_visitante": ["b"],
        }
    )
    repo = CsvNextMatchesRepository(base_dir=tmp_path)
    gen = NextMatchesGenerator(
        MockNextMatchesProvider(df=prox),
        repo,
        historico=CsvMatchRepository(tmp_path / "hist.csv"),
        proveedor_cuotas=MockOddsProvider(),
    )

    out = pd.read_csv(gen.generar())

    assert "prob_local_mercado" in out.columns
    assert out["prob_local_mercado"].isna().all()
