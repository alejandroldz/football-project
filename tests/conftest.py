"""Entorno fijo para las pruebas.

Las pruebas no deben depender del `.env` de cada máquina (por ejemplo, si el
desarrollador cambia de proveedor de cuotas).
"""

import os

import pytest

ENTORNO_FIJO = {
    "ODDS_PROVIDER": "football_data",
}

os.environ.update(ENTORNO_FIJO)


@pytest.fixture(autouse=True)
def _entorno_de_pruebas(monkeypatch):
    for nombre, valor in ENTORNO_FIJO.items():
        monkeypatch.setenv(nombre, valor)
