import sys
from types import SimpleNamespace
from pathlib import Path

from football_project.next_matches.main import argumentos, main


def test_argumentos_defaults(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["next-matches"])
    ns = argumentos()
    assert ns.limite is None


def test_argumentos_with_limite(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["next-matches", "-n", "5"])
    ns = argumentos()
    assert ns.limite == 5


def test_main_monkeypatched(monkeypatch, tmp_path):
    called = {}

    def fake_generar(self, limite=None, despues_de=None):
        called["generar"] = True
        called["limite"] = limite
        called["despues_de"] = despues_de
        return tmp_path / "next_matches.csv"

    monkeypatch.setattr(
        "football_project.next_matches.main.create_next_matches_provider",
        lambda: object(),
    )
    monkeypatch.setattr(
        "football_project.next_matches.main.create_datos",
        lambda: SimpleNamespace(
            raw=object(), proximos=object(),
            features=SimpleNamespace(get_all=lambda: (_ for _ in ()).throw(FileNotFoundError())),
        ),
    )
    monkeypatch.setattr(
        "football_project.next_matches.main.create_odds_provider",
        lambda: object(),
    )

    class FakeGenerator:
        def __init__(self, proveedor, repositorio, historico=None, proveedor_cuotas=None):
            pass

        def generar(self, limite=None, despues_de=None):
            return fake_generar(self, limite, despues_de)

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
