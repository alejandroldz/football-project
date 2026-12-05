import logging

import pandas as pd

from football_project.dataset.descargar_laliga import combinar


def _base(**kwargs):
    fila = {
        "fecha_partido": pd.Timestamp("2026-11-29"),
        "equipo_local": "celta",
        "equipo_visitante": "villarreal",
        "goles_local": 1,
        "goles_visitante": 2,
        "resultado_final": "A",
        "goles_esperados_local": 0.9,
        "goles_esperados_visitante": 1.1,
        "temporada": "2026/2027",
    }
    fila.update(kwargs)
    return fila


def test_añade_partido_nuevo():
    existente = pd.DataFrame([_base()])
    nuevos = pd.DataFrame([_base(), _base(fecha_partido=pd.Timestamp("2026-12-02"), equipo_local="betis")])
    df, cambios = combinar(existente, nuevos)
    assert cambios is True
    assert len(df) == 2
    assert not df.duplicated(["fecha_partido", "equipo_local", "equipo_visitante"]).any()


def test_rellena_solo_valores_vacios():
    existente = pd.DataFrame([_base(goles_esperados_local=None)])
    nuevos = pd.DataFrame([_base()])
    df, cambios = combinar(existente, nuevos)
    assert cambios is True
    fila = df.iloc[0]
    assert fila["goles_esperados_local"] == 0.9  # rellenado
    assert fila["goles_esperados_visitante"] == 1.1  # ya estaba, no cambia


def test_marcador_distinto_se_conserva_por_defecto(caplog):
    existente = pd.DataFrame([_base()])
    nuevos = pd.DataFrame([_base(goles_local=3, goles_visitante=0)])
    with caplog.at_level(logging.WARNING):
        df, cambios = combinar(existente, nuevos)
    assert (df.iloc[0]["goles_local"], df.iloc[0]["goles_visitante"]) == (1, 2)
    assert cambios is False
    assert "Marcador distinto" in caplog.text


def test_marcador_distinto_se_corrige_con_sobrescribir(caplog):
    existente = pd.DataFrame([_base()])
    nuevos = pd.DataFrame([_base(goles_local=3, goles_visitante=0)])
    with caplog.at_level(logging.INFO):
        df, cambios = combinar(existente, nuevos, sobrescribir_marcador=True)
    assert (df.iloc[0]["goles_local"], df.iloc[0]["goles_visitante"]) == (3, 0)
    assert cambios is True
    assert "Marcador corregido" in caplog.text


def test_marcador_vacio_se_rellena():
    existente = pd.DataFrame([_base(goles_local=None, goles_visitante=None)])
    nuevos = pd.DataFrame([_base()])
    df, cambios = combinar(existente, nuevos)
    assert (df.iloc[0]["goles_local"], df.iloc[0]["goles_visitante"]) == (1, 2)
    assert cambios is True


def test_sin_cambios():
    existente = pd.DataFrame([_base()])
    df, cambios = combinar(existente, existente)
    assert cambios is False
    assert len(df) == 1
