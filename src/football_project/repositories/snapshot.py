"""Publica los archivos de una actualización mediante un puntero en R2."""
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

CURRENT = "football/current.json"


class SnapshotStore:
    def __init__(self, repository):
        self.repository = repository

    def head(self):
        return self.repository.head(CURRENT)

    @staticmethod
    def update_due(info, now):
        return info is None or now - info["LastModified"] >= timedelta(days=1)

    @staticmethod
    def prefix(info):
        return info["Metadata"]["prefix"] if info else ""

    def download(self, info, target):
        prefix = self.prefix(info)
        for key in self.repository.keys(prefix):
            path = Path(key.removeprefix(prefix))
            if path.is_absolute() or ".." in path.parts or path.parts[0] not in {"data", "models"}:
                raise ValueError(f"Ruta de actualización inválida: {key}")
            if self.repository.download(key, target / path) is None:
                raise FileNotFoundError(key)

    def publish(self, target, info):
        prefix = f"football/versions/{uuid4().hex}/"
        for folder in ("data", "models"):
            for path in sorted((target / folder).rglob("*")):
                if path.is_file() and not path.name.startswith(".escribiendo-"):
                    self.repository.upload(prefix + path.relative_to(target).as_posix(), path, None)
        response = self.repository.put(
            CURRENT, prefix.encode(), info, Metadata={"prefix": prefix}
        )
        return response["ETag"], prefix
