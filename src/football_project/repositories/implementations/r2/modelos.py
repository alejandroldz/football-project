"""Repositorio de un modelo y su manifiesto en Cloudflare R2."""
from football_project.repositories import formato
from football_project.repositories.implementations.r2 import objetos as objetos_r2
from football_project.repositories.interfaces.model_repository import ModelRepository
from football_project.repositories.implementations.r2.cliente import R2Client


class R2ModelRepository(ModelRepository):
    """Un modelo (model.joblib) y su manifiesto (manifest.json) bajo una carpeta."""

    def __init__(self, key: str, client: R2Client):
        self.key = key
        self.client = client
        self.artifact = f"{self.key}/model.joblib"
        self.manifest = f"{self.key}/manifest.json"

    def save(self, model, manifest: dict) -> None:
        objetos_r2.escribir(self.client, self.artifact, formato.modelo_a_bytes(model))
        objetos_r2.escribir(self.client, self.manifest, formato.manifiesto_a_bytes(manifest))

    def load(self):
        modelo = formato.modelo_de_bytes(objetos_r2.leer(self.client, self.artifact), self.artifact)
        return modelo, self.load_manifest()

    def load_manifest(self) -> dict:
        return formato.manifiesto_de_bytes(objetos_r2.leer(self.client, self.manifest), self.manifest)

    def exists(self) -> bool:
        return objetos_r2.sello(self.client, self.artifact) is not None and objetos_r2.sello(self.client, self.manifest) is not None

    def stamp(self) -> tuple:
        return objetos_r2.sello(self.client, self.artifact), objetos_r2.sello(self.client, self.manifest)
