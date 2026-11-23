"""Punto de entrada para ejecutar la API con uvicorn."""

import uvicorn

from football_project.api.app import create_app


def main() -> None:
    uvicorn.run("football_project.api.app:create_app", factory=True, host="0.0.0.0", port=8000, reload=True)


if __name__ == "__main__":
    main()
