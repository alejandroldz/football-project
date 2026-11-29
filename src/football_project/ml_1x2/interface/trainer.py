from typing import Any, Protocol

from football_project.repositories.interfaces.match_repository import MatchRepository


class Trainer(Protocol):
    def train_from_repository(
        self,
        repository: MatchRepository,
        param_grid: dict,
        modelo: str = "xgb",
        min_matches: int = 3,
        random_state: int = 42,
        test_size: float = 0.2,
    ) -> dict:
        ...

    def train(
        self,
        df: Any,
        param_grid: dict,
        modelo: str = "xgb",
        min_matches: int = 3,
        random_state: int = 42,
        test_size: float = 0.2,
    ) -> dict:
        ...

    def prepare(self, df: Any, test_size: float = 0.2, min_matches: int = 3) -> tuple:
        ...

    def save_bundle(self, results: dict, output_path: Any) -> None:
        ...