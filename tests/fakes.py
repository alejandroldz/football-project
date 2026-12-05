"""Construye repositorios sobre carpetas locales para los tests."""
import hashlib
import io
from pathlib import Path

from football_project.repositories.providers.csv_next_matches_repository import (
    CsvNextMatchesRepository,
)
from football_project.repositories.providers.csv_prediction_history_repository import (
    CsvPredictionHistoryRepository,
)
from football_project.repositories.providers.csv_repository import CsvMatchRepository
from football_project.repositories.providers.store_model_repository import (
    StoreModelRepository,
)
from football_project.repositories.providers.store_state_repository import (
    StoreStateRepository,
)
from football_project.repositories.stores.local import LocalStore


def match_repo(path):
    path = Path(path)
    return CsvMatchRepository(LocalStore(path.parent), path.name)


def next_repo(folder):
    return CsvNextMatchesRepository(LocalStore(folder), "next_matches.csv")


def history_repo(folder, **kwargs):
    return CsvPredictionHistoryRepository(LocalStore(folder), "predictions.csv", **kwargs)


def model_repo(folder, prefix="m"):
    return StoreModelRepository(LocalStore(folder), prefix)


def datos_modelos(folder, historial=None):
    """Datos mínimos con modelos 1x2 en `folder` y `folder/sin_cuotas`."""
    from types import SimpleNamespace

    prefijos = {"1x2": ".", "1x2/sin_cuotas": "sin_cuotas"}
    return SimpleNamespace(modelos=lambda modelo: model_repo(folder, prefijos[modelo]), historial=historial)


def state_repo(folder):
    return StoreStateRepository(LocalStore(folder), ".")


class FakeR2:
    """R2 de mentira: ETag por contenido y escritura condicional (IfMatch/IfNoneMatch)."""

    def __init__(self):
        self.objects = {}

    def head(self, key):
        if key not in self.objects:
            return None
        return {"ETag": hashlib.md5(self.objects[key]).hexdigest()}

    def get(self, key, etag):
        info = self.head(key)
        if info is None or info["ETag"] != etag:
            raise RuntimeError("PreconditionFailed")
        return io.BytesIO(self.objects[key])

    def put(self, key, body, info, **options):
        actual = self.head(key)
        if info is None and actual is not None:
            raise RuntimeError("PreconditionFailed: IfNoneMatch")
        if info is not None and (actual is None or actual["ETag"] != info["ETag"]):
            raise RuntimeError("PreconditionFailed: IfMatch")
        self.objects[key] = bytes(body)
