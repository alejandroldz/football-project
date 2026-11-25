import pytest

from football_project.dataset.devig import METODOS, probabilidades


@pytest.mark.parametrize("metodo", METODOS)
def test_devig_suma_uno(metodo):
    resultado = probabilidades(2.10, 3.40, 3.60, metodo)
    assert sum(resultado) == pytest.approx(1.0)
    assert all(0 < probabilidad < 1 for probabilidad in resultado)


def test_devig_sin_cuotas():
    assert probabilidades(None, 3.40, 3.60) == (None, None, None)
    assert probabilidades(2.10, float("nan"), 3.60) == (None, None, None)


def test_devig_metodo_desconocido():
    with pytest.raises(ValueError, match="desconocido"):
        probabilidades(2.10, 3.40, 3.60, "inventado")
