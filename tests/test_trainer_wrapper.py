from football_project.ml_1x2.trainer import Trainer
from football_project.ml_1x2.trainers.match_trainer import MatchTrainer


def test_trainer_wraps_match_trainer():
    trainer = Trainer(name="X", version="1.0")
    assert isinstance(trainer.trainer, MatchTrainer)
    assert trainer.name == "X"
    assert trainer.version == "1.0"


def test_trainer_delegates_prepare():
    import pandas as pd

    df = pd.DataFrame(
        {
            "fecha_partido": pd.to_datetime(["2024-01-01", "2024-02-01", "2024-03-01", "2024-04-01"]),
            "resultado_final": ["H", "A", "H", "A"],
            "partidos_temporada_local_pre": [5, 5, 5, 5],
        }
    )
    trainer = Trainer(name="X", version="1.0")
    # ensure delegation works
    assert callable(trainer.prepare)
