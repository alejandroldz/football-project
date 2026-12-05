"""Actualiza la copia de trabajo preparada por el servicio.

Decide el modo: completo (descarga football-data y reentrena) cuando el modelo
tiene 7 días o más, o si FORCE_FULL=true; ligero (solo resultados y
predicciones al día) el resto de días.
"""
import json
import logging
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

from football_project.cache_config import CACHE_VERSION_PATH
from football_project.pipeline import update

DIAS_REENTRENO = int(os.getenv("DIAS_REENTRENO", "7"))


def toca_completo(model_dir: Path = Path("models"), ahora: datetime | None = None) -> bool:
    """True si el modelo 1X2 tiene DIAS_REENTRENO días o más (su versión es la
    fecha de entrenamiento). Sin manifest legible, toca completo."""
    try:
        manifest = json.loads((model_dir / "manifest.json").read_text(encoding="utf-8"))
        entrenado = datetime.strptime(manifest["version"], "%Y.%m.%d.%H%M%S%f")
        entrenado = entrenado.replace(tzinfo=timezone.utc)
    except Exception:
        return True
    ahora = ahora or datetime.now(timezone.utc)
    return ahora - entrenado >= timedelta(days=DIAS_REENTRENO)


def main():
    logging.basicConfig(level=logging.INFO)
    completo = os.getenv("FORCE_FULL", "").lower() == "true" or toca_completo()
    logging.getLogger(__name__).info(
        "Actualización %s", "completa" if completo else "ligera"
    )
    update(completo=completo)
    CACHE_VERSION_PATH.write_text(json.dumps({"version": uuid4().hex}), encoding="utf-8")


if __name__ == "__main__":
    main()
