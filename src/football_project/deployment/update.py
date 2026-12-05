"""Actualiza la copia de trabajo preparada por el servicio.

Decide el modo: completo (descarga football-data y reentrena) cada
DIAS_REENTRENO días desde la última completa, o si FORCE_FULL=true;
ligero (solo resultados y predicciones al día) el resto de días.
"""
import logging
import os
from datetime import datetime, timedelta, timezone

import requests
from dotenv import load_dotenv

from football_project.composicion import ahora_utc, crear_proveedores
from football_project.pipeline import update
from football_project.repositories.factory import create_datos
from football_project.repositories.modelos import MODELO_1X2

load_dotenv()

ULTIMA_COMPLETA = "ultima_completa.txt"


def _dias_reentreno() -> int:
    return int(os.getenv("DIAS_REENTRENO", "7"))


def _fecha_ultima_completa(estado) -> datetime | None:
    try:
        return datetime.fromisoformat(estado.read(ULTIMA_COMPLETA).strip())
    except Exception:
        return None


def _fecha_manifest(modelo) -> datetime | None:
    try:
        manifest = modelo.load_manifest()
        entrenado = datetime.strptime(manifest["version"], "%Y.%m.%d.%H%M%S%f")
        return entrenado.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def toca_completo(estado, modelo, ahora: datetime | None = None) -> bool:
    """True si la última actualización completa tiene DIAS_REENTRENO días o
    más. Sin registro de completa, se usa la fecha del modelo; si tampoco hay
    manifest legible, toca completo."""
    ahora = ahora or datetime.now(timezone.utc)
    referencia = _fecha_ultima_completa(estado) or _fecha_manifest(modelo)
    if referencia is None:
        return True
    return ahora - referencia >= timedelta(days=_dias_reentreno())


def main():
    logging.basicConfig(level=logging.INFO)
    datos = create_datos()
    # El servicio decide el modo una vez y lo pasa por UPDATE_COMPLETO;
    # a mano (sin la variable) se decide aquí como siempre.
    modo = os.getenv("UPDATE_COMPLETO")
    if modo is not None:
        completo = modo.lower() == "true"
    else:
        completo = os.getenv("FORCE_FULL", "").lower() == "true" or toca_completo(datos.estado, datos.modelos(MODELO_1X2))
    logging.getLogger(__name__).info(
        "Actualización %s", "completa" if completo else "ligera"
    )
    proveedores = crear_proveedores(datos, completo, os.environ, requests.Session(), ahora_utc)
    update(completo, datos, proveedores)
    if completo:
        datos.estado.write(ULTIMA_COMPLETA, datetime.now(timezone.utc).isoformat())


if __name__ == "__main__":
    main()
