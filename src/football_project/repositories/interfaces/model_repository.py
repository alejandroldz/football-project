from typing import Any, Protocol


class ModelRepository(Protocol):
    """Lee y guarda un modelo entrenado junto a su manifiesto."""

    def save(self, model: Any, manifest: dict) -> None:
        """Guarda el modelo y su manifiesto."""
        ...

    def load(self) -> tuple[Any, dict]:
        """Devuelve (modelo, manifiesto). Lanza FileNotFoundError si no existen."""
        ...

    def exists(self) -> bool:
        """Indica si hay un modelo guardado."""
        ...

    def stamp(self) -> tuple:
        """Huella del modelo guardado; cambia cuando se reentrena."""
        ...
