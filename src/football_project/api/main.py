"""Punto de entrada de la API. Aquí se compone: qué datos y qué modelo de lenguaje usa."""

import uvicorn

from football_project.api.app import create_app
from football_project.genai.client import LLMClient
from football_project.repositories.factory import create_datos


def crear():
    return create_app(create_datos(), LLMClient())


def main() -> None:
    uvicorn.run("football_project.api.main:crear", factory=True, host="0.0.0.0", port=8000, reload=True)


if __name__ == "__main__":
    main()
