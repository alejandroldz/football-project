import pandas as pd
import pytest

from football_project.dataset.scripts.equipos import Equipos
from football_project.next_matches import factory
from football_project.next_matches.providers.odds_football_data import (
    FootballDataOddsProvider,
)
from football_project.next_matches.providers.odds_mock import MockOddsProvider
from football_project.next_matches.providers.odds_the_odds_api import TheOddsApiProvider

from tests.fakes import FakeSesion

CUOTAS = ["cuota_local", "cuota_empate", "cuota_visitante"]


class Respuesta:
    def __init__(self, text="", json=None):
        self.text = text
        self._json = json

    def raise_for_status(self):
        pass

    def json(self):
        return self._json


def test_factory_por_defecto():
    assert isinstance(factory.create_odds_provider("football_data", object(), Equipos(), ""), FootballDataOddsProvider)


def test_factory_the_odds_api():
    assert isinstance(factory.create_odds_provider("the_odds_api", object(), Equipos(), "clave"), TheOddsApiProvider)


def test_factory_mock():
    assert isinstance(factory.create_odds_provider("mock", object(), Equipos(), ""), MockOddsProvider)


def test_factory_proveedor_desconocido():
    with pytest.raises(ValueError, match="no soportado"):
        factory.create_odds_provider("inexistente", object(), Equipos(), "")


def test_football_data_lee_solo_la_liga_y_normaliza(monkeypatch):
    csv = (
        "\ufeffDiv,Date,HomeTeam,AwayTeam,B365H,B365D,B365A\n"
        "SP1,28/11/2026,Real Betis,Rayo Vallecano,2.10,3.40,3.60\n"
        "E0,28/11/2026,Arsenal,Chelsea,1.50,4.00,6.00\n"
        "SP1,29/11/2026,Barcelona,Real Madrid,,3.40,3.60\n"
    )
    cuotas = FootballDataOddsProvider(FakeSesion(Respuesta(text=csv)), Equipos()).obtener_cuotas()

    assert list(cuotas.columns) == ["equipo_local", "equipo_visitante", *CUOTAS]
    assert cuotas[["equipo_local", "equipo_visitante"]].values.tolist() == [
        ["real betis", "rayo vallecano"]
    ]
    assert cuotas[CUOTAS].iloc[0].tolist() == [2.10, 3.40, 3.60]


def test_football_data_sin_columnas_devuelve_vacio(monkeypatch):
    cuotas = FootballDataOddsProvider(FakeSesion(Respuesta(text="Div,Date\n")), Equipos()).obtener_cuotas()
    assert cuotas.empty
    assert list(cuotas.columns) == ["equipo_local", "equipo_visitante", *CUOTAS]


def test_the_odds_api_mapea_eventos(monkeypatch):
    eventos = [
        {
            "home_team": "Real Betis",
            "away_team": "Rayo Vallecano",
            "bookmakers": [
                {
                    "markets": [
                        {
                            "key": "h2h",
                            "outcomes": [
                                {"name": "Real Betis", "price": 2.10},
                                {"name": "Draw", "price": 3.40},
                                {"name": "Rayo Vallecano", "price": 3.60},
                            ],
                        }
                    ]
                }
            ],
        },
        {
            "home_team": "Barcelona",
            "away_team": "Real Madrid",
            "bookmakers": [{"markets": [{"key": "h2h", "outcomes": []}]}],
        },
    ]
    cuotas = TheOddsApiProvider(FakeSesion(Respuesta(json=eventos)), Equipos(), "clave").obtener_cuotas()

    assert cuotas[["equipo_local", "equipo_visitante"]].values.tolist() == [
        ["real betis", "rayo vallecano"]
    ]
    assert cuotas[CUOTAS].iloc[0].tolist() == [2.10, 3.40, 3.60]


def test_the_odds_api_sin_clave():
    with pytest.raises(ValueError, match="THE_ODDS_API_KEY"):
        TheOddsApiProvider(FakeSesion(None), Equipos(), "").obtener_cuotas()


def test_mock_odds_provider():
    df = pd.DataFrame(
        {
            "equipo_local": ["a"],
            "equipo_visitante": ["b"],
            "cuota_local": [2.0],
            "cuota_empate": [3.0],
            "cuota_visitante": [3.5],
        }
    )
    assert MockOddsProvider(df=df).obtener_cuotas().equals(df)
    vacio = MockOddsProvider().obtener_cuotas()
    assert vacio.empty
    assert list(vacio.columns) == ["equipo_local", "equipo_visitante", *CUOTAS]
    with pytest.raises(ValueError, match="fallo"):
        MockOddsProvider(error=ValueError("fallo")).obtener_cuotas()
