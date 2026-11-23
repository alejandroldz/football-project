from football_project.dataset.scripts.equipos import (
    EQUIPOS_CONOCIDOS,
    equipos_desconocidos,
    normalizar_equipo,
    validar_equipo,
)


def test_normalizar_equipo_mapea_alias():
    assert normalizar_equipo("FC Barcelona") == "barcelona"
    assert normalizar_equipo("Deportivo de la Coruña") == "deportivo la coruna"


def test_normalizar_equipo_desconocido_se_conserva():
    assert normalizar_equipo("Equipo Inexistente") == "equipo inexistente"


def test_validar_equipo_conocido():
    nombre, conocido = validar_equipo("Sevilla FC")
    assert nombre == "sevilla"
    assert conocido is True


def test_validar_equipo_desconocido():
    nombre, conocido = validar_equipo("Equipo Nuevo FC")
    assert nombre == "equipo nuevo fc"
    assert conocido is False


def test_equipos_desconocidos():
    resultado = equipos_desconocidos(["FC Barcelona", "Equipo Nuevo FC", "Sevilla FC"])
    assert "Equipo Nuevo FC" in resultado
    assert len(resultado) == 1


def test_equipos_conocidos_incluye_canonicos_y_alias():
    assert "barcelona" in EQUIPOS_CONOCIDOS
    assert "fc barcelona" in EQUIPOS_CONOCIDOS