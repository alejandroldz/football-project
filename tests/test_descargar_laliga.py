import pandas as pd
from unittest.mock import patch
import pytest

from football_project.dataset.descargar_laliga import (
    actualizar_resultados,
    descargar_dataset,
    hay_resultados_nuevos,
)


def _canonico(filas):
    """Filas (fecha, local, visitante, gl, gv, res, xgl, xgv, temporada)."""
    return pd.DataFrame(
        [
            {
                "fecha_partido": pd.Timestamp(fecha),
                "equipo_local": local,
                "equipo_visitante": visitante,
                "goles_local": gl,
                "goles_visitante": gv,
                "resultado_final": res,
                "goles_esperados_local": xgl,
                "goles_esperados_visitante": xgv,
                "temporada": temp,
            }
            for fecha, local, visitante, gl, gv, res, xgl, xgv, temp in filas
        ]
    )


class FakeDatasetClient:
    def __init__(self, df):
        self._df = df

    def descargar_dataset(self, anio_inicio, anio_fin):
        return self._df.copy()


def _guardar(df, path):
    df.to_csv(path, index=False, encoding="utf-8-sig")


def test_descargar_dataset_incremental_no_existing():
    df_nuevos = _canonico([
        ("2026-08-01", "a", "b", 2, 1, "H", 1.5, 1.0, "2026/2027"),
        ("2026-08-02", "c", "d", 1, 0, "H", 0.8, 0.5, "2026/2027"),
    ])
    with patch("football_project.dataset.descargar_laliga.DatasetConfig") as mock_config:
        mock_config.INCREMENTAL = False
        mock_config.ANIO_INICIO = 2014
        df, hubo = descargar_dataset(client=FakeDatasetClient(df_nuevos), incremental=False)
    assert hubo is True
    assert len(df) == 2
    assert "fecha_partido" in df.columns  # el provider ya devuelve el esquema canónico


def test_descargar_dataset_empty_raises():
    with pytest.raises(ValueError, match="No se descarg"):
        descargar_dataset(client=FakeDatasetClient(pd.DataFrame()), incremental=False)


def test_descargar_dataset_sin_cambios(tmp_path):
    output_file = tmp_path / "laliga.csv"
    existente = _canonico([("2026-08-01", "a", "b", 2, 1, "H", 1.5, 1.0, "2026/2027")])
    _guardar(existente, output_file)
    with patch("football_project.dataset.descargar_laliga.OUTPUT_FILE", output_file):
        df, hubo = descargar_dataset(client=FakeDatasetClient(existente), incremental=True)
    assert hubo is False
    assert len(df) == 1


def test_descargar_dataset_con_partido_nuevo(tmp_path):
    output_file = tmp_path / "laliga.csv"
    existente = _canonico([("2026-08-01", "a", "b", 2, 1, "H", 1.5, 1.0, "2026/2027")])
    _guardar(existente, output_file)
    nuevos = _canonico([
        ("2026-08-01", "a", "b", 2, 1, "H", 1.5, 1.0, "2026/2027"),
        ("2026-08-02", "c", "d", 1, 0, "H", 0.8, 0.5, "2026/2027"),
    ])
    with patch("football_project.dataset.descargar_laliga.OUTPUT_FILE", output_file):
        df, hubo = descargar_dataset(client=FakeDatasetClient(nuevos), incremental=True)
    assert hubo is True
    assert len(df) == 2


def test_incremental_completa_jornada_parcial_sin_duplicar(tmp_path):
    """Una jornada publicada parcialmente se completa sin duplicar los ya guardados."""
    output = tmp_path / "laliga.csv"
    completa = _canonico([
        ("2026-01-05", "a", "f", 1, 0, "H", 1.0, 0.5, "2026/2027"),
        ("2026-01-05", "b", "g", 1, 0, "H", 1.0, 0.5, "2026/2027"),
        ("2026-01-05", "c", "h", 1, 0, "H", 1.0, 0.5, "2026/2027"),
        ("2026-01-05", "d", "i", 1, 0, "H", 1.0, 0.5, "2026/2027"),
        ("2026-01-05", "e", "j", 1, 0, "H", 1.0, 0.5, "2026/2027"),
    ])
    _guardar(completa.iloc[:3], output)
    with patch("football_project.dataset.descargar_laliga.OUTPUT_FILE", output):
        recuperada, cambios = descargar_dataset(FakeDatasetClient(completa), incremental=True)
        assert cambios is True
        assert len(recuperada) == 5
        assert not recuperada.duplicated(["fecha_partido", "equipo_local", "equipo_visitante"]).any()
        recuperada.to_csv(output, index=False)
        repetida, cambios = descargar_dataset(FakeDatasetClient(completa), incremental=True)
        assert cambios is False
        assert len(repetida) == 5


def test_descargar_dataset_ingiere_partido_publicado_tarde(tmp_path):
    """Un partido anterior al último guardado publicado más tarde se añade."""
    output_file = tmp_path / "laliga.csv"
    _guardar(_canonico([("2026-11-29", "celta", "villarreal", 1, 2, "A", 0.9, 1.1, "2026/2027")]), output_file)
    tarde = _canonico([
        ("2026-11-28", "real madrid", "alaves", 1, 2, "A", 1.0, 1.0, "2026/2027"),
        ("2026-11-29", "celta", "villarreal", 1, 2, "A", 0.9, 1.1, "2026/2027"),
    ])
    with patch("football_project.dataset.descargar_laliga.OUTPUT_FILE", output_file):
        df, hubo = descargar_dataset(client=FakeDatasetClient(tarde), incremental=True)
    assert hubo is True
    assert len(df) == 2


def test_actualizar_resultados_añade_solo_resultado(tmp_path):
    """La vía ligera añade el partido con marcador y deja el resto de columnas vacías."""
    output_file = tmp_path / "laliga.csv"
    _guardar(_canonico([("2026-11-29", "celta", "villarreal", 1, 2, "A", 0.9, 1.1, "2026/2027")]), output_file)
    resultados = pd.DataFrame(
        {
            "temporada": ["2026/2027"],
            "fecha_partido": pd.to_datetime(["2026-12-01"]),
            "hora_inicio": ["21:00"],
            "equipo_local": ["sevilla"],
            "equipo_visitante": ["betis"],
            "goles_local": pd.array([2], dtype="Int64"),
            "goles_visitante": pd.array([0], dtype="Int64"),
            "resultado_final": ["H"],
        }
    )

    class Proveedor:
        def resultados(self):
            return resultados

    with patch("football_project.dataset.descargar_laliga.OUTPUT_FILE", output_file):
        df, hubo = actualizar_resultados(proveedor=Proveedor())
    assert hubo is True
    nueva = df[df["equipo_local"] == "sevilla"].iloc[0]
    assert int(nueva["goles_local"]) == 2
    assert pd.isna(nueva["goles_esperados_local"])  # sin xG hasta la descarga completa


def test_actualizar_resultados_sin_historico_falla(tmp_path):
    with patch("football_project.dataset.descargar_laliga.OUTPUT_FILE", tmp_path / "no.csv"):
        with pytest.raises(FileNotFoundError):
            actualizar_resultados(proveedor=object())


def _resultados(filas):
    """Filas (temporada, fecha, local, visitante, gl, gv, res) en esquema de resultados."""
    return pd.DataFrame(
        {
            "temporada": [f[0] for f in filas],
            "fecha_partido": pd.to_datetime([f[1] for f in filas]),
            "hora_inicio": ["21:00"] * len(filas),
            "equipo_local": [f[2] for f in filas],
            "equipo_visitante": [f[3] for f in filas],
            "goles_local": pd.array([f[4] for f in filas], dtype="Int64"),
            "goles_visitante": pd.array([f[5] for f in filas], dtype="Int64"),
            "resultado_final": [f[6] for f in filas],
        }
    )


def test_hay_resultados_nuevos_sin_historico(tmp_path):
    assert hay_resultados_nuevos(tmp_path / "no.csv", proveedor=object()) is True


def test_hay_resultados_nuevos_sin_cambios(tmp_path):
    output = tmp_path / "laliga.csv"
    existente = _canonico([("2026-11-29", "celta", "villarreal", 1, 2, "A", 0.9, 1.1, "2026/2027")])
    existente["hora_inicio"] = "18:30"
    _guardar(existente, output)
    mismo = _resultados([("2026/2027", "2026-11-29", "celta", "villarreal", 1, 2, "A")])

    class Proveedor:
        def resultados(self):
            return mismo

    assert hay_resultados_nuevos(output, proveedor=Proveedor()) is False


def test_hay_resultados_nuevos_con_partido_nuevo(tmp_path):
    output = tmp_path / "laliga.csv"
    _guardar(_canonico([("2026-11-29", "celta", "villarreal", 1, 2, "A", 0.9, 1.1, "2026/2027")]), output)
    con_nuevo = _resultados([
        ("2026/2027", "2026-11-29", "celta", "villarreal", 1, 2, "A"),
        ("2026/2027", "2026-12-01", "sevilla", "betis", 2, 0, "H"),
    ])

    class Proveedor:
        def resultados(self):
            return con_nuevo

    assert hay_resultados_nuevos(output, proveedor=Proveedor()) is True


def test_hay_resultados_nuevos_marcador_distinto_no_dispara(tmp_path):
    """Un marcador distinto en un partido ya guardado no dispara la ligera:
    actualizar_resultados conserva el guardado, asi que el chequeo lo imita."""
    output = tmp_path / "laliga.csv"
    existente = _canonico([("2026-11-29", "celta", "villarreal", 1, 2, "A", 0.9, 1.1, "2026/2027")])
    existente["hora_inicio"] = "18:30"
    _guardar(existente, output)
    corregido = _resultados([("2026/2027", "2026-11-29", "celta", "villarreal", 2, 2, "D")])

    class Proveedor:
        def resultados(self):
            return corregido

    assert hay_resultados_nuevos(output, proveedor=Proveedor()) is False
