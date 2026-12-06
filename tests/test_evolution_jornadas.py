"""Evolución de la clasificación con la jornada actual a medio jugar.

Las series deben ir indexadas por jornada real y todos los equipos deben
aparecer en todos los pasos: antes cada equipo llevaba su propio índice por
partido jugado y las últimas jornadas solo mostraban a los pocos equipos que
ya habían jugado.
"""

import pandas as pd

from football_project.analitica import analytics


def _df_liga(filas) -> pd.DataFrame:
    df = pd.DataFrame(
        filas,
        columns=[
            "fecha_partido",
            "equipo_local",
            "equipo_visitante",
            "goles_local",
            "goles_visitante",
        ],
    )
    df["temporada"] = "2026/2027"
    return analytics.prepare(df)


# Jornada 3 a medio jugar: solo la han jugado equipo-a y equipo-c.
FILAS = [
    ("2026-08-01", "equipo-a", "equipo-b", 2, 1),
    ("2026-08-02", "equipo-c", "equipo-d", 0, 0),
    ("2026-08-08", "equipo-b", "equipo-c", 1, 0),
    ("2026-08-09", "equipo-d", "equipo-a", 2, 2),
    ("2026-08-15", "equipo-a", "equipo-c", 3, 0),
]


def test_evolucion_todos_los_equipos_en_todas_las_jornadas() -> None:
    ev = analytics.standings_evolution(_df_liga(FILAS), "2026/2027")
    assert ev["jornadas"] == 3
    assert len(ev["series"]) == 4
    for item in ev["series"]:
        assert len(item["posiciones"]) == 3
        assert len(item["puntos"]) == 3
    # En cada jornada las posiciones son una permutación completa 1..4.
    for jornada in range(3):
        assert sorted(item["posiciones"][jornada] for item in ev["series"]) == [1, 2, 3, 4]


def test_evolucion_ultimo_paso_coincide_con_la_tabla() -> None:
    df = _df_liga(FILAS)
    ev = analytics.standings_evolution(df, "2026/2027")
    tabla = analytics.standings(df, "2026/2027")
    esperado = {row["equipo"]: row["posicion"] for row in tabla["tabla"]}
    assert {item["equipo"]: item["posiciones"][-1] for item in ev["series"]} == esperado


def test_evolucion_partido_aplazado_hereda_la_ronda_del_mas_adelantado() -> None:
    # El aplazado d-a se juega tarde: d lleva 1 partido y a lleva 2, así que
    # el partido cuenta como la ronda del más adelantado (jornada 3).
    filas = FILAS[:3] + [("2026-08-15", "equipo-a", "equipo-c", 3, 0)] + [
        ("2026-08-20", "equipo-d", "equipo-a", 1, 1)
    ]
    ev = analytics.standings_evolution(_df_liga(filas), "2026/2027")
    assert ev["jornadas"] == 3
    puntos = {item["equipo"]: item["puntos"] for item in ev["series"]}
    assert puntos["equipo-a"] == [3, 3, 7]
    assert puntos["equipo-d"] == [1, 1, 2]
