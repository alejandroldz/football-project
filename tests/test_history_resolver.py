import pandas as pd

from football_project.api.history import resolver, resumen


def _fila(fecha, local="athletic bilbao", visitante="real madrid"):
    return {
        "fecha": fecha, "local": local, "visitante": visitante,
        "probabilidad_local": 0.3, "probabilidad_empate": 0.3, "probabilidad_visitante": 0.4,
        "prediction": "A",
    }


def _partidos(*filas):
    return pd.DataFrame(
        filas,
        columns=["fecha_partido", "equipo_local", "equipo_visitante",
                 "resultado_final", "goles_local", "goles_visitante"],
    )


def test_fila_antigua_de_partido_cambiado_de_fecha_no_queda_pendiente():
    historial = pd.DataFrame([_fila("2026-12-06"), _fila("2026-12-07")])
    partidos = _partidos(("2026-12-07", "athletic bilbao", "real madrid", "D", 1, 1))
    df = resolver(historial, partidos)
    assert resumen(df) == {"total": 1, "resueltos": 1, "pendientes": 0}
    assert df.loc[0, "fecha"] == "2026-12-07"


def test_partidos_distintos_no_se_descartan():
    historial = pd.DataFrame([_fila("2026-12-06"), _fila("2026-12-06", "sevilla", "malaga")])
    df = resolver(historial, _partidos())
    assert resumen(df) == {"total": 2, "resueltos": 0, "pendientes": 2}
