"""Repositorios en memoria, para tests: cada clase guarda sus propios bytes."""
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
    def __init__(self):
        self.data = None

    def stamp(self):
        return "memoria", formato.sello_de_bytes(self.data)

    def get_all(self) -> pd.DataFrame:
        return formato.partidos_de_bytes(self.data, "memoria")

    def save(self, df: pd.DataFrame) -> None:
        self.data = formato.tabla_a_bytes(df)

    def get_match(self, local: str, visitante: str, fecha: str | date) -> pd.Series:
        return formato.buscar_partido(self.get_all(), local, visitante, fecha)

    def get_random_match(self) -> pd.Series:
        return self.get_all().sample(n=1).iloc[0]


class MemoryNextMatchesRepository(NextMatchesRepository):
    def __init__(self):
        self.data = None

    def save(self, df: pd.DataFrame) -> None:
        self.data = formato.tabla_a_bytes(df)

    def get(self, limite: int | None = None) -> pd.DataFrame:
        return formato.proximos_de_bytes(self.data, "memoria", limite)

    def exists(self) -> bool:
        return self.data is not None


class MemoryPredictionHistoryRepository(PredictionHistoryRepository):
    def __init__(self, hoy: Callable[[], date] = formato.hoy_madrid):
        self.data = None
        self.hoy = hoy

    def exists(self) -> bool:
        return self.data is not None

    def get(self, desde: date | None = None, hasta: date | None = None) -> pd.DataFrame:
        return formato.historial_de_bytes(self.data, desde, hasta)

    def save(self, predictions: Sequence[MatchPrediction]) -> None:
        df = formato.historial_con_1x2(self.get(), predictions, self.hoy())
        self.data = formato.historial_a_bytes(df)

    def save_goals(self, predictions: Sequence[GoalsPrediction]) -> None:
        df = formato.historial_con_goles(self.get(), predictions, self.hoy())
        if df is not None:
            self.data = formato.historial_a_bytes(df)


class MemoryStateRepository(StateRepository):
    def __init__(self):
        self.documentos = {}

    def read(self, name: str) -> str | None:
        return formato.texto_de_bytes(self.documentos.get(name))

    def write(self, name: str, text: str) -> None:
        self.documentos[name] = formato.texto_a_bytes(text)

    def stamp(self, name: str):
        return formato.sello_de_bytes(self.documentos.get(name))


class MemoryModelRepository(ModelRepository):
    def __init__(self, key: str):
        self.artifact = f"{key}/model.joblib"  # el nombre que se anota en el manifiesto
        self.datos_modelo = None
        self.datos_manifiesto = None

    def save(self, model, manifest: dict) -> None:
        self.datos_modelo = formato.modelo_a_bytes(model)
        self.datos_manifiesto = formato.manifiesto_a_bytes(manifest)

    def load(self):
        modelo = formato.modelo_de_bytes(self.datos_modelo, self.artifact)
        return modelo, self.load_manifest()

    def load_manifest(self) -> dict:
        return formato.manifiesto_de_bytes(self.datos_manifiesto, "memoria")

    def exists(self) -> bool:
        return self.datos_modelo is not None and self.datos_manifiesto is not None

    def stamp(self) -> tuple:
        return formato.sello_de_bytes(self.datos_modelo), formato.sello_de_bytes(self.datos_manifiesto)
