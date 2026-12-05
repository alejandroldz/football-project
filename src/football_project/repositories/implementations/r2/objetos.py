"""Leer, escribir y sellar un objeto de R2. Funciones sueltas de los repositorios R2."""
from contextlib import closing

from football_project.repositories.implementations.r2.cliente import R2Client


def leer(client: R2Client, key: str) -> bytes | None:
    data, _ = leer_con_info(client, key)
    return data


def leer_con_info(client: R2Client, key: str) -> tuple[bytes | None, dict | None]:
    """Devuelve el contenido junto con los metadatos de esa misma versión."""
    info = client.head(key)
    if info is None:
        return None, None
    with closing(client.get(key, info["ETag"])) as body:
        return body.read(), info


def escribir(client: R2Client, key: str, data: bytes) -> None:
    """Escritura condicional por ETag: si alguien cambió el objeto entretanto, falla."""
    client.put(key, data, client.head(key))


def sello(client: R2Client, key: str):
    info = client.head(key)
    return info["ETag"] if info else None
