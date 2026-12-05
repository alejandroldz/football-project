"""Repositorio de un modelo y su manifiesto en una carpeta del disco."""
from pathlib import Path

from football_project.repositories import formato
from football_project.repositories.implementations.csv import ficheros
from football_project.repositories.interfaces.model_repository import ModelRepository


class CsvModelRepository(ModelRepository):
    """Un modelo (model.joblib) y su manifiesto (manifest.json) bajo una carpeta."""

    def __init__(self, key: str, root: str | Path = "."):
        self.root = Path(root)
        self.artifact = f"{key}/model.joblib"  # el nombre que se anota en el manifiesto
        self.manifest = f"{key}/manifest.json"

    def save(self, model, manifest: dict) -> None:
        ficheros.escribir(self.root / self.artifact, formato.modelo_a_bytes(model))
        ficheros.escribir(self.root / self.manifest, formato.manifiesto_a_bytes(manifest))

    def load(self):
        modelo = formato.modelo_de_bytes(ficheros.leer(self.root / self.artifact), self.artifact)
        return modelo, self.load_manifest()

    def load_manifest(self) -> dict:
        return formato.manifiesto_de_bytes(ficheros.leer(self.root / self.manifest), self.manifest)

    def exists(self) -> bool:
        return ficheros.sello(self.root / self.artifact) is not None and ficheros.sello(self.root / self.manifest) is not None

    def stamp(self) -> tuple:
        return ficheros.sello(self.root / self.artifact), ficheros.sello(self.root / self.manifest)
