"""Publica los archivos de una actualización mediante un puntero en R2."""
import logging
import re
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

CURRENT = "football/current.json"
ACTIVE_PREFIX_FILE = "version_activa_r2"
VERSIONS = "football/versions/"
VERSION_PREFIX = re.compile(rf"{VERSIONS}[0-9a-f]{{32}}/")
logger = logging.getLogger(__name__)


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
        previous = self.prefix(info)
        prefix = f"{VERSIONS}{uuid4().hex}/"
        # Solo se consideran objetos que ya existían antes de esta publicación.
        # Si gana el cambio condicional del puntero, otra publicación que partía
        # de la misma versión no podrá activar uno de esos prefijos.
        obsolete = []
        try:
            obsolete = [
                key for key in self.repository.keys(VERSIONS)
                if VERSION_PREFIX.match(key) and not key.startswith(previous or prefix)
            ]
        except Exception:
            logger.exception("No se pudieron listar las versiones antiguas de R2")
        for folder in ("data", "models"):
            for path in sorted((target / folder).rglob("*")):
                if path.is_file() and not path.name.startswith(".escribiendo-"):
                    self.repository.upload(prefix + path.relative_to(target).as_posix(), path, None)
        metadata = {"prefix": prefix}
        if previous:
            metadata["previous-prefix"] = previous
        response = self.repository.put(CURRENT, prefix.encode(), info, Metadata=metadata)
        if obsolete:
            try:
                self.repository.delete_keys(obsolete)
            except Exception:
                logger.exception("Versión publicada, pero falló la limpieza de R2")
        return response["ETag"], prefix
