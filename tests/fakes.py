"""Repositorios en memoria con el mismo contrato que los de CSV y R2."""
from pathlib import Path

import pandas as pd


class MemoryMatchRepository:
    def __init__(self, df=None):
        self.df = df

    def get_all(self):
        if self.df is None:
            raise FileNotFoundError("sin datos")
        return self.df.copy()

    def save(self, df, ruta=None):
        self.df = df.copy()
        return Path("memoria")


class MemoryNextMatchesRepository:
    def __init__(self):
        self.guardado = {}

    def save(self, df, limite=None):
        self.guardado[limite] = df.copy()
        return Path("memoria")

    def get(self, limite=None):
        return self.guardado[limite].copy()

    def exist(self, limite=None):
        return limite in self.guardado


class MemoryStateRepository:
    def __init__(self):
        self.docs = {}

    def read(self, name):
        return self.docs.get(name)

    def write(self, name, text):
        self.docs[name] = text

    def stamp(self, name):
        return self.docs.get(name)
