from typing import Protocol


class StateRepository(Protocol):
    """Documentos de texto pequeños del estado de la actualización."""

    def read(self, name: str) -> str | None:
        """Texto del documento, o None si no existe."""
        ...

    def write(self, name: str, text: str) -> None:
        """Crea o reemplaza el documento."""
        ...

    def stamp(self, name: str):
        """Marca que cambia cuando el documento cambia (None si no existe)."""
        ...
