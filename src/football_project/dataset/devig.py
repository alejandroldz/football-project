"""Conversión de cuotas 1X2 a probabilidades sin margen de la casa."""

import math


def _implicitas(cuotas):
    return [1 / cuota for cuota in cuotas]


def _biseccion(funcion, bajo, alto, iteraciones=80):
    for _ in range(iteraciones):
        medio = (bajo + alto) / 2
        if funcion(medio) > 0:
            bajo = medio
        else:
            alto = medio
    return (bajo + alto) / 2


def proporcional(cuotas):
    """Reparte el margen de forma proporcional a la probabilidad implícita."""
    probabilidades = _implicitas(cuotas)
    total = sum(probabilidades)
    return [probabilidad / total for probabilidad in probabilidades]


def aditivo(cuotas):
    """Resta a cada resultado la misma parte del margen."""
    probabilidades = _implicitas(cuotas)
    margen = (sum(probabilidades) - 1) / len(probabilidades)
    return [probabilidad - margen for probabilidad in probabilidades]


def power(cuotas):
    """Aplica un exponente hasta que las probabilidades sumen 1."""
    probabilidades = _implicitas(cuotas)
    exponente = _biseccion(
        lambda k: sum(probabilidad**k for probabilidad in probabilidades) - 1,
        1e-6,
        10,
    )
    return [probabilidad**exponente for probabilidad in probabilidades]


def shin(cuotas):
    """Modelo de Shin, que asume una parte de apostadores con información."""
    probabilidades = _implicitas(cuotas)
    total = sum(probabilidades)

    def ajustadas(z):
        return [
            (math.sqrt(z * z + 4 * (1 - z) * probabilidad * probabilidad / total) - z)
            / (2 * (1 - z))
            for probabilidad in probabilidades
        ]

    z = _biseccion(lambda z: sum(ajustadas(z)) - 1, 0.0, 0.5)
    return ajustadas(z)


METODOS = {
    "proporcional": proporcional,
    "aditivo": aditivo,
    "power": power,
    "shin": shin,
}


def probabilidades(cuota_local, cuota_empate, cuota_visitante, metodo="proporcional"):
    """Devuelve (local, empate, visitante) sin margen, o (None, None, None) sin cuotas."""
    cuotas = (cuota_local, cuota_empate, cuota_visitante)
    if not all(cuota is not None and float(cuota) > 1 for cuota in cuotas):
        return (None, None, None)

    funcion = METODOS.get(metodo)
    if funcion is None:
        raise ValueError(f"Método de devig desconocido: {metodo}")

    return tuple(funcion([float(cuota) for cuota in cuotas]))
