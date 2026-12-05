import logging

import pandas as pd

from football_project.dataset.descargar_laliga import combinar
from football_project.dataset.esquema import CONSERVAR_MARCADOR, SOBRESCRIBIR_MARCADOR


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
    df, cambios = combinar(existente, nuevos, marcador=CONSERVAR_MARCADOR)
    assert cambios is True
    assert len(df) == 2
    assert not df.duplicated(["fecha_partido", "equipo_local", "equipo_visitante"]).any()


def test_rellena_solo_valores_vacios():
    existente = pd.DataFrame([_base(goles_esperados_local=None)])
    nuevos = pd.DataFrame([_base()])
    df, cambios = combinar(existente, nuevos, marcador=CONSERVAR_MARCADOR)
    assert cambios is True
    fila = df.iloc[0]
    assert fila["goles_esperados_local"] == 0.9  # rellenado
    assert fila["goles_esperados_visitante"] == 1.1  # ya estaba, no cambia


def test_marcador_distinto_se_conserva_por_defecto(caplog):
    existente = pd.DataFrame([_base()])
    nuevos = pd.DataFrame([_base(goles_local=3, goles_visitante=0)])
    with caplog.at_level(logging.WARNING):
        df, cambios = combinar(existente, nuevos, marcador=CONSERVAR_MARCADOR)
    assert (df.iloc[0]["goles_local"], df.iloc[0]["goles_visitante"]) == (1, 2)
    assert cambios is False
    assert "Marcador distinto" in caplog.text


def test_marcador_distinto_se_corrige_con_sobrescribir(caplog):
    existente = pd.DataFrame([_base()])
    nuevos = pd.DataFrame([_base(goles_local=3, goles_visitante=0)])
    with caplog.at_level(logging.INFO):
        df, cambios = combinar(existente, nuevos, marcador=SOBRESCRIBIR_MARCADOR)
    fila = df.iloc[0]
    assert (fila["goles_local"], fila["goles_visitante"]) == (3, 0)
    assert fila["resultado_final"] == "H"  # recalculado del nuevo marcador
    assert cambios is True
    assert "Marcador corregido" in caplog.text


def test_sobrescribir_actualiza_descanso_si_la_fuente_lo_trae():
    existente = pd.DataFrame([_base(
        goles_local=0, goles_visitante=0, resultado_final="D",
        goles_local_descanso=0, goles_visitante_descanso=0, resultado_descanso="D",
    )])
    nuevos = pd.DataFrame([_base(
        goles_local=2, goles_visitante=1,
        goles_local_descanso=1, goles_visitante_descanso=0,
    )])
    df, cambios = combinar(existente, nuevos, marcador=SOBRESCRIBIR_MARCADOR)
    fila = df.iloc[0]
    assert fila["resultado_final"] == "H"
    assert (fila["goles_local_descanso"], fila["goles_visitante_descanso"]) == (1, 0)
    assert fila["resultado_descanso"] == "H"


def test_sobrescribir_sin_descanso_en_la_fuente_lo_conserva():
    existente = pd.DataFrame([_base(
        goles_local_descanso=1, goles_visitante_descanso=1, resultado_descanso="D",
    )])
    nuevos = pd.DataFrame([_base(goles_local=3, goles_visitante=0)])
    df, cambios = combinar(existente, nuevos, marcador=SOBRESCRIBIR_MARCADOR)
    fila = df.iloc[0]
    assert fila["resultado_final"] == "H"
    assert (fila["goles_local_descanso"], fila["goles_visitante_descanso"]) == (1, 1)


def test_marcador_vacio_se_rellena():
    existente = pd.DataFrame([_base(goles_local=None, goles_visitante=None)])
    nuevos = pd.DataFrame([_base()])
    df, cambios = combinar(existente, nuevos, marcador=CONSERVAR_MARCADOR)
    assert (df.iloc[0]["goles_local"], df.iloc[0]["goles_visitante"]) == (1, 2)
    assert cambios is True


def test_sin_cambios():
    existente = pd.DataFrame([_base()])
    df, cambios = combinar(existente, existente, marcador=CONSERVAR_MARCADOR)
    assert cambios is False
    assert len(df) == 1


def test_partido_aplazado_es_el_mismo_partido():
    existente = pd.DataFrame([_base()])
    movido = pd.DataFrame([_base(fecha_partido=pd.Timestamp("2026-12-20"))])
    df, cambios = combinar(existente, movido, marcador=SOBRESCRIBIR_MARCADOR)
    assert cambios is True and len(df) == 1
    assert df.iloc[0]["fecha_partido"] == pd.Timestamp("2026-12-20")
    # La ligera también corrige la fecha: el calendario de la fuente manda, el marcador no.
    df, cambios = combinar(existente, movido, marcador=CONSERVAR_MARCADOR)
    assert cambios is True and len(df) == 1
    assert df.iloc[0]["fecha_partido"] == pd.Timestamp("2026-12-20")


def test_la_hora_aplazada_se_corrige_con_cualquier_politica_y_el_marcador_se_conserva():
    existente = pd.DataFrame([_base(hora_inicio="18:30", goles_local=1, goles_visitante=0)])
    fuente = pd.DataFrame([_base(hora_inicio="21:00", goles_local=3, goles_visitante=3)])
    for politica in (CONSERVAR_MARCADOR, SOBRESCRIBIR_MARCADOR):
        df, cambios = combinar(existente, fuente, marcador=politica)
        assert cambios is True and df.iloc[0]["hora_inicio"] == "21:00"
    df, _ = combinar(existente, fuente, marcador=CONSERVAR_MARCADOR)
    assert (df.iloc[0]["goles_local"], df.iloc[0]["goles_visitante"]) == (1, 0)


def test_hora_de_football_data_co_uk_pasa_de_hora_uk_a_hora_de_madrid():
    from football_project.dataset.esquema import hora_uk_a_madrid

    fechas = pd.Series(pd.to_datetime(["2025-05-11", "2025-01-12", "2025-03-30", "2025-01-12"]))
    horas = pd.Series(["15:15", "20:00", "15:00", None], dtype="string")
    # Madrid va siempre una hora por delante de UK, también el día del cambio de hora.
    assert hora_uk_a_madrid(fechas, horas).tolist()[:3] == ["16:15", "21:00", "16:00"]
    assert pd.isna(hora_uk_a_madrid(fechas, horas).iloc[3])
