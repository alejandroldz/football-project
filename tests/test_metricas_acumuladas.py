import math

import numpy as np
import pandas as pd
import pytest

from football_project.dataset.scripts.metricas_acumuladas import (
    ambos_marcan,
    actualizar_equipo,
    calcular_metricas,
    con_roja,
    empatando_descanso,
    ganando_descanso,
    media,
    media_diferencia,
    nuevo_estado,
    porteria_cero,
    proporcionar,
    proporcionar_mas_goles,
    ratio,
    registro_equipo,
    sin_marcar,
    sin_perder,
    sumar_puntos,
    contar_resultado,
    valor,
    iniciar_temporada,
    metricas_equipo,
    metricas_comparacion,
    metricas_h2h,
)


def test_valor_na_returns_nan():
    assert math.isnan(valor(pd.NA))
    assert math.isnan(valor(np.nan))
    assert math.isnan(valor(None))


def test_valor_number_returns_float():
    assert valor(3) == 3.0
    assert valor(2.5) == 2.5


def test_media_empty_returns_nan():
    partidos = [{"gf": np.nan}, {"gf": np.nan}]
    assert math.isnan(media(partidos, "gf"))


def test_media_calculates_mean():
    partidos = [{"gf": 2}, {"gf": 4}, {"gf": 6}]
    assert media(partidos, "gf") == 4.0


def test_media_skips_na():
    partidos = [{"gf": 2}, {"gf": np.nan}, {"gf": 4}]
    assert media(partidos, "gf") == 3.0


def test_proporcion_no_valid_returns_nan():
    partidos = [{"gc": np.nan}]
    assert math.isnan(proporcionar(partidos, ["gc"], porteria_cero))


def test_proporcion_calculates_ratio():
    partidos = [
        {"gc": 0},
        {"gc": 1},
        {"gc": 0},
    ]
    assert proporcionar(partidos, ["gc"], porteria_cero) == 2 / 3


def test_ratio_denominator_zero_returns_nan():
    partidos = [{"gf": 1, "gc": 0}]
    assert math.isnan(ratio(partidos, "gf", "gc"))


def test_ratio_calculates():
    partidos = [{"gf": 3, "gc": 1}, {"gf": 1, "gc": 2}]
    assert ratio(partidos, "gf", "gc") == 4 / 3


def test_media_diferencia_empty_returns_nan():
    assert math.isnan(media_diferencia([], "a", "b"))


def test_media_diferencia_calculates():
    partidos = [{"a": 3, "b": 1}, {"a": 4, "b": 2}]
    assert media_diferencia(partidos, "a", "b") == 2.0


def test_sumar_puntos_empty_returns_nan():
    assert math.isnan(sumar_puntos([]))


def test_sumar_puntos_calculates():
    partidos = [{"puntos": 3}, {"puntos": 1}, {"puntos": 0}]
    assert sumar_puntos(partidos) == 4


def test_contar_resultado_empty_returns_nan():
    assert math.isnan(contar_resultado([], "V"))


def test_contar_resultado_counts():
    partidos = [
        {"resultado": "V"},
        {"resultado": "E"},
        {"resultado": "V"},
    ]
    assert contar_resultado(partidos, "V") == 2


def test_porteria_cero_true():
    assert porteria_cero({"gc": 0}) is True


def test_porteria_cero_false():
    assert porteria_cero({"gc": 1}) is False


def test_sin_marcar_true():
    assert sin_marcar({"gf": 0}) is True


def test_sin_marcar_false():
    assert sin_marcar({"gf": 1}) is False


def test_ambos_marcar_true():
    assert ambos_marcan({"gf": 1, "gc": 1}) is True


def test_ambos_marcar_false():
    assert ambos_marcan({"gf": 0, "gc": 1}) is False


def test_sin_perder_true():
    assert sin_perder({"gf": 1, "gc": 1}) is True
    assert sin_perder({"gf": 2, "gc": 1}) is True


def test_sin_perder_false():
    assert sin_perder({"gf": 0, "gc": 1}) is False


def test_con_roja_true():
    assert con_roja({"rojas": 1}) is True


def test_con_roja_false():
    assert con_roja({"rojas": 0}) is False


def test_ganando_descanso_true():
    assert ganando_descanso({"htgf": 2, "htgc": 1}) is True


def test_ganando_descanso_false():
    assert ganando_descanso({"htgf": 1, "htgc": 2}) is False


def test_empatando_descanso_true():
    assert empatando_descanso({"htgf": 1, "htgc": 1}) is True


def test_empatando_descanso_false():
    assert empatando_descanso({"htgf": 1, "htgc": 0}) is False


def test_proporcionar_mas_goles_empty_returns_nan():
    assert math.isnan(proporcionar_mas_goles([], 2.5))


def test_proporcionar_mas_goles_calculates():
    partidos = [
        {"gf": 2, "gc": 1},
        {"gf": 1, "gc": 1},
        {"gf": 0, "gc": 0},
    ]
    assert proporcionar_mas_goles(partidos, 2.5) == 1 / 3


def test_nuevo_estado_structure():
    estado = nuevo_estado()
    assert "historial" in estado
    assert "casa" in estado
    assert "fuera" in estado
    assert "temporada" in estado
    assert estado["racha_tipo"] is None
    assert estado["racha_longitud"] == 0


def test_iniciar_temporada_new_teams():
    estados = {}
    iniciar_temporada(estados, {"A", "B"}, 2024)
    assert "A" in estados
    assert "B" in estados
    assert estados["A"]["ultima_temporada"] == 2024
    assert estados["A"]["temporada"] == []


def test_iniciar_temporada_resets_form():
    estados = {
        "A": nuevo_estado(),
    }
    estados["A"]["ultima_temporada"] = 2022
    estados["A"]["historial"].append({"fecha": pd.Timestamp("2023-01-01")})
    iniciar_temporada(estados, {"A"}, 2024)
    assert len(estados["A"]["historial"]) == 0
    assert estados["A"]["racha_tipo"] is None


def test_registro_equipo_local_win():
    partido = {
        "fecha_partido": pd.Timestamp("2024-08-01"),
        "goles_local": 2,
        "goles_visitante": 1,
        "goles_local_descanso": 1,
        "goles_visitante_descanso": 0,
        "elo_local_pre": 1500.0,
        "elo_visitante_pre": 1400.0,
    }
    reg = registro_equipo(partido, True)
    assert reg["resultado"] == "V"
    assert reg["puntos"] == 3
    assert reg["gf"] == 2
    assert reg["gc"] == 1
    assert reg["es_local"] is True


def test_registro_equipo_visitor_loss():
    partido = {
        "fecha_partido": pd.Timestamp("2024-08-01"),
        "goles_local": 2,
        "goles_visitante": 1,
        "goles_local_descanso": 1,
        "goles_visitante_descanso": 0,
        "elo_local_pre": 1500.0,
        "elo_visitante_pre": 1400.0,
    }
    reg = registro_equipo(partido, False)
    assert reg["resultado"] == "D"
    assert reg["puntos"] == 0
    assert reg["es_local"] is False


def test_registro_equipo_draw():
    partido = {
        "fecha_partido": pd.Timestamp("2024-08-01"),
        "goles_local": 1,
        "goles_visitante": 1,
        "goles_local_descanso": 0,
        "goles_visitante_descanso": 0,
        "elo_local_pre": 1500.0,
        "elo_visitante_pre": 1400.0,
    }
    reg = registro_equipo(partido, True)
    assert reg["resultado"] == "E"
    assert reg["puntos"] == 1


def test_metricas_equipo_empty_historial():
    estado = nuevo_estado()
    fecha = pd.Timestamp("2024-08-01")
    m = metricas_equipo(estado, fecha)
    assert m["partidos_previos_5"] == 0
    assert m["partidos_temporada"] == 0
    assert m["racha_tipo"] is None
    assert math.isnan(m["dias_desde_ultimo_partido_liga"])


def test_metricas_equipo_with_historial():
    estado = nuevo_estado()
    for i in range(5):
        estado["historial"].append(
            {
                "fecha": pd.Timestamp(f"2024-08-{i+1:02d}"),
                "es_local": i % 2 == 0,
                "gf": 1,
                "gc": 0,
                "resultado": "V",
                "puntos": 3,
                "elo_rival": 1500.0,
                "xgf": 1.0,
                "xga": 0.5,
                "tiros_favor": 10,
                "tiros_contra": 5,
                "puerta_favor": 4,
                "puerta_contra": 2,
                "faltas": 10,
                "amarillas": 2,
                "rojas": 0,
                "corners_favor": 5,
                "corners_contra": 3,
                "htgf": 1,
                "htgc": 0,
            }
        )
    estado["temporada"] = list(estado["historial"])
    estado["casa"] = list(estado["historial"])
    estado["fuera"] = list(estado["historial"])
    estado["ultima_fecha"] = pd.Timestamp("2024-08-01")
    estado["racha_tipo"] = "V"
    estado["racha_longitud"] = 5
    fecha = pd.Timestamp("2024-08-10")
    m = metricas_equipo(estado, fecha)
    assert m["partidos_previos_5"] == 5
    assert m["victorias_5"] == 5
    assert m["puntos_5"] == 15
    assert m["dias_desde_ultimo_partido_liga"] == 9
    assert m["racha_longitud"] == 5


def test_metricas_comparacion_basic():
    local = {"puntos_5": 10, "goles_favor_media_5": 2.0, "xg_favor_media_5": 1.5}
    visitante = {"puntos_5": 5, "goles_favor_media_5": 1.0, "xg_favor_media_5": 1.0}
    partido = {"elo_local_pre": 1600.0, "elo_visitante_pre": 1500.0}
    m = metricas_comparacion(local, visitante, partido)
    assert m["diferencia_puntos_5_pre"] == 5
    assert m["diferencia_goles_favor_media_5_pre"] == 1.0
    assert m["elo_diferencia_ajustada_pre"] == 165.0


def test_metricas_comparacion_empty_dicts():
    m = metricas_comparacion({}, {}, {"elo_local_pre": 1500.0, "elo_visitante_pre": 1500.0})
    assert math.isnan(m["diferencia_puntos_5_pre"])
    assert m["elo_diferencia_ajustada_pre"] == 65.0


def test_metricas_h2h_empty():
    fecha = pd.Timestamp("2024-08-10")
    m = metricas_h2h([], "A", fecha)
    assert m["h2h_partidos_previos_3_pre"] == 0
    assert math.isnan(m["h2h_puntos_equipo_local_3_pre"])
    assert math.isnan(m["h2h_goles_totales_media_3_pre"])
    assert math.isnan(m["h2h_dias_desde_ultimo_pre"])


def test_metricas_h2h_with_history():
    fecha = pd.Timestamp("2024-08-10")
    historial = [
        {
            "fecha": pd.Timestamp("2024-01-01"),
            "local": "A",
            "visitante": "B",
            "goles_totales": 3,
            "puntos_local": 3,
            "puntos_visitante": 0,
        },
        {
            "fecha": pd.Timestamp("2024-02-01"),
            "local": "B",
            "visitante": "A",
            "goles_totales": 2,
            "puntos_local": 0,
            "puntos_visitante": 3,
        },
    ]
    m = metricas_h2h(historial, "A", fecha)
    assert m["h2h_partidos_previos_3_pre"] == 2
    assert m["h2h_puntos_equipo_local_3_pre"] == 6
    assert m["h2h_goles_totales_media_3_pre"] == 2.5


def test_actualizar_equipo():
    estado = nuevo_estado()
    reg = {"es_local": True, "resultado": "V", "fecha": pd.Timestamp("2024-08-01")}
    actualizar_equipo(estado, reg)
    assert len(estado["historial"]) == 1
    assert len(estado["casa"]) == 1
    assert len(estado["fuera"]) == 0
    assert estado["temporada"] == [reg]
    assert estado["ultima_fecha"] == pd.Timestamp("2024-08-01")
    assert estado["racha_tipo"] == "V"
    assert estado["racha_longitud"] == 1


def test_actualizar_equipo_continues_racha():
    estado = nuevo_estado()
    estado["racha_tipo"] = "V"
    estado["racha_longitud"] = 3
    reg = {"es_local": False, "resultado": "V", "fecha": pd.Timestamp("2024-08-01")}
    actualizar_equipo(estado, reg)
    assert estado["racha_longitud"] == 4


def test_actualizar_equipo_breaks_racha():
    estado = nuevo_estado()
    estado["racha_tipo"] = "V"
    estado["racha_longitud"] = 3
    reg = {"es_local": True, "resultado": "D", "fecha": pd.Timestamp("2024-08-01")}
    actualizar_equipo(estado, reg)
    assert estado["racha_tipo"] == "D"
    assert estado["racha_longitud"] == 1


def test_calcular_metricas_basic():
    df = pd.DataFrame(
        {
            "temporada": ["2024/2025"] * 4,
            "fecha_partido": pd.to_datetime(
                ["2024-08-01", "2024-08-02", "2024-08-02", "2024-08-03"]
            ),
            "equipo_local": ["A", "B", "C", "A"],
            "equipo_visitante": ["B", "A", "A", "C"],
            "goles_local": [2, 1, 0, 1],
            "goles_visitante": [1, 1, 0, 0],
            "goles_local_descanso": [1, 0, 0, 0],
            "goles_visitante_descanso": [0, 1, 0, 0],
            "resultado_final": ["H", "D", "D", "H"],
            "elo_local_pre": [1500.0, 1500.0, 1500.0, 1500.0],
            "elo_visitante_pre": [1500.0, 1500.0, 1500.0, 1500.0],
            "goles_esperados_local": [1.5, 1.0, 0.5, 1.0],
            "goles_esperados_visitante": [0.8, 1.2, 0.3, 0.9],
            "tiros_local": [10, 8, 5, 7],
            "tiros_visitante": [6, 9, 4, 6],
            "tiros_a_puerta_local": [4, 3, 2, 3],
            "tiros_a_puerta_visitante": [2, 4, 1, 3],
            "faltas_cometidas_local": [12, 10, 8, 11],
            "faltas_cometidas_visitante": [10, 12, 9, 10],
            "corners_local": [5, 4, 3, 4],
            "corners_visitante": [3, 5, 2, 4],
            "tarjetas_amarillas_local": [2, 1, 0, 1],
            "tarjetas_amarillas_visitante": [1, 2, 1, 2],
            "tarjetas_rojas_local": [0, 0, 0, 0],
            "tarjetas_rojas_visitante": [0, 0, 0, 0],
        }
    )
    result = calcular_metricas(df)
    assert len(result) == 4
    assert "elo_local_pre" in result.columns
    assert "elo_visitante_pre" in result.columns
    assert "partidos_previos_5_local_pre" in result.columns

