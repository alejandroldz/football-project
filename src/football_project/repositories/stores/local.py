import os
import tempfile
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
        descriptor, temporal = tempfile.mkstemp(dir=path.parent, prefix=".escribiendo-")
        try:
            with os.fdopen(descriptor, "wb") as file:
                file.write(data)
            os.replace(temporal, path)  # atómica: cada versión es un fichero nuevo
        except BaseException:
            Path(temporal).unlink(missing_ok=True)
            raise

    def stamp(self, key):
        path = self.root / key
        if not path.is_file():
            return None
        stat = path.stat()
        return stat.st_mtime_ns, stat.st_size, stat.st_ino
