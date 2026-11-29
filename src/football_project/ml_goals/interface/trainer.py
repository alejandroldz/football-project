from typing import Any, Protocol

from football_project.repositories.interfaces.match_repository import MatchRepository
from football_project.repositories.interfaces.model_repository import ModelRepository


class Trainer(Protocol):
    def train_from_repository(
        self,
        repository: MatchRepository,
        params: dict,
        min_matches: int = 3,
        random_state: int = 42,
        test_size: float = 0.2,
    ) -> dict:
        ...

    def train(
        self,
        df: Any,
        params: dict,
        min_matches: int = 3,
        random_state: int = 42,
        test_size: float = 0.2,
    ) -> dict:
        ...

    def prepare(self, df: Any, test_size: float = 0.2, min_matches: int = 3) -> tuple:
        ...

    def save_bundle(self, results: dict, repository: ModelRepository) -> None:
        ...
