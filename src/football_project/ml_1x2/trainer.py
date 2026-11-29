from football_project.ml_1x2.trainers.match_trainer import MatchTrainer


class Trainer:
    """Envuelve un MatchTrainer. Delega cualquier atributo/método al trainer interno."""

    def __init__(self, name: str = "model", version: str = "1.0.0", trainer=None, con_cuotas: bool = True):
        self.trainer = trainer or MatchTrainer(name=name, version=version, con_cuotas=con_cuotas)

    def __getattr__(self, item):
        return getattr(self.trainer, item)
