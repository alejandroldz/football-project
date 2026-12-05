from typing import Hashable, Protocol


class BlobStore(Protocol):
    """Almacén de objetos por clave. Los repositorios solo conocen esto."""

    def read(self, key: str) -> bytes | None:
        """Bytes del objeto, o None si no existe."""
        ...

    def write(self, key: str, data: bytes) -> None:
        """Crea o reemplaza el objeto."""
        ...

    def stamp(self, key: str) -> Hashable | None:
        """Marca opaca que cambia cuando el objeto cambia (None si no existe)."""
        ...
