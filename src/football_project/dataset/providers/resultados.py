"""Cadena fija de proveedores de resultados: football-data.org y, si
falla o devuelve vacío, fixturedownload. Sin configuración: el orden es el
de la lista."""
import logging

import pandas as pd

log = logging.getLogger(__name__)


class ResultadosLaLigaProvider:
    """Prueba cada proveedor en orden hasta que uno devuelve resultados.

    Salta al siguiente tanto si el proveedor lanza una excepción como si
    devuelve una tabla vacía. Vacío en todos: devuelve vacío.
    """

    def __init__(self, proveedores):
        self._proveedores = list(proveedores)

    def resultados(self) -> pd.DataFrame:
        error = None
        vacio = None
        for proveedor in self._proveedores:
            try:
                df = proveedor.resultados()
            except Exception as exc:  # un proveedor caído no frena a la cadena
                log.warning(
                    "Proveedor de resultados %s falló: %s",
                    type(proveedor).__name__, exc,
                )
                error = exc
                continue
            if not df.empty:
                return df
            log.info("Proveedor de resultados %s devolvió vacío", type(proveedor).__name__)
            vacio = df
        if vacio is not None:
            return vacio
        raise error if error is not None else RuntimeError("Sin proveedores de resultados")
