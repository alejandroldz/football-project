"""Construye repositorios sobre carpetas locales para los tests."""
import hashlib
import io
from pathlib import Path

from football_project.repositories.base.next_matches_repository import (
    BaseNextMatchesRepository,
)
from football_project.repositories.base.prediction_history_repository import (
    BasePredictionHistoryRepository,
)
from football_project.repositories.base.match_repository import BaseMatchRepository
from football_project.repositories.base.model_repository import (
    BaseModelRepository,
)
from football_project.repositories.base.state_repository import (
    BaseStateRepository,
)
from football_project.repositories.stores.local import LocalStore


def match_repo(path):
    path = Path(path)
    return BaseMatchRepository(LocalStore(path.parent), path.name)


def next_repo(folder):
    return BaseNextMatchesRepository(LocalStore(folder), "next_matches.csv")


def history_repo(folder, **kwargs):
    return BasePredictionHistoryRepository(LocalStore(folder), "predictions.csv", **kwargs)


def model_repo(folder, prefix="m"):
    return BaseModelRepository(LocalStore(folder), prefix)


def datos_modelos(folder, historial=None):
    """Datos mínimos con modelos 1x2 en `folder` y `folder/sin_cuotas`."""
    from types import SimpleNamespace

    prefijos = {"1x2": ".", "1x2/sin_cuotas": "sin_cuotas"}
    return SimpleNamespace(modelos=lambda modelo: model_repo(folder, prefijos[modelo]), historial=historial)


def state_repo(folder):
    return BaseStateRepository(LocalStore(folder), ".")


class FakeR2:
    """R2 de mentira: ETag por contenido y escritura condicional (IfMatch/IfNoneMatch)."""

    def __init__(self):
        self.objects = {}

    def head(self, key):
        if key not in self.objects:
            return None
        return {"ETag": hashlib.md5(self.objects[key]).hexdigest()}

    def get(self, key, etag):
        info = self.head(key)
        if info is None or info["ETag"] != etag:
            raise RuntimeError("PreconditionFailed")
        return io.BytesIO(self.objects[key])

    def put(self, key, body, info, **options):
        actual = self.head(key)
        if info is None and actual is not None:
            raise RuntimeError("PreconditionFailed: IfNoneMatch")
        if info is not None and (actual is None or actual["ETag"] != info["ETag"]):
            raise RuntimeError("PreconditionFailed: IfMatch")
        self.objects[key] = bytes(body)


class FakeRespuesta:
    """Respuesta HTTP de mentira."""

    def __init__(self, datos=None, texto=""):
        self._datos = datos
        self.text = texto

    def raise_for_status(self):
        pass

    def json(self):
        return self._datos


class FakeSesion:
    """Sesión HTTP de mentira: devuelve siempre la misma respuesta y guarda las llamadas."""

    def __init__(self, respuesta):
        self.respuesta = respuesta
        self.llamadas = []

    def get(self, url, **opciones):
        self.llamadas.append((url, opciones))
        return self.respuesta


def reloj(fecha):
    """Reloj fijo en UTC."""
    import pandas as pd

    return lambda: pd.Timestamp(fecha, tz="UTC")


def proveedores(**partes):
    """Proveedores de mentira: lo que no se indica no se usa."""
    from football_project.composicion import Proveedores

    base = dict(partidos=None, resultados=None, proximos=None, cuotas=None,
                reloj=reloj("2026-12-05 12:00"), anio_inicio=2014)
    return Proveedores(**{**base, **partes})
