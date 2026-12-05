import json
from io import BytesIO
from typing import Any

import joblib

from football_project.repositories.interfaces.blob_store import BlobStore
from football_project.repositories.interfaces.model_repository import ModelRepository


class BaseModelRepository(ModelRepository):
    """Toda la lógica de un modelo (model.joblib y manifest.json) sobre un almacén."""

    def __init__(self, store: BlobStore, prefix: str):
        self.store = store
        self.artifact = f"{prefix}/model.joblib"
        self._manifest = f"{prefix}/manifest.json"

    def save(self, model: Any, manifest: dict) -> None:
        buffer = BytesIO()
        joblib.dump(model, buffer)
        self.store.write(self.artifact, buffer.getvalue())
        self.store.write(self._manifest, json.dumps(manifest, indent=4).encode("utf-8"))

    def load(self) -> tuple[Any, dict]:
        data = self.store.read(self.artifact)
        if data is None:
            raise FileNotFoundError(f"Model file not found at {self.artifact}")
        return joblib.load(BytesIO(data)), self.load_manifest()

    def load_manifest(self) -> dict:
        data = self.store.read(self._manifest)
        if data is None:
            raise FileNotFoundError(f"Manifest file not found at {self._manifest}")
        return json.loads(data.decode("utf-8"))

    def exists(self) -> bool:
        modelo, manifiesto = self.stamp()
        return modelo is not None and manifiesto is not None

    def stamp(self) -> tuple:
        return self.store.stamp(self.artifact), self.store.stamp(self._manifest)
