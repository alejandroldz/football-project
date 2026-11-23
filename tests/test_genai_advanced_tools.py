import pandas as pd

from football_project.genai.tools.advanced_tools import AdvancedTools


class FakeRepo:
    def __init__(self, df: pd.DataFrame):
        self._df = df

    def get_all(self) -> pd.DataFrame:
        return self._df.copy()


def _sample_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "temporada": ["2024/2025"] * 6,
            "fecha_partido": pd.to_datetime(
                ["2024-08-01", "2024-08-02", "2024-08-03", "2024-08-04", "2024-08-05", "2024-08-06"]
            ),
            "equipo_local": ["Real Madrid", "Barcelona", "Real Madrid", "Atletico", "Barcelona", "Real Madrid"],
            "equipo_visitante": ["Barcelona", "Real Madrid", "Atletico", "Barcelona", "Atletico", "Barcelona"],
            "goles_local": [2, 1, 3, 0, 2, 1],
            "goles_visitante": [1, 2, 0, 1, 2, 1],
            "resultado_final": ["H", "A", "H", "D", "D", "D"],
            "goles_esperados_local": [1.2, 0.8, 1.5, 0.6, 1.1, 0.9],
            "goles_esperados_visitante": [0.9, 1.3, 0.7, 1.0, 1.0, 1.1],
            "tiros_local": [15, 10, 18, 8, 12, 14],
            "tiros_visitante": [8, 14, 6, 11, 13, 12],
            "tiros_a_puerta_local": [5, 4, 7, 2, 5, 6],
            "tiros_a_puerta_visitante": [3, 6, 2, 5, 6, 5],
            "corners_local": [6, 5, 7, 3, 6, 5],
            "corners_visitante": [4, 6, 3, 5, 6, 4],
            "faltas_cometidas_local": [10, 12, 9, 14, 11, 10],
            "faltas_cometidas_visitante": [11, 9, 13, 10, 12, 11],
            "tarjetas_amarillas_local": [2, 1, 3, 0, 2, 1],
            "tarjetas_amarillas_visitante": [1, 2, 1, 3, 2, 2],
            "tarjetas_rojas_local": [0, 0, 1, 0, 0, 0],
            "tarjetas_rojas_visitante": [0, 1, 0, 0, 1, 0],
        }
    )


def test_get_clasificacion():
    repo = FakeRepo(_sample_df())
    res = AdvancedTools(repo).get_clasificacion("2024/2025")
    assert res["temporada"] == "2024/2025"
    equipos = {e["equipo"] for e in res["data"]}
    assert {"Real Madrid", "Barcelona", "Atletico"} <= equipos
    rm = [e for e in res["data"] if e["equipo"] == "Real Madrid"][0]
    assert rm["jugados"] == 4
    assert rm["puntos"] == 10  # 3 victorias, 1 empate


def test_get_clasificacion_casa_y_fuera():
    repo = FakeRepo(_sample_df())
    casa = AdvancedTools(repo).get_clasificacion_casa("2024/2025")
    fuera = AdvancedTools(repo).get_clasificacion_fuera("2024/2025")
    assert casa["ambito"] == "casa"
    assert fuera["ambito"] == "fuera"


def test_get_team_stats_extended():
    repo = FakeRepo(_sample_df())
    res = AdvancedTools(repo).get_team_stats_extended("Real Madrid", last_n=3)
    assert res["team"] == "Real Madrid"
    assert res["matches"] == 3
    assert res["goals_for"] >= 0
    assert "xg_for" in res
    assert "shots_for" in res
    assert "cards_for" in res
    assert "corners_for" in res


def test_get_formulario():
    repo = FakeRepo(_sample_df())
    res = AdvancedTools(repo).get_formulario("Real Madrid", last_n=3)
    assert res["team"] == "Real Madrid"
    assert res["partidos"] <= 3
    assert res["victorias"] + res["empates"] + res["derrotas"] == res["partidos"]


def test_get_head_to_head():
    repo = FakeRepo(_sample_df())
    res = AdvancedTools(repo).get_head_to_head("Real Madrid", "Barcelona", limit=5)
    assert "matches" in res
    assert isinstance(res["data"], list)


def test_get_over_under_stats():
    repo = FakeRepo(_sample_df())
    res = AdvancedTools(repo).get_over_under_stats(linea=2.5)
    assert res["linea"] == 2.5
    assert res["partidos"] == 6
    assert 0.0 <= res["pct_over"] <= 1.0
    assert 0.0 <= res["pct_under"] <= 1.0


def test_get_ambos_marcan_stats():
    repo = FakeRepo(_sample_df())
    res = AdvancedTools(repo).get_ambos_marcan_stats()
    assert "partidos" in res
    assert "pct_ambos_marcan" in res


def test_get_porteria_cero_stats():
    repo = FakeRepo(_sample_df())
    res = AdvancedTools(repo).get_porteria_cero_stats()
    assert "porteria_cero" in res
    assert "pct_porteria_cero" in res


def test_get_resultado_1x2_distribucion():
    repo = FakeRepo(_sample_df())
    res = AdvancedTools(repo).get_resultado_1x2_distribucion()
    assert res["partidos"] == 6
    assert res["local_gana"] + res["empate"] + res["visitante_gana"] == 6


def test_get_xg_stats():
    repo = FakeRepo(_sample_df())
    res = AdvancedTools(repo).get_xg_stats()
    assert res["partidos"] == 6
    assert res["xg_total"] >= 0


def test_get_tiros_stats():
    repo = FakeRepo(_sample_df())
    res = AdvancedTools(repo).get_tiros_stats()
    assert res["tiros_total"] > 0
    assert 0.0 <= res["precision_tiros"] <= 1.0


def test_get_tarjetas_stats():
    repo = FakeRepo(_sample_df())
    res = AdvancedTools(repo).get_tarjetas_stats()
    assert res["amarillas_total"] >= 0


def test_get_corners_stats():
    repo = FakeRepo(_sample_df())
    res = AdvancedTools(repo).get_corners_stats()
    assert res["corners_total"] > 0


def test_get_resumen_liga():
    repo = FakeRepo(_sample_df())
    res = AdvancedTools(repo).get_resumen_liga()
    assert res["partidos"] == 6
    assert "goles_media_por_partido" in res


def test_get_top_equipos_por_metrica():
    repo = FakeRepo(_sample_df())
    res = AdvancedTools(repo).get_top_equipos_por_metrica(metrica="puntos", top_n=2)
    assert res["top_n"] == 2
    assert len(res["data"]) <= 2


def test_get_peores_equipos_por_metrica():
    repo = FakeRepo(_sample_df())
    res = AdvancedTools(repo).get_peores_equipos_por_metrica(metrica="goles_contra", top_n=2)
    assert res["top_n"] == 2
    assert len(res["data"]) <= 2


def test_compare_teams_extended():
    repo = FakeRepo(_sample_df())
    res = AdvancedTools(repo).compare_teams_extended("Real Madrid", "Barcelona")
    assert "team1" in res and "team2" in res
    assert res["team1"]["team"] == "Real Madrid"
    assert res["team2"]["team"] == "Barcelona"


def test_invalid_metrica():
    repo = FakeRepo(_sample_df())
    res = AdvancedTools(repo).get_top_equipos_por_metrica(metrica="inexistente")
    assert "error" in res
