"""Repositorio de un modelo y su manifiesto en memoria (un dict de bytes)."""
from football_project.repositories import formato
from football_project.repositories.interfaces.model_repository import ModelRepository


class MemoryModelRepository(ModelRepository):
    """Un modelo (model.joblib) y su manifiesto (manifest.json) bajo una clave."""

    def __init__(self, key: str, objetos: dict):
        self.objetos = objetos
        self.artifact = f"{key}/model.joblib"  # el nombre que se anota en el manifiesto
        self.manifest = f"{key}/manifest.json"

    def save(self, model, manifest: dict) -> None:
        self.objetos[self.artifact] = formato.modelo_a_bytes(model)
        self.objetos[self.manifest] = formato.manifiesto_a_bytes(manifest)

    def load(self):
        modelo = formato.modelo_de_bytes(self.objetos.get(self.artifact), self.artifact)
        return modelo, self.load_manifest()

    def load_manifest(self) -> dict:
        return formato.manifiesto_de_bytes(self.objetos.get(self.manifest), self.manifest)

    def exists(self) -> bool:
        return self.artifact in self.objetos and self.manifest in self.objetos

    def stamp(self) -> tuple:
        return formato.sello_de_bytes(self.objetos.get(self.artifact)), formato.sello_de_bytes(self.objetos.get(self.manifest))
