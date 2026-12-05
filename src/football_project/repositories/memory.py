"""Repositorios en memoria, para tests: los bytes viven en un dict clave -> bytes compartido."""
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


class MemoryMatchRepository(MatchRepository):
    def __init__(self, key: str, objetos: dict):
        self.key = key
        self.objetos = objetos

    def stamp(self):
        return self.key, formato.sello_de_bytes(self.objetos.get(self.key))

    def get_all(self) -> pd.DataFrame:
        return formato.partidos_de_bytes(self.objetos.get(self.key), self.key)

    def save(self, df: pd.DataFrame) -> None:
        self.objetos[self.key] = formato.tabla_a_bytes(df)

    def get_match(self, local: str, visitante: str, fecha: str | date) -> pd.Series:
        return formato.buscar_partido(self.get_all(), local, visitante, fecha)

    def get_random_match(self) -> pd.Series:
        return self.get_all().sample(n=1).iloc[0]


class MemoryNextMatchesRepository(NextMatchesRepository):
    def __init__(self, key: str, objetos: dict):
        self.key = key
        self.objetos = objetos

    def save(self, df: pd.DataFrame) -> None:
        self.objetos[self.key] = formato.tabla_a_bytes(df)

    def get(self, limite: int | None = None) -> pd.DataFrame:
        return formato.proximos_de_bytes(self.objetos.get(self.key), self.key, limite)

    def exists(self) -> bool:
        return self.key in self.objetos


class MemoryPredictionHistoryRepository(PredictionHistoryRepository):
    def __init__(self, key: str, objetos: dict, hoy: Callable[[], date] = formato.hoy_madrid):
        self.key = key
        self.objetos = objetos
        self.hoy = hoy

    def exists(self) -> bool:
        return self.key in self.objetos

    def get(self, desde: date | None = None, hasta: date | None = None) -> pd.DataFrame:
        return formato.historial_de_bytes(self.objetos.get(self.key), desde, hasta)

    def save(self, predictions: Sequence[MatchPrediction]) -> None:
        df = formato.historial_con_1x2(self.get(), predictions, self.hoy())
        self.objetos[self.key] = formato.historial_a_bytes(df)

    def save_goals(self, predictions: Sequence[GoalsPrediction]) -> None:
        df = formato.historial_con_goles(self.get(), predictions, self.hoy())
        if df is not None:
            self.objetos[self.key] = formato.historial_a_bytes(df)


class MemoryStateRepository(StateRepository):
    def __init__(self, key: str, objetos: dict):
        self.key = key
        self.objetos = objetos

    def read(self, name: str) -> str | None:
        return formato.texto_de_bytes(self.objetos.get(f"{self.key}/{name}"))

    def write(self, name: str, text: str) -> None:
        self.objetos[f"{self.key}/{name}"] = formato.texto_a_bytes(text)

    def stamp(self, name: str):
        return formato.sello_de_bytes(self.objetos.get(f"{self.key}/{name}"))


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
