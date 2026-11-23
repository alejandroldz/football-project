import sys
from pathlib import Path

from football_project.next_matches.config import NEXT_DIR
from football_project.next_matches.main import argumentos, main


def test_argumentos_defaults(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["next-matches"])
    ns = argumentos()
    assert ns.limite is None
    assert ns.base_dir == NEXT_DIR


def test_argumentos_with_limite(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["next-matches", "-n", "5"])
    ns = argumentos()
    assert ns.limite == 5


def test_main_monkeypatched(monkeypatch, tmp_path):
    called = {}

    def fake_generar(self, limite=None):
        called["generar"] = True
        called["limite"] = limite
        return tmp_path / "next_matches.csv"

    monkeypatch.setattr(
        "football_project.next_matches.main.create_next_matches_provider",
        lambda: object(),
    )
    monkeypatch.setattr(
        "football_project.next_matches.main.create_next_matches_repository",
        lambda base_dir=None: object(),
    )

    class FakeGenerator:
        def __init__(self, proveedor, repositorio, historico=None):
            pass

        def generar(self, limite=None):
            return fake_generar(self, limite)

    monkeypatch.setattr(
        "football_project.next_matches.main.NextMatchesGenerator", FakeGenerator
    )

    monkeypatch.setattr(sys, "argv", ["next-matches", "-n", "3"])
    try:
        main()
    except SystemExit:
        pass

    assert called.get("generar") is True
    assert called.get("limite") == 3


def test_main_with_base_dir(monkeypatch, tmp_path):
    called = {}

    def fake_generar(self, limite=None):
        called["generar"] = True
        return tmp_path / "next_matches.csv"

    monkeypatch.setattr(
        "football_project.next_matches.main.create_next_matches_provider",
        lambda: object(),
    )
    monkeypatch.setattr(
        "football_project.next_matches.main.create_next_matches_repository",
        lambda base_dir=None: object(),
    )

    class FakeGenerator:
        def __init__(self, proveedor, repositorio, historico=None):
            pass

        def generar(self, limite=None):
            return fake_generar(self, limite)

    monkeypatch.setattr(
        "football_project.next_matches.main.NextMatchesGenerator", FakeGenerator
    )

    monkeypatch.setattr(sys, "argv", ["next-matches", "--base-dir", str(tmp_path)])
    try:
        main()
    except SystemExit:
        pass

    assert called.get("generar") is True

