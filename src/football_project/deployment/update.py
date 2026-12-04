"""Actualiza la copia de trabajo preparada por el servicio."""
import json
import logging
from uuid import uuid4

from football_project.cache_config import CACHE_VERSION_PATH
from football_project.pipeline import update


def main():
    logging.basicConfig(level=logging.INFO)
    update()
    CACHE_VERSION_PATH.write_text(json.dumps({"version": uuid4().hex}), encoding="utf-8")


if __name__ == "__main__":
    main()
