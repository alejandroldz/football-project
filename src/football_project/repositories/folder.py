"""Repositorios sobre una carpeta del disco: cada clase lee y escribe sus archivos.
"""
from pathlib import Path

from football_project.repositories import ficheros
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


class FolderMatchRepository(MatchRepository):
    def __init__(self, key: str, root: str | Path = "."):
        self.key = Path(root) / key

    def stamp(self):
        return self.key, ficheros.sello(self.key)

    def get_all(self) -> pd.DataFrame:
        return formato.partidos_de_bytes(ficheros.leer(self.key), self.key)

    def save(self, df: pd.DataFrame) -> None:
        ficheros.escribir(self.key, formato.tabla_a_bytes(df))

    def get_match(self, local: str, visitante: str, fecha: str | date) -> pd.Series:
        return formato.buscar_partido(self.get_all(), local, visitante, fecha)

    def get_random_match(self) -> pd.Series:
        return self.get_all().sample(n=1).iloc[0]


class FolderNextMatchesRepository(NextMatchesRepository):
    def __init__(self, key: str, root: str | Path = "."):
        self.key = Path(root) / key

    def save(self, df: pd.DataFrame) -> None:
        ficheros.escribir(self.key, formato.tabla_a_bytes(df))

    def get(self, limite: int | None = None) -> pd.DataFrame:
        return formato.proximos_de_bytes(ficheros.leer(self.key), self.key, limite)

    def exists(self) -> bool:
        return ficheros.sello(self.key) is not None


class FolderPredictionHistoryRepository(PredictionHistoryRepository):
    def __init__(self, key: str, root: str | Path = ".", hoy: Callable[[], date] = formato.hoy_madrid):
        self.key = Path(root) / key
        self.hoy = hoy

    def exists(self) -> bool:
        return ficheros.sello(self.key) is not None

    def get(self, desde: date | None = None, hasta: date | None = None) -> pd.DataFrame:
        return formato.historial_de_bytes(ficheros.leer(self.key), desde, hasta)

    def save(self, predictions: Sequence[MatchPrediction]) -> None:
        df = formato.historial_con_1x2(self.get(), predictions, self.hoy())
        ficheros.escribir(self.key, formato.historial_a_bytes(df))

    def save_goals(self, predictions: Sequence[GoalsPrediction]) -> None:
        df = formato.historial_con_goles(self.get(), predictions, self.hoy())
        if df is not None:
            ficheros.escribir(self.key, formato.historial_a_bytes(df))


class FolderStateRepository(StateRepository):
    def __init__(self, key: str, root: str | Path = "."):
        self.key = Path(root) / key

    def read(self, name: str) -> str | None:
        return formato.texto_de_bytes(ficheros.leer(self.key / name))

    def write(self, name: str, text: str) -> None:
        ficheros.escribir(self.key / name, formato.texto_a_bytes(text))

    def stamp(self, name: str):
        return ficheros.sello(self.key / name)


class FolderModelRepository(ModelRepository):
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
