from football_project.ml.predictors.match_predictor import MatchPredictor


class Predictor:
    """Envuelve un MatchPredictor. Delega cualquier atributo/método al predictor interno."""

    def __init__(self, model_path=None, manifest_path=None, predictor=None):
        if predictor is not None:
            self.predictor = predictor
        else:
            self.predictor = MatchPredictor(
                model_path=model_path, manifest_path=manifest_path
            )

    def __getattr__(self, item):
        return getattr(self.predictor, item)
