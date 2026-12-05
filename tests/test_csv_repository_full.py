from tests.fakes import match_repo
import pandas as pd
import pytest



def test_csv_repository_file_not_found(tmp_path):
    repo = match_repo(tmp_path / "nonexistent.csv")
    with pytest.raises(FileNotFoundError, match="CSV file not found"):
        repo.get_all()


def test_csv_repository_empty_file_raises(tmp_path):
    path = tmp_path / "empty.csv"
    path.write_text("a,b\n", encoding="utf-8")
    repo = match_repo(path)
    with pytest.raises(FileNotFoundError, match="no data"):
        repo.get_all()


def test_csv_repository_get_match_not_found(tmp_path):
    path = tmp_path / "m.csv"
    path.write_text("equipo_local,equipo_visitante,fecha_partido\nA,B,2024-08-01\n", encoding="utf-8")
    repo = match_repo(path)
    with pytest.raises(Exception, match="No match found"):
        repo.get_match("X", "Y", "2024-08-01")


def test_csv_repository_get_random_match(tmp_path):
    path = tmp_path / "m.csv"
    path.write_text(
        "equipo_local,equipo_visitante,fecha_partido\nA,B,2024-08-01\nC,D,2024-08-02\n",
        encoding="utf-8",
    )
    repo = match_repo(path)
    match = repo.get_random_match()
    assert match["equipo_local"] in {"A", "C"}

