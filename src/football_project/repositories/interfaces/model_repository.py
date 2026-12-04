from typing import Any, Protocol


class ModelRepository(Protocol):
    """Lee y guarda un modelo entrenado junto a su manifiesto."""

    def save(self, model: Any, manifest: dict) -> None:
        """Guarda el modelo y su manifiesto."""
        ...

    def load(self) -> tuple[Any, dict]:
        """Devuelve (modelo, manifiesto). Lanza FileNotFoundError si no existen."""
        ...

    def load_manifest(self) -> dict:
        """Lee únicamente el manifiesto."""
        ...

    def model_exists(self) -> bool:
        """Indica si existe el archivo del modelo."""
        ...

    def exists(self) -> bool:
        """Indica si hay un modelo guardado."""
        ...

    def stamp(self) -> tuple:
        """Huella del modelo guardado; cambia cuando se reentrena."""
        ...
