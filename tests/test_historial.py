from pathlib import Path

import pandas as pd
import pytest

from football_project import pipeline
from football_project.dataset import descargar_laliga, historial
from football_project.dataset.config import DatasetConfig
from football_project.dataset.scripts.elo import calcular_elo
from football_project.repositories.factory import create_next_matches_repository


def _partidos(filas):
    """Filas (fecha, local, visitante, goles_local, goles_visitante)."""
    return pd.DataFrame(
        {
            "fecha_partido": [f[0] for f in filas],
            "equipo_local": [f[1] for f in filas],
            "equipo_visitante": [f[2] for f in filas],
            "goles_local": [f[3] for f in filas],
            "goles_visitante": [f[4] for f in filas],
            "temporada": "2026/2027",
        }
    )


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """Histórico con un partido jugado y dos próximos (Elo y una métrica ya calculados)."""
    monkeypatch.chdir(tmp_path)
    for carpeta in ("data/raw", "data/processed", "data/next"):
        Path(carpeta).mkdir(parents=True)
    raw = _partidos([("2026-11-28", "celta", "betis", 1, 0)])
    raw.to_csv(DatasetConfig.OUTPUT_RAW, index=False)
    features = calcular_elo(raw).assign(metrica=7.0)
    features.to_csv(DatasetConfig.OUTPUT_FEATURES, index=False)
    proximos = pd.DataFrame(
        {
            "fecha_partido": ["2026-12-05", "2026-12-06"],
            "equipo_local": ["sevilla", "getafe"],
            "equipo_visitante": ["real madrid", "betis"],
            "elo_local_pre": [1500.0, 1500.0],
        }
    )
    create_next_matches_repository().save(proximos)
    return raw


def _con_resultado(raw, monkeypatch, *filas):
    nuevo = pd.concat([raw, _partidos(list(filas))], ignore_index=True)
    monkeypatch.setattr(descargar_laliga, "actualizar_resultados", lambda: (nuevo, True))
    return nuevo


def test_partido_jugado_pasa_al_historial_y_sale_de_proximos(repo, monkeypatch):
    _con_resultado(repo, monkeypatch, ("2026-12-05", "sevilla", "real madrid", 2, 0))

    assert historial.actualizar_historial() is True

    raw = pd.read_csv(DatasetConfig.OUTPUT_RAW)
    assert len(raw) == 2
    features = pd.read_csv(DatasetConfig.OUTPUT_FEATURES)
    nuevo = features[features["equipo_local"] == "sevilla"].iloc[0]
    assert nuevo["goles_local"] == 2
    assert pd.notna(nuevo["elo_local_pre"])  # el Elo sí se calcula
    assert pd.isna(nuevo["metrica"])  # el resto espera a la completa
    assert pd.read_csv(DatasetConfig.OUTPUT_ELO).shape[0] == 2
    proximos = create_next_matches_repository().get()
    assert list(proximos["equipo_local"]) == ["getafe"]


def test_sin_novedades_no_escribe_nada(repo, monkeypatch):
    monkeypatch.setattr(descargar_laliga, "actualizar_resultados", lambda: (repo, False))
    antes = {p: Path(p).read_bytes() for p in (DatasetConfig.OUTPUT_RAW, DatasetConfig.OUTPUT_FEATURES, "data/next/next_matches.csv")}

    assert historial.actualizar_historial() is False

    assert {p: Path(p).read_bytes() for p in antes} == antes


def test_historial_con_duplicados_se_rechaza_y_dice_cual(repo, monkeypatch, caplog):
    duplicado = pd.concat([repo, repo], ignore_index=True)
    monkeypatch.setattr(descargar_laliga, "actualizar_resultados", lambda: (duplicado, True))
    with pytest.raises(ValueError, match="duplicados"):
        historial.actualizar_historial()
    assert "celta-betis" in caplog.text


def test_historial_que_encoge_se_rechaza(repo, monkeypatch):
    monkeypatch.setattr(descargar_laliga, "actualizar_resultados", lambda: (repo.iloc[:0], True))
    with pytest.raises(ValueError, match="reducido"):
        historial.actualizar_historial()


def test_ultimo_proximo_jugado_deja_la_lista_vacia(repo, monkeypatch):
    _con_resultado(
        repo, monkeypatch,
        ("2026-12-05", "sevilla", "real madrid", 2, 0),
        ("2026-12-06", "getafe", "betis", 1, 1),
    )
    historial.actualizar_historial()
    assert create_next_matches_repository().get().empty


def test_sin_jugados_vale_aunque_cambie_la_fecha():
    proximos = pd.DataFrame({"equipo_local": ["Sevilla FC", "getafe"], "equipo_visitante": ["Real Madrid", "betis"]})
    jugados = pd.DataFrame({"equipo_local": ["sevilla"], "equipo_visitante": ["real madrid"]})
    assert list(historial.sin_jugados(proximos, jugados)["equipo_local"]) == ["getafe"]


def test_el_elo_de_todas_las_filas_queda_coherente(repo, monkeypatch):
    """Un partido publicado tarde y anterior al último reajusta el Elo posterior."""
    _con_resultado(repo, monkeypatch, ("2026-11-20", "celta", "sevilla", 3, 0))
    historial.actualizar_historial()
    features = pd.read_csv(DatasetConfig.OUTPUT_FEATURES).set_index("equipo_local")
    elo = pd.read_csv(DatasetConfig.OUTPUT_ELO).set_index("equipo_local")
    assert features.loc["celta", "elo_local_pre"].tolist() == elo.loc["celta", "elo_local_pre"].tolist()


def test_update_ligero_solo_actualiza_el_historial(monkeypatch):
    llamadas = []
    monkeypatch.setattr(historial, "actualizar_historial", lambda: llamadas.append("historial"))
    monkeypatch.setattr(descargar_laliga, "descargar_dataset", lambda **k: pytest.fail("football-data no se llama"))
    pipeline.update(completo=False)
    assert llamadas == ["historial"]
