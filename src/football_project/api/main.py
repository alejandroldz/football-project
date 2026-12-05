"""Punto de entrada de la API. Aquí se compone: qué datos y qué modelo de lenguaje usa."""

import os
from threading import Lock

import requests
import uvicorn

from football_project.api.app import create_app
from football_project.composicion import ahora_utc, crear_calendario
from football_project.genai.client import LLMClient
from football_project.repositories.factory import create_datos, create_medio
from football_project.repositories.implementations.r2.cliente import R2Client
from football_project.repositories.snapshot import ACTIVE_PREFIX_FILE


def _datos_publicados(estado):
    lock = Lock()
    anterior = None
    datos = None

    def cargar():
        nonlocal anterior, datos
        with lock:
            prefix = estado.read(ACTIVE_PREFIX_FILE) or ""
            if prefix != anterior:
                datos = (
                    create_datos("r2", client=R2Client(prefix=prefix))
                    if prefix else create_datos("csv", root=os.environ["SNAPSHOT_SEED_DIR"])
                )
                datos.version_publicada = prefix or "seed"
                anterior = prefix
            return datos

    return cargar


def crear():
    directorio = os.getenv("SNAPSHOT_STATE_DIR")
    cargar = _datos_publicados(create_medio("csv", root=directorio).estado(".")) if directorio else None
    datos = cargar() if cargar else create_datos()
    app = create_app(datos, LLMClient(), crear_calendario(requests.Session(), ahora_utc))
    app.state.cargar_datos = cargar
    return app


def main() -> None:
    uvicorn.run("football_project.api.main:crear", factory=True, host="0.0.0.0", port=8000)


if __name__ == "__main__":
    main()
