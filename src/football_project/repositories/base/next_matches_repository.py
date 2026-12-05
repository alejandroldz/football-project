from io import BytesIO

import pandas as pd

from football_project.repositories.interfaces.blob_store import BlobStore
from football_project.repositories.interfaces.next_matches_repository import (
    NextMatchesRepository,
)


class BaseNextMatchesRepository(NextMatchesRepository):
    """Toda la lógica de los próximos partidos (CSV sobre un almacén)."""

    def __init__(self, store: BlobStore, key: str = "data/next/next_matches.csv") -> None:
        self.store = store
        self.key = str(key)

    def save(self, df: pd.DataFrame) -> None:
        csv = df.to_csv(index=False, date_format="%Y-%m-%d")
        self.store.write(self.key, csv.encode("utf-8-sig"))

    def get(self, limite: int | None = None) -> pd.DataFrame:
        data = self.store.read(self.key)
        if data is None:
            raise FileNotFoundError(f"No hay próximos partidos guardados en {self.key}")
        df = pd.read_csv(BytesIO(data), encoding="utf-8-sig")
        return df if limite is None else df.head(int(limite))

    def exists(self) -> bool:
        return self.store.stamp(self.key) is not None
