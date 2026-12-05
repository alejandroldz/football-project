"""Cadena fija de proveedores de resultados: fixturedownload y, si falla,
football-data.org. Sin configuración: el orden es el de la lista."""
import logging

import pandas as pd

log = logging.getLogger(__name__)


class ResultadosLaLigaProvider:
    """Prueba cada proveedor en orden hasta que uno devuelve resultados."""

    def __init__(self, proveedores):
        self._proveedores = list(proveedores)

    def resultados(self) -> pd.DataFrame:
        error = None
        for proveedor in self._proveedores:
            try:
                return proveedor.resultados()
            except Exception as exc:  # un proveedor caído no frena a la cadena
                log.warning(
                    "Proveedor de resultados %s falló: %s",
                    type(proveedor).__name__, exc,
                )
                error = exc
        raise error if error is not None else RuntimeError("Sin proveedores de resultados")
