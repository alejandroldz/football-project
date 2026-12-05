"""Radar de equipo cuando faltan datos de xG, tiros o Elo.

Un equipo sin datos en un eje no debe mostrar un 0 inventado: el eje se
omite. Y ese equipo no debe contaminar las cotas de normalización del resto.
"""

import numpy as np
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
            "goles_esperados_local",
            "goles_esperados_visitante",
            "tiros_a_puerta_local",
            "tiros_a_puerta_visitante",
            "elo_local_pre",
            "elo_visitante_pre",
        ],
    )
    df["temporada"] = "2026/2027"
    return analytics.prepare(df)


# "sin-datos" juega tres partidos, todos sin xG, tiros ni Elo.
FILAS_BASE = [
    ("2026-08-01", "equipo-a", "equipo-b", 2, 1, 1.5, 0.8, 5, 3, 1600.0, 1500.0),
    ("2026-08-02", "equipo-c", "sin-datos", 1, 0, np.nan, np.nan, np.nan, np.nan, 1550.0, np.nan),
    ("2026-08-08", "equipo-b", "equipo-c", 0, 0, 0.9, 1.3, 2, 6, 1510.0, 1560.0),
    ("2026-08-09", "sin-datos", "equipo-a", 1, 1, np.nan, np.nan, np.nan, np.nan, np.nan, 1590.0),
    ("2026-08-15", "equipo-a", "equipo-c", 3, 1, 2.0, 1.0, 7, 4, 1610.0, 1540.0),
    ("2026-08-16", "equipo-b", "sin-datos", 2, 2, np.nan, np.nan, np.nan, np.nan, 1510.0, np.nan),
]

FILAS_SIN_EL_CUARTO = [
    ("2026-08-01", "equipo-a", "equipo-b", 2, 1, 1.5, 0.8, 5, 3, 1600.0, 1500.0),
    ("2026-08-08", "equipo-b", "equipo-c", 0, 0, 0.9, 1.3, 2, 6, 1510.0, 1560.0),
    ("2026-08-15", "equipo-a", "equipo-c", 3, 1, 2.0, 1.0, 7, 4, 1610.0, 1540.0),
]


def test_equipo_sin_datos_omite_los_ejes_que_no_tiene():
    df = _df_liga(FILAS_BASE)
    radar = analytics.team_profile(df, "sin-datos", "2026/2027")["radar"]
    assert radar["etiquetas"] == ["Ataque", "Defensa"]
    assert len(radar["equipo"]) == len(radar["liga"]) == len(radar["etiquetas"])
    for valor in radar["equipo"] + radar["liga"]:
        assert valor is not None and not pd.isna(valor)


def test_equipo_sin_datos_no_cambia_el_radar_del_resto():
    con_cuarto = _df_liga(FILAS_BASE)
    sin_cuarto = _df_liga(FILAS_SIN_EL_CUARTO)
    radar_con = analytics.team_profile(con_cuarto, "equipo-b", "2026/2027")["radar"]
    radar_sin = analytics.team_profile(sin_cuarto, "equipo-b", "2026/2027")["radar"]
    assert radar_con["etiquetas"] == radar_sin["etiquetas"]
    # Ataque y Defensa cambian porque el cuarto equipo sí jugó y marcó goles.
    # Los ejes de los que no tiene datos (xG, xGA, Tiros, Elo) deben quedar igual.
    for etiqueta in ("xG", "xGA", "Tiros a puerta", "Elo"):
        indice = radar_con["etiquetas"].index(etiqueta)
        assert radar_con["equipo"][indice] == radar_sin["equipo"][indice]
        assert radar_con["liga"][indice] == radar_sin["liga"][indice]


def test_equipo_con_datos_conserva_los_seis_ejes():
    df = _df_liga(FILAS_BASE)
    radar = analytics.team_profile(df, "equipo-a", "2026/2027")["radar"]
    assert radar["etiquetas"] == [
        "Ataque",
        "Defensa",
        "xG",
        "xGA",
        "Tiros a puerta",
        "Elo",
    ]
