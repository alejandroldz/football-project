from football_project.repositories.interfaces.blob_store import BlobStore


class StoreStateRepository:
    """Documentos de texto pequeños bajo una carpeta de cualquier almacén."""

    def __init__(self, store: BlobStore, base_dir: str = "data"):
        self.store = store
        self.base_dir = str(base_dir).rstrip("/")

    def _key(self, name):
        return f"{self.base_dir}/{name}"

    def read(self, name):
        data = self.store.read(self._key(name))
        return None if data is None else data.decode("utf-8")

    def write(self, name, text):
        self.store.write(self._key(name), text.encode("utf-8"))

    def stamp(self, name):
        return self.store.stamp(self._key(name))
