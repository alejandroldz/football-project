"""Repositorios en memoria. Cada clase solo elige el almacén: la lógica vive en `base/`."""
from football_project.repositories.stores.memory import MemoryStore

from football_project.repositories.base.match_repository import BaseMatchRepository
from football_project.repositories.base.model_repository import BaseModelRepository
from football_project.repositories.base.next_matches_repository import (
    BaseNextMatchesRepository,
)
from football_project.repositories.base.prediction_history_repository import (
    BasePredictionHistoryRepository,
)
from football_project.repositories.base.state_repository import BaseStateRepository


class MemoryMatchRepository(BaseMatchRepository):
    def __init__(self, key: str, store: MemoryStore | None = None):
        super().__init__(store or MemoryStore(), key)


class MemoryNextMatchesRepository(BaseNextMatchesRepository):
    def __init__(self, key: str, store: MemoryStore | None = None):
        super().__init__(store or MemoryStore(), key)


class MemoryPredictionHistoryRepository(BasePredictionHistoryRepository):
    def __init__(self, key: str, store: MemoryStore | None = None, **opciones):
        super().__init__(store or MemoryStore(), key, **opciones)


class MemoryStateRepository(BaseStateRepository):
    def __init__(self, key: str, store: MemoryStore | None = None):
        super().__init__(store or MemoryStore(), key)


class MemoryModelRepository(BaseModelRepository):
    def __init__(self, key: str, store: MemoryStore | None = None):
        super().__init__(store or MemoryStore(), key)
