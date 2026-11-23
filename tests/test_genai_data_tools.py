import pandas as pd

from football_project.genai.tools.data_tools import DataTools


class FakeRepo:
    def __init__(self, df: pd.DataFrame):
        self._df = df

    def get_all(self) -> pd.DataFrame:
        return self._df.copy()


def _sample_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "temporada": ["2024/2025", "2024/2025", "2024/2025", "2023/2024"],
            "fecha_partido": pd.to_datetime(
                ["2024-08-01", "2024-08-02", "2024-08-03", "2023-08-01"]
            ),
            "equipo_local": ["Real Madrid", "Barcelona", "Real Madrid", "Barcelona"],
            "equipo_visitante": ["Barcelona", "Real Madrid", "Atletico", "Real Madrid"],
            "goles_local": [2, 1, 3, 0],
            "goles_visitante": [1, 2, 0, 0],
            "resultado_final": ["H", "A", "H", "D"],
        }
    )


def test_get_dataset_info():
    repo = FakeRepo(_sample_df())
    info = DataTools(repo).get_dataset_info()
    assert info["rows"] == 4
    assert "equipo_local" in info["columns"]
    assert "equipo_visitante" in info["columns"]
    assert len(info["sample"]) == 3
    assert "dtypes" in info


def test_query_matches_no_filters():
    repo = FakeRepo(_sample_df())
    res = DataTools(repo).query_matches()
    assert res["rows"] == 4
    assert len(res["data"]) == 4


def test_query_matches_filter_local():
    repo = FakeRepo(_sample_df())
    res = DataTools(repo).query_matches(equipo_local="Real Madrid")
    assert res["rows"] == 2


def test_query_matches_filter_visitante():
    repo = FakeRepo(_sample_df())
    res = DataTools(repo).query_matches(equipo_visitante="Barcelona")
    assert res["rows"] == 1


def test_query_matches_filter_temporada():
    repo = FakeRepo(_sample_df())
    res = DataTools(repo).query_matches(temporada="2023/2024")
    assert res["rows"] == 1


def test_query_matches_filter_resultado():
    repo = FakeRepo(_sample_df())
    res = DataTools(repo).query_matches(resultado="H")
    assert res["rows"] == 2


def test_query_matches_columns_validation_invalid():
    repo = FakeRepo(_sample_df())
    with __import__("pytest").raises(ValueError, match="no permitidas"):
        DataTools(repo).query_matches(columns=["columna_inexistente"])


def test_query_matches_sort_by():
    repo = FakeRepo(_sample_df())
    res = DataTools(repo).query_matches(sort_by="goles_local", ascending=False)
    assert res["data"][0]["goles_local"] == 3


def test_query_matches_limit():
    repo = FakeRepo(_sample_df())
    res = DataTools(repo).query_matches(limit=2)
    assert res["limit"] == 2
    assert len(res["data"]) == 2


def test_query_matches_aggregate():
    repo = FakeRepo(_sample_df())
    res = DataTools(repo).query_matches(
        aggregate={"group_by": ["equipo_local"], "metrics": ["goles_local:sum"]}
    )
    assert res["rows"] >= 1
    assert len(res["data"]) >= 1


def test_query_matches_aggregate_no_group_by():
    repo = FakeRepo(_sample_df())
    with __import__("pytest").raises(ValueError, match="group_by"):
        DataTools(repo).query_matches(aggregate={"metrics": ["goles_local:sum"]})


def test_get_team_stats_all():
    repo = FakeRepo(_sample_df())
    stats = DataTools(repo).get_team_stats("Real Madrid")
    assert stats["team"] == "Real Madrid"
    assert stats["matches"] == 4
    assert stats["wins"] + stats["draws"] + stats["losses"] == 4


def test_get_team_stats_last_n():
    repo = FakeRepo(_sample_df())
    stats = DataTools(repo).get_team_stats("Real Madrid", last_n=2)
    assert stats["matches"] == 2


def test_get_team_stats_empty():
    repo = FakeRepo(_sample_df())
    stats = DataTools(repo).get_team_stats("Equipo Inexistente")
    assert stats["matches"] == 0
    assert stats["wins"] == 0
    assert stats["avg_goals_for"] == 0.0


def test_compare_teams():
    repo = FakeRepo(_sample_df())
    cmp_ = DataTools(repo).compare_teams("Real Madrid", "Barcelona")
    assert "team1" in cmp_ and "team2" in cmp_
    assert cmp_["team1"]["team"] == "Real Madrid"
    assert cmp_["team2"]["team"] == "Barcelona"


def test_get_head_to_head():
    repo = FakeRepo(_sample_df())
    h2h = DataTools(repo).get_head_to_head("Real Madrid", "Barcelona", limit=3)
    assert h2h["matches"] <= 3


def test_get_team_matches():
    repo = FakeRepo(_sample_df())
    tm = DataTools(repo).get_team_matches("Real Madrid", limit=2)
    assert tm["matches"] <= 2


def test_module_level_wrappers():
    repo = FakeRepo(_sample_df())
    from football_project.genai.tools.data_tools import (
        get_dataset_info,
        query_matches,
        get_team_stats,
        compare_teams,
        get_head_to_head,
        get_team_matches,
    )

    assert get_dataset_info(repo)["rows"] == 4
    assert query_matches(repo, equipo_local="Real Madrid")["rows"] == 2
    assert get_team_stats(repo, "Real Madrid")["team"] == "Real Madrid"
    assert "team1" in compare_teams(repo, "A", "B")
    assert get_head_to_head(repo, "A", "B")["matches"] >= 0
    assert get_team_matches(repo, "A")["matches"] >= 0


def test_data_tools_with_dataframe_directly():
    df = _sample_df()
    tools = DataTools(df)
    assert tools.get_dataset_info()["rows"] == 4


def test_data_tools_invalid_repo_type():
    with __import__("pytest").raises(TypeError, match="Se esperaba"):
        DataTools("no es repositorio").get_dataset_info()

