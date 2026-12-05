"""Repositorios sobre Cloudflare R2: cada clase lee y escribe sus objetos.
"""
from football_project.repositories import objetos_r2
from football_project.repositories.r2_client import R2Client
from datetime import date
from typing import Callable, Sequence

import pandas as pd

from football_project.ml_1x2.contracts.contracts import MatchPrediction
from football_project.ml_goals.contracts.contracts import GoalsPrediction
from football_project.repositories import formato
from football_project.repositories.interfaces.match_repository import MatchRepository
from football_project.repositories.interfaces.model_repository import ModelRepository
from football_project.repositories.interfaces.next_matches_repository import NextMatchesRepository
from football_project.repositories.interfaces.prediction_history_repository import PredictionHistoryRepository
from football_project.repositories.interfaces.state_repository import StateRepository


class R2MatchRepository(MatchRepository):
    def __init__(self, key: str, client: R2Client):
        self.key = key
        self.client = client

    def stamp(self):
        return self.key, objetos_r2.sello(self.client, self.key)

    def get_all(self) -> pd.DataFrame:
        return formato.partidos_de_bytes(objetos_r2.leer(self.client, self.key), self.key)

    def save(self, df: pd.DataFrame) -> None:
        objetos_r2.escribir(self.client, self.key, formato.tabla_a_bytes(df))

    def get_match(self, local: str, visitante: str, fecha: str | date) -> pd.Series:
        return formato.buscar_partido(self.get_all(), local, visitante, fecha)

    def get_random_match(self) -> pd.Series:
        return self.get_all().sample(n=1).iloc[0]


class R2NextMatchesRepository(NextMatchesRepository):
    def __init__(self, key: str, client: R2Client):
        self.key = key
        self.client = client

    def save(self, df: pd.DataFrame) -> None:
        objetos_r2.escribir(self.client, self.key, formato.tabla_a_bytes(df))

    def get(self, limite: int | None = None) -> pd.DataFrame:
        return formato.proximos_de_bytes(objetos_r2.leer(self.client, self.key), self.key, limite)

    def exists(self) -> bool:
        return objetos_r2.sello(self.client, self.key) is not None


class R2PredictionHistoryRepository(PredictionHistoryRepository):
    def __init__(self, key: str, client: R2Client, hoy: Callable[[], date] = formato.hoy_madrid):
        self.key = key
        self.client = client
        self.hoy = hoy

    def exists(self) -> bool:
        return objetos_r2.sello(self.client, self.key) is not None

    def get(self, desde: date | None = None, hasta: date | None = None) -> pd.DataFrame:
        return formato.historial_de_bytes(objetos_r2.leer(self.client, self.key), desde, hasta)

    def save(self, predictions: Sequence[MatchPrediction]) -> None:
        df = formato.historial_con_1x2(self.get(), predictions, self.hoy())
        objetos_r2.escribir(self.client, self.key, formato.historial_a_bytes(df))

    def save_goals(self, predictions: Sequence[GoalsPrediction]) -> None:
        df = formato.historial_con_goles(self.get(), predictions, self.hoy())
        if df is not None:
            objetos_r2.escribir(self.client, self.key, formato.historial_a_bytes(df))


class R2StateRepository(StateRepository):
    def __init__(self, key: str, client: R2Client):
        self.key = key
        self.client = client

    def read(self, name: str) -> str | None:
        return formato.texto_de_bytes(objetos_r2.leer(self.client, f"{self.key}/{name}"))

    def write(self, name: str, text: str) -> None:
        objetos_r2.escribir(self.client, f"{self.key}/{name}", formato.texto_a_bytes(text))

    def stamp(self, name: str):
        return objetos_r2.sello(self.client, f"{self.key}/{name}")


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
