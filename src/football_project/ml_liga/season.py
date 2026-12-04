"""Montecarlo de lo que queda de liga. Solo numpy: no conoce modelos ni datos."""
import numpy as np

PLAZAS_CHAMPIONS = 4
PLAZAS_EUROPA = 6  # 5.º y 6.º
PLAZAS_DESCENSO = 3
BLOQUE = 5_000  # simulaciones por bloque: la RAM no crece con n


def simular(tabla, partidos, n=100_000, semilla=None, bloque=BLOQUE):
    """Simula `n` veces los partidos pendientes y devuelve estadísticas por equipo.

    tabla: {equipo: (puntos, goles_favor, goles_contra)} actuales.
    partidos: lista de (local, visitante, goles_esperados_local, goles_esperados_visitante).
    Desempate: puntos, diferencia de goles, goles a favor, azar (no modela el
    enfrentamiento directo).
    """
    equipos = list(tabla)
    t = len(equipos)
    indice = {e: i for i, e in enumerate(equipos)}
    p = len(partidos)
    en_casa = np.zeros((p, t), np.float32)
    fuera = np.zeros((p, t), np.float32)
    for k, (local, visitante, _, _) in enumerate(partidos):
        en_casa[k, indice[local]] = 1
        fuera[k, indice[visitante]] = 1
    lam_local = np.array([x[2] for x in partidos], float)
    lam_visitante = np.array([x[3] for x in partidos], float)
    base = np.array([tabla[e] for e in equipos], np.float64)  # t x 3

    rng = np.random.default_rng(semilla)
    posiciones = np.zeros((t, t), np.int64)  # [equipo, posición-1]
    puntos_total = np.zeros(t)
    hechas = 0
    while hechas < n:
        b = min(bloque, n - hechas)
        gl = rng.poisson(lam_local, size=(b, p)).astype(np.float32)
        gv = rng.poisson(lam_visitante, size=(b, p)).astype(np.float32)
        empate = gl == gv
        pts = (3 * (gl > gv) + empate).astype(np.float32) @ en_casa
        pts += (3 * (gv > gl) + empate).astype(np.float32) @ fuera
        gf = gl @ en_casa + gv @ fuera
        gc = gv @ en_casa + gl @ fuera
        pts = pts + base[:, 0]
        gf = gf + base[:, 1]
        gc = gc + base[:, 2]
        clave = pts * 1e7 + (gf - gc + 1000) * 1e4 + gf + rng.random((b, t))
        orden = np.argsort(-clave, axis=1)
        puesto = np.empty_like(orden)
        np.put_along_axis(puesto, orden, np.arange(t)[None, :].repeat(b, 0), axis=1)
        for i in range(t):
            posiciones[i] += np.bincount(puesto[:, i], minlength=t)
        puntos_total += pts.sum(axis=0)
        hechas += b

    prob = posiciones / n
    filas = [
        {
            "equipo": e,
            "puntos_actuales": int(base[i, 0]),
            "puntos_medios": float(puntos_total[i] / n),
            "posicion_media": float((prob[i] * np.arange(1, t + 1)).sum()),
            "titulo": float(prob[i, 0]),
            "champions": float(prob[i, :PLAZAS_CHAMPIONS].sum()),
            "europa": float(prob[i, PLAZAS_CHAMPIONS:PLAZAS_EUROPA].sum()),
            "descenso": float(prob[i, t - PLAZAS_DESCENSO:].sum()),
            "posiciones": [float(x) for x in prob[i]],
        }
        for i, e in enumerate(equipos)
    ]
    return sorted(filas, key=lambda f: f["posicion_media"])
