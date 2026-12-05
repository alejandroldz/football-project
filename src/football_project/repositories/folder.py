"""Repositorios sobre una carpeta del disco. Cada clase solo elige el almacén: la lógica vive en `base/`."""
from pathlib import Path

from football_project.repositories.stores.local import LocalStore

from football_project.repositories.base.match_repository import BaseMatchRepository
from football_project.repositories.base.model_repository import BaseModelRepository
from football_project.repositories.base.next_matches_repository import (
    BaseNextMatchesRepository,
)
from football_project.repositories.base.prediction_history_repository import (
    BasePredictionHistoryRepository,
)
from football_project.repositories.base.state_repository import BaseStateRepository


class FolderMatchRepository(BaseMatchRepository):
    def __init__(self, key: str, root: str | Path = "."):
        super().__init__(LocalStore(root), key)


class FolderNextMatchesRepository(BaseNextMatchesRepository):
    def __init__(self, key: str, root: str | Path = "."):
        super().__init__(LocalStore(root), key)


class FolderPredictionHistoryRepository(BasePredictionHistoryRepository):
    def __init__(self, key: str, root: str | Path = ".", **opciones):
        super().__init__(LocalStore(root), key, **opciones)


class FolderStateRepository(BaseStateRepository):
    def __init__(self, key: str, root: str | Path = "."):
        super().__init__(LocalStore(root), key)


class FolderModelRepository(BaseModelRepository):
    def __init__(self, key: str, root: str | Path = "."):
        super().__init__(LocalStore(root), key)
