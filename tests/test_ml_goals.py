from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from football_project.ml_goals import scoreline
from football_project.ml_goals.contracts.contracts import GoalsPrediction, GoalsRequest
from football_project.ml_goals.predictor import Predictor
from football_project.ml_goals.predictors.goals_predictor import GoalsPredictor
from football_project.ml_goals.trainer import Trainer
from football_project.columnas import MERCADO
from football_project.ml_goals.contracts.contracts import FEATURES
from football_project.ml_goals.trainers.goals_trainer import GoalsTrainer
from football_project.ml_goals.predictor import cargar_predictor
from tests.fakes import model_repo


def test_contract_matches_trainer_features():
    assert list(GoalsRequest.model_fields) == FEATURES


def test_scoreline_is_a_distribution():
    lh, la = np.array([1.5, 0.4]), np.array([1.1, 2.0])
    m = scoreline.matriz(lh, la)
    assert np.allclose(m.sum(axis=(1, 2)), 1)
    mk = scoreline.mercados(m)
    top = scoreline.marcadores_probables(m)
    assert len(top) == scoreline.TOP_MARCADORES and list(top.values()) == sorted(top.values(), reverse=True)
    assert np.allclose(mk["local_gana"] + mk["empate"] + mk["visitante_gana"], 1)
    totales = [mk["total_mas"][l] for l in scoreline.LINEAS_TOTAL]
    assert all(a[0] >= b[0] for a, b in zip(totales, totales[1:]))


def test_split_is_temporal_without_overlap(partidos_goles):
    trainer = GoalsTrainer("g", "1")
    d = partidos_goles
    X_train, X_test, y_train, y_test = trainer.prepare(d, test_size=0.25)
    assert len(X_train) + len(X_test) == len(d)
    assert list(X_train.columns) == FEATURES and list(y_train.columns) == ["goles_local", "goles_visitante"]
    assert X_train.index.max() < X_test.index.min()


def test_without_odds_drops_market_features():
    assert not set(MERCADO) & set(GoalsTrainer("g", "1", con_cuotas=False).features)
    assert set(MERCADO) <= set(GoalsTrainer("g", "1").features)


def test_trainer_validates_arguments(partidos_goles):
    trainer = GoalsTrainer("g", "1")
    with pytest.raises(ValueError):
        trainer.prepare(partidos_goles, test_size=1.5)
    with pytest.raises(ValueError):
        trainer.prepare(partidos_goles.assign(partidos_temporada_local_pre=0), min_matches=3)


def test_model_beats_constant_baseline(goles_entrenado):
    results, _ = goles_entrenado
    assert results["metrics"]["log_score_marcador"] < results["baseline"]["log_score_marcador"]


def test_bundle_roundtrip_through_repository(goles_entrenado):
    results, repo = goles_entrenado
    assert repo.exists()
    modelo, manifest = repo.load()
    assert manifest["feature_columns"] == FEATURES and manifest["metrics"] == results["metrics"]
    assert set(modelo) == {"local", "visitante"}


def test_predictor_returns_valid_contract(goles_entrenado, partidos_goles):
    _, repo = goles_entrenado
    predictor = GoalsPredictor(repo)
    row = partidos_goles.iloc[0]
    p = predictor.predict(row)
    assert isinstance(p, GoalsPrediction)
    assert p.goles_esperados_local > 0 and p.goles_esperados_visitante > 0
    assert all(0 < v <= 1 for v in p.marcadores_probables.values())
    assert set(p.total_mas) == {str(l) for l in scoreline.LINEAS_TOTAL}
    assert all(len(k.split("-")) == 2 for k in p.marcadores_probables)


def test_predictor_accepts_missing_odds_and_rejects_missing_columns(goles_entrenado, partidos_goles):
    _, repo = goles_entrenado
    predictor = GoalsPredictor(repo)
    row = partidos_goles.iloc[0].copy()
    row[MERCADO] = np.nan
    assert predictor.predict(row).local == "a"
    with pytest.raises(ValueError, match="Missing"):
        predictor.validate_features(GoalsRequest(elo_diferencia_ajustada_pre=0.1))


def test_wrappers_and_odds_fallback(tmp_path, partidos_goles):
    d = partidos_goles
    for con_cuotas, prefijo in ((True, "goals"), (False, "goals/sin_cuotas")):
        trainer = Trainer(name="goles", version="1", con_cuotas=con_cuotas)
        trainer.save_bundle(trainer.train(d), model_repo(tmp_path, prefijo))
    predictor = cargar_predictor(lambda modelo: model_repo(tmp_path, modelo))
    row = d.iloc[0].copy()
    assert predictor.modelo(row) is predictor.predictor
    row[MERCADO] = np.nan
    assert predictor.modelo(row) is predictor.sin_cuotas
    assert predictor.predict(row).local == "a"
    assert "prob_local_mercado" not in predictor.sin_cuotas.manifest["feature_columns"]


def test_model_repository_factory_and_stamp(tmp_path):
    repo = model_repo(tmp_path)
    assert not repo.exists()
    with pytest.raises(FileNotFoundError):
        repo.load()
    repo.save({"x": 1}, {"name": "n"})
    antes = repo.stamp()
    assert repo.load() == ({"x": 1}, {"name": "n"})
    repo.save({"x": list(range(500))}, {"name": "n"})
    assert repo.stamp() != antes


def test_ml_goals_does_no_file_io():
    """Todo acceso a ficheros pasa por repositorios."""
    src = Path(__file__).resolve().parents[1] / "src/football_project/ml_goals"
    for f in src.rglob("*.py"):
        text = f.read_text()
        for prohibido in ("joblib", "read_csv", "to_csv", "open(", "read_text", "write_text", "json.dump"):
            assert prohibido not in text, f"{f.name} usa {prohibido}"


def test_ml_goals_does_not_depend_on_ml_1x2():
    src = Path(__file__).resolve().parents[1] / "src/football_project/ml_goals"
    assert all("ml_1x2" not in f.read_text() for f in src.rglob("*.py"))


def test_scoreline_matrix_grows_with_lambda_and_rejects_lost_mass(monkeypatch):
    assert scoreline.matriz([8.0], [0.5]).shape[1] > scoreline.MAX_GOLES + 1
    assert np.isclose(scoreline.matriz([8.0], [0.5]).sum(), 1)
    monkeypatch.setattr(scoreline, "MASA_TRUNCADA_MAX", -1)
    with pytest.raises(ValueError, match="masa"):
        scoreline.matriz([1.0], [1.0])


def test_trainer_requires_columns_and_drops_rows_without_targets(partidos_goles):
    trainer = GoalsTrainer("g", "1")
    with pytest.raises(ValueError, match="Missing required columns"):
        trainer.prepare(partidos_goles.drop(columns=["goles_local"]))
    partidos_goles.loc[:9, "goles_local"] = np.nan
    X_train, X_test, *_ = trainer.prepare(partidos_goles)
    assert len(X_train) + len(X_test) == len(partidos_goles) - 10


def test_model_with_odds_trains_only_on_rows_with_all_odds(partidos_goles):
    partidos_goles.loc[:49, "prob_local_mercado"] = np.nan
    con, sin = GoalsTrainer("g", "1"), GoalsTrainer("g", "1", con_cuotas=False)
    assert sum(map(len, con.prepare(partidos_goles)[:2])) == len(partidos_goles) - 50
    assert sum(map(len, sin.prepare(partidos_goles)[:2])) == len(partidos_goles)


def test_metrics_include_calibration_and_poisson_deviance(goles_entrenado):
    metrics = goles_entrenado[0]["metrics"]
    assert {"ece_mas_2_5", "deviance_goles_local", "deviance_goles_visitante"} <= set(metrics)
    assert 0 <= metrics["ece_mas_2_5"] <= 1 and metrics["deviance_goles_local"] > 0


def test_predictor_wrapper_requires_odds_model_when_odds_are_missing(goles_entrenado):
    _, repo = goles_entrenado
    solo_con_cuotas = Predictor(predictor=GoalsPredictor(repo))
    with pytest.raises(ValueError, match="cuotas"):
        solo_con_cuotas.modelo({c: np.nan for c in MERCADO})


def test_formato_del_bundle_de_goles(goles_entrenado):
    """Contrato: el modelo guardado es {'local': [...], 'visitante': [...]} y el manifiesto
    declara las columnas y los objetivos que el predictor necesita."""
    _, repo = goles_entrenado
    modelo, manifest = repo.load()
    assert set(modelo) == {"local", "visitante"}
    assert all(isinstance(lado, list) and lado for lado in modelo.values())
    assert {"name", "version", "feature_columns", "targets", "metrics"} <= set(manifest)
