"""Cadena fija de proveedores: se prueba cada uno en el orden de la lista y
gana el primero que devuelve algo. El orden se decide en la composición."""
import logging

import pandas as pd

log = logging.getLogger(__name__)


class ProveedoresEncadenados:
    """Prueba cada proveedor en orden hasta que uno devuelve filas.

    Salta al siguiente tanto si el proveedor lanza una excepción como si
    devuelve una tabla vacía. Vacío en todos: devuelve vacío. Sirve igual para
    resultados (`resultados()`) y para próximos partidos (`obtener_proximos()`).
    """

    def __init__(self, proveedores):
        self._proveedores = list(proveedores)

    def resultados(self) -> pd.DataFrame:
        return self._primero(lambda p: p.resultados())

    def obtener_proximos(self, limite: int | None = None) -> pd.DataFrame:
        return self._primero(lambda p: p.obtener_proximos(limite))

    def _primero(self, pedir) -> pd.DataFrame:
        error = None
        vacio = None
        for proveedor in self._proveedores:
            try:
                df = pedir(proveedor)
            except Exception as exc:  # un proveedor caído no frena a la cadena
                log.warning("Proveedor %s falló: %s", type(proveedor).__name__, exc)
                error = exc
                continue
            if not df.empty:
                return df
            log.info("Proveedor %s devolvió vacío", type(proveedor).__name__)
            vacio = df
        if vacio is not None:
            return vacio
        raise error if error is not None else RuntimeError("Sin proveedores")
