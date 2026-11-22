from football_project.next_matches.providers.football_data import _validar_equipo


def test_validar_equipo_conocido():
    assert _validar_equipo("FC Barcelona") == "barcelona"


def test_validar_equipo_desconocido_devuelve_none():
    assert _validar_equipo("Equipo Inexistente FC") is None