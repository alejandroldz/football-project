from contextlib import closing
from pathlib import Path


class R2StateRepository:
    """Documentos de estado como objetos de R2 bajo una carpeta."""

    def __init__(self, base_dir, storage):
        self.base_dir = Path(base_dir)
        self.storage = storage

    def _key(self, name):
        return (self.base_dir / name).as_posix()

    def read(self, name):
        info = self.storage.head(self._key(name))
        if info is None:
            return None
        with closing(self.storage.get(self._key(name), info["ETag"])) as body:
            return body.read().decode("utf-8")

    def write(self, name, text):
        key = self._key(name)
        self.storage.put(key, text.encode("utf-8"), self.storage.head(key))

    def stamp(self, name):
        info = self.storage.head(self._key(name))
        return info["ETag"] if info else None
