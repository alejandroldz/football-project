from pathlib import Path

from football_project.repositories.interfaces.match_repository import MatchRepository
from football_project.repositories.providers.csv_repository import CsvMatchRepository
from football_project.repositories.providers.r2 import local_file


class R2MatchRepository(MatchRepository):
    def __init__(self, path, storage):
        self.key = Path(path).as_posix()
        self.storage = storage

    def stamp(self):
        info = self.storage.head(self.key)
        return self.key, info["ETag"] if info else None

    def get_all(self):
        with local_file(self.storage, self.key) as (path, _):
            return CsvMatchRepository(path).get_all()

    def get_match(self, local, visitante, fecha):
        with local_file(self.storage, self.key) as (path, _):
            return CsvMatchRepository(path).get_match(local, visitante, fecha)

    def get_random_match(self):
        return self.get_all().sample(n=1).iloc[0]

    def save(self, df, ruta=None):
        key = Path(ruta).as_posix() if ruta is not None else self.key
        with local_file(self.storage, key, download=False) as (path, info):
            CsvMatchRepository(path).save(df)
            self.storage.upload(key, path, info)
        return Path(key)
