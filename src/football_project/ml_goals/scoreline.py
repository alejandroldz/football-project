"""Del par de goles esperados a la distribución de marcadores y sus mercados."""
import numpy as np
from scipy.stats import poisson

MAX_GOLES = 10
LINEAS_TOTAL = (0.5, 1.5, 2.5, 3.5, 4.5)
LINEAS_EQUIPO = (0.5, 1.5, 2.5)


def matriz(goles_local, goles_visitante):
    """Matriz [n, MAX_GOLES+1, MAX_GOLES+1] con P(local=i, visitante=j) (Poisson independientes)."""
    lh = np.asarray(goles_local, float).reshape(-1, 1, 1)
    la = np.asarray(goles_visitante, float).reshape(-1, 1, 1)
    i = np.arange(MAX_GOLES + 1).reshape(1, -1, 1)
    j = np.arange(MAX_GOLES + 1).reshape(1, 1, -1)
    m = poisson.pmf(i, lh) * poisson.pmf(j, la)
    return m / m.sum(axis=(1, 2), keepdims=True)


def mercados(m):
    """Probabilidades de los mercados de goles a partir de la matriz de marcadores."""
    i = np.arange(m.shape[1]).reshape(-1, 1)
    j = np.arange(m.shape[2]).reshape(1, -1)
    p = lambda mask: (m * mask).sum(axis=(1, 2))
    return {
        "ambos_marcan": p((i > 0) & (j > 0)),
        "total_mas": {l: p(i + j > l) for l in LINEAS_TOTAL},
        "local_mas": {l: p(i > l) for l in LINEAS_EQUIPO},
        "visitante_mas": {l: p(j > l) for l in LINEAS_EQUIPO},
        "local_gana": p(i > j),
        "empate": p(i == j),
        "visitante_gana": p(i < j),
    }
