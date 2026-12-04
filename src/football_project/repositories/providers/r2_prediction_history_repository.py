from pathlib import Path

from football_project.repositories.interfaces.prediction_history_repository import PredictionHistoryRepository
from football_project.repositories.providers.csv_prediction_history_repository import CsvPredictionHistoryRepository
from football_project.repositories.providers.r2 import local_file


class R2PredictionHistoryRepository(PredictionHistoryRepository):
    def __init__(self, base_dir, storage):
        self.key = (Path(base_dir) / "predictions.csv").as_posix()
        self.storage = storage

    def get(self, desde=None, hasta=None):
        with local_file(self.storage, self.key) as (path, _):
            return CsvPredictionHistoryRepository(path.parent).get(desde, hasta)

    def exists(self):
        return self.storage.head(self.key) is not None

    def save(self, predictions):
        return self._save("save", predictions)

    def save_goals(self, predictions):
        return self._save("save_goals", predictions)

    def _save(self, method, predictions):
        with local_file(self.storage, self.key) as (path, info):
            repository = CsvPredictionHistoryRepository(path.parent)
            before = path.read_bytes() if path.exists() else None
            getattr(repository, method)(predictions)
            if path.exists() and path.read_bytes() != before:
                self.storage.upload(self.key, path, info)
        return Path(self.key)
