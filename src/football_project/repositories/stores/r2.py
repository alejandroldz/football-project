from contextlib import closing


class R2Store:
    """Objetos de Cloudflare R2 con escritura condicional por ETag."""

    def __init__(self, storage):
        self.storage = storage

    def read(self, key):
        info = self.storage.head(key)
        if info is None:
            return None
        with closing(self.storage.get(key, info["ETag"])) as body:
            return body.read()

    def write(self, key, data):
        self.storage.put(key, data, self.storage.head(key))

    def stamp(self, key):
        info = self.storage.head(key)
        return info["ETag"] if info else None
