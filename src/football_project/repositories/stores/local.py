from pathlib import Path


class LocalStore:
    """Objetos como ficheros bajo una carpeta raíz."""

    def __init__(self, root: str | Path = "."):
        self.root = Path(root)

    def read(self, key):
        path = self.root / key
        return path.read_bytes() if path.is_file() else None

    def write(self, key, data):
        path = self.root / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def stamp(self, key):
        path = self.root / key
        if not path.is_file():
            return None
        stat = path.stat()
        return stat.st_mtime_ns, stat.st_size, stat.st_ino
