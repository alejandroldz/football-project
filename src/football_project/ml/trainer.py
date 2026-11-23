from football_project.ml.trainers.match_trainer import MatchTrainer


class Trainer:
    """Envuelve un MatchTrainer. Delega cualquier atributo/método al trainer interno."""

    def __init__(self, name: str = "model", version: str = "1.0.0", trainer=None):
        self.trainer = trainer or MatchTrainer(name=name, version=version)

    def __getattr__(self, item):
        return getattr(self.trainer, item)
