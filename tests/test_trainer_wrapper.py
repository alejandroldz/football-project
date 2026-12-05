import pandas as pd

from football_project.ml_1x2.trainer import Trainer
from football_project.ml_1x2.trainers.match_trainer import MatchTrainer


def test_trainer_es_el_match_trainer():
    trainer = Trainer(name="X", version="1.0")
    assert isinstance(trainer, MatchTrainer)
    assert (trainer.name, trainer.version) == ("X", "1.0")
