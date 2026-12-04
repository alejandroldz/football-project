from pathlib import Path

from football_project.repositories.interfaces.next_matches_repository import NextMatchesRepository
from football_project.repositories.providers.csv_next_matches_repository import CsvNextMatchesRepository
from football_project.repositories.providers.r2 import local_file


class R2NextMatchesRepository(NextMatchesRepository):
    def __init__(self, base_dir, storage):
        self.base_dir = Path(base_dir)
        self.storage = storage

    def _key(self, limite):
        name = "next_matches.csv" if limite is None else f"next_matches_l{limite}.csv"
        return (self.base_dir / name).as_posix()

    def get(self, limite=None):
        key = self._key(limite)
        with local_file(self.storage, key) as (path, _):
            return CsvNextMatchesRepository(path.parent).get(limite)

    def save(self, df, limite=None):
        key = self._key(limite)
        with local_file(self.storage, key, download=False) as (path, info):
            CsvNextMatchesRepository(path.parent).save(df, limite)
            self.storage.upload(key, path, info)
        return Path(key)

    def exists(self, limite=None):
        return self.storage.head(self._key(limite)) is not None

    def exist(self, limite=None):
        return self.exists(limite)
