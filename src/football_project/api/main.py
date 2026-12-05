"""Punto de entrada de la API. Aquí se compone: qué datos y qué modelo de lenguaje usa."""

import requests
import uvicorn

from football_project.api.app import create_app
from football_project.composicion import ahora_utc, crear_calendario
from football_project.genai.client import LLMClient
from football_project.repositories.factory import create_datos


def crear():
    return create_app(create_datos(), LLMClient(), crear_calendario(requests.Session(), ahora_utc))


def main() -> None:
    uvicorn.run("football_project.api.main:crear", factory=True, host="0.0.0.0", port=8000)


if __name__ == "__main__":
    main()
