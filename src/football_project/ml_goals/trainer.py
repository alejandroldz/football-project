from football_project.ml_goals.trainers.goals_trainer import GoalsTrainer


class Trainer:
    """Envuelve un GoalsTrainer. Delega cualquier atributo/método al trainer interno."""

    def __init__(self, name: str = "goles", version: str = "1.0.0", trainer=None, con_cuotas: bool = True):
        self.trainer = trainer or GoalsTrainer(name=name, version=version, con_cuotas=con_cuotas)

    def __getattr__(self, item):
        return getattr(self.trainer, item)
