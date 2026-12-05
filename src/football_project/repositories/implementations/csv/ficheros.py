"""Leer, escribir y sellar un archivo de la carpeta. Funciones sueltas de los repositorios de carpeta."""
import os
import tempfile
from pathlib import Path


def leer(ruta: Path) -> bytes | None:
    return ruta.read_bytes() if ruta.is_file() else None


def escribir(ruta: Path, data: bytes) -> None:
    """Escritura atómica: cada versión es un archivo nuevo, así el sello cambia siempre."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporal = tempfile.mkstemp(dir=ruta.parent, prefix=".escribiendo-")
    try:
        with os.fdopen(descriptor, "wb") as file:
            file.write(data)
        os.chmod(temporal, 0o644)  # mkstemp lo crea 0600
        os.replace(temporal, ruta)
    except BaseException:
        Path(temporal).unlink(missing_ok=True)
        raise


def sello(ruta: Path):
    if not ruta.is_file():
        return None
    stat = ruta.stat()
    return stat.st_mtime_ns, stat.st_size, stat.st_ino
