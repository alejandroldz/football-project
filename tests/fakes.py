"""Construye repositorios sobre carpetas locales para los tests."""
import hashlib
import io
from pathlib import Path

from botocore.exceptions import ClientError

from football_project.repositories.implementations.csv import (
    CsvMatchRepository,
    CsvModelRepository,
    CsvNextMatchesRepository,
    CsvPredictionHistoryRepository,
    CsvStateRepository,
)


def match_repo(path):
    path = Path(path)
    return CsvMatchRepository(path.name, path.parent)


def next_repo(folder):
    return CsvNextMatchesRepository("next_matches.csv", folder)


def history_repo(folder, **kwargs):
    return CsvPredictionHistoryRepository("predictions.csv", folder, **kwargs)


def model_repo(folder, prefix="m"):
    return CsvModelRepository(prefix, folder)


def datos_modelos(folder, historial=None):
    """Datos mínimos con modelos 1x2 en `folder` y `folder/sin_cuotas`."""
    from types import SimpleNamespace

    prefijos = {"1x2": ".", "1x2/sin_cuotas": "sin_cuotas"}
    return SimpleNamespace(modelo=lambda modelo: model_repo(folder, prefijos[modelo]), historial=historial)


def state_repo(folder):
    return CsvStateRepository(".", folder)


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
            raise self._conflicto("GetObject")
        return io.BytesIO(self.objects[key])

    def put(self, key, body, info, **options):
        actual = self.head(key)
        if info != actual:
            raise self._conflicto("PutObject")
        self.objects[key] = bytes(body)

    @staticmethod
    def _conflicto(operacion):
        return ClientError(
            {"Error": {"Code": "PreconditionFailed"}, "ResponseMetadata": {"HTTPStatusCode": 412}},
            operacion,
        )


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


def app_de_prueba(datos=None, llm=None):
    """La API con datos en memoria; los tests cambian lo que necesiten con dependency_overrides."""
    from football_project.api.app import create_app
    from football_project.genai.client import LLMClient
    from tests.memoria import datos_en_memoria

    return create_app(datos or datos_en_memoria(), llm or LLMClient())
