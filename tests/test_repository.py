from tests.fakes import match_repo


def test_csv_repository_reads_and_finds_match(tmp_path):
    path = tmp_path / "matches.csv"
    path.write_text(
        "equipo_local,equipo_visitante,fecha_partido\nA,B,2024-08-01\n",
        encoding="utf-8",
    )

    repository = match_repo(path)

    match = repository.get_match("A", "B", "2024-08-01")

    assert match["equipo_local"] == "A"
    assert repository.get_all().shape == (1, 3)
