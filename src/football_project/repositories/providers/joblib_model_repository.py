import json
from pathlib import Path
from typing import Any

import joblib


class JoblibModelRepository:
    """Guarda el modelo en `model.joblib` y su manifiesto en `manifest.json`."""

    def __init__(self, base_dir: str | Path):
        self.model_path = Path(base_dir) / "model.joblib"
        self.manifest_path = Path(base_dir) / "manifest.json"

    def save(self, model: Any, manifest: dict) -> None:
        self.model_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(model, self.model_path)
        self.manifest_path.write_text(json.dumps(manifest, indent=4), encoding="utf-8")

    def load(self) -> tuple[Any, dict]:
        for path in (self.model_path, self.manifest_path):
            if not path.is_file():
                raise FileNotFoundError(f"Model file not found at {path}")
        manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        return joblib.load(self.model_path), manifest

    def exists(self) -> bool:
        return self.model_path.is_file() and self.manifest_path.is_file()

    def stamp(self) -> tuple:
        return tuple(
            (s.st_mtime_ns, s.st_size, s.st_ino)
            for s in (p.stat() for p in (self.model_path, self.manifest_path))
        )
