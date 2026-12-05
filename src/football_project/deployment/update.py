"""Actualiza la copia de trabajo preparada por el servicio.

Decide el modo: completo (descarga football-data y reentrena) cada
DIAS_REENTRENO días desde la última completa, o si FORCE_FULL=true;
ligero (solo pasa al historial los partidos jugados) el resto de días.
"""
import json
import logging
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv

from football_project.cache_config import CACHE_VERSION_PATH
from football_project.pipeline import update

load_dotenv()

ULTIMA_COMPLETA = Path("data/ultima_completa.txt")


def _dias_reentreno() -> int:
    return int(os.getenv("DIAS_REENTRENO", "7"))


def _fecha_ultima_completa(root: Path) -> datetime | None:
    try:
        return datetime.fromisoformat((root / "data" / "ultima_completa.txt").read_text().strip())
    except Exception:
        return None


def _fecha_manifest(model_dir: Path) -> datetime | None:
    try:
        manifest = json.loads((model_dir / "manifest.json").read_text(encoding="utf-8"))
        entrenado = datetime.strptime(manifest["version"], "%Y.%m.%d.%H%M%S%f")
        return entrenado.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def toca_completo(root: Path = Path("."), ahora: datetime | None = None) -> bool:
    """True si la última actualización completa tiene DIAS_REENTRENO días o
    más. Sin registro de completa, se usa la fecha del modelo; si tampoco hay
    manifest legible, toca completo. root es la copia de trabajo (data/ y
    models/ cuelgan de ella)."""
    ahora = ahora or datetime.now(timezone.utc)
    referencia = _fecha_ultima_completa(root) or _fecha_manifest(root / "models")
    if referencia is None:
        return True
    return ahora - referencia >= timedelta(days=_dias_reentreno())


def main():
    logging.basicConfig(level=logging.INFO)
    # El servicio decide el modo una vez y lo pasa por UPDATE_COMPLETO;
    # a mano (sin la variable) se decide aquí como siempre.
    modo = os.getenv("UPDATE_COMPLETO")
    if modo is not None:
        completo = modo.lower() == "true"
    else:
        completo = os.getenv("FORCE_FULL", "").lower() == "true" or toca_completo()
    logging.getLogger(__name__).info(
        "Actualización %s", "completa" if completo else "ligera"
    )
    update(completo=completo)
    if completo:
        ULTIMA_COMPLETA.write_text(datetime.now(timezone.utc).isoformat())
    CACHE_VERSION_PATH.write_text(json.dumps({"version": uuid4().hex}), encoding="utf-8")


if __name__ == "__main__":
    main()
