"""Del par de goles esperados a la distribución de marcadores y sus mercados."""
import numpy as np
from scipy.stats import poisson

MAX_GOLES = 10  # tamaño mínimo de la matriz
MASA_TRUNCADA_MAX = 1e-6
TOP_MARCADORES = 3
LINEAS_TOTAL = (0.5, 1.5, 2.5, 3.5, 4.5)
LINEAS_EQUIPO = (0.5, 1.5, 2.5)


def goles_esperados(estimadores, X):
    """Media de los estimadores de un equipo (mínimo > 0 para la Poisson)."""
    return np.clip(np.mean([m.predict(X) for m in estimadores], axis=0), 1e-3, None)


def matriz(goles_local, goles_visitante):
    """Matriz [n, MAX_GOLES+1, MAX_GOLES+1] con P(local=i, visitante=j) (Poisson independientes)."""
    lh = np.asarray(goles_local, float).reshape(-1, 1, 1)
    la = np.asarray(goles_visitante, float).reshape(-1, 1, 1)
    # El tamaño crece con el máximo esperado para que la masa truncada sea despreciable.
    mayor = float(max(lh.max(), la.max()))
    k = max(MAX_GOLES, int(np.ceil(mayor + 6 * np.sqrt(mayor) + 10)))
    i = np.arange(k + 1).reshape(1, -1, 1)
    j = np.arange(k + 1).reshape(1, 1, -1)
    m = poisson.pmf(i, lh) * poisson.pmf(j, la)
    masa = m.sum(axis=(1, 2), keepdims=True)
    if (1 - masa).max() > MASA_TRUNCADA_MAX:
        raise ValueError("La matriz de marcadores pierde demasiada masa")
    return m / masa


def mercados(m):
    """Probabilidades de los mercados de goles a partir de la matriz de marcadores."""
    i = np.arange(m.shape[1]).reshape(-1, 1)
    j = np.arange(m.shape[2]).reshape(1, -1)
    p = lambda mask: (m * mask).sum(axis=(1, 2))
    return {
        "total_mas": {l: p(i + j > l) for l in LINEAS_TOTAL},
        "local_mas": {l: p(i > l) for l in LINEAS_EQUIPO},
        "visitante_mas": {l: p(j > l) for l in LINEAS_EQUIPO},
        "local_gana": p(i > j),
        "empate": p(i == j),
        "visitante_gana": p(i < j),
    }


def marcadores_probables(m, n=TOP_MARCADORES):
    """Los n marcadores más probables de la primera matriz, como {"1-0": prob}."""
    orden = np.argsort(m[0], axis=None)[::-1][:n]
    return {f"{i}-{j}": float(m[0, i, j]) for i, j in zip(*np.unravel_index(orden, m[0].shape))}
