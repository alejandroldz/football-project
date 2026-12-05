from pathlib import Path


class CsvStateRepository:
    """Documentos de estado como ficheros de una carpeta."""

    def __init__(self, base_dir: str | Path = "data"):
        self.base_dir = Path(base_dir)

    def read(self, name):
        path = self.base_dir / name
        return path.read_text(encoding="utf-8") if path.is_file() else None

    def write(self, name, text):
        path = self.base_dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def stamp(self, name):
        path = self.base_dir / name
        if not path.is_file():
            return None
        stat = path.stat()
        return stat.st_mtime_ns, stat.st_size
