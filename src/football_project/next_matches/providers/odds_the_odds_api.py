from __future__ import annotations


import pandas as pd
import requests

from football_project.dataset.scripts.equipos import Equipos
from football_project.next_matches.interfaces.odds_provider import COLUMNAS_CUOTAS

URL = "https://api.the-odds-api.com/v4/sports/soccer_spain_la_liga/odds"


class TheOddsApiProvider:
    """Cuotas 1X2 vía the-odds-api.com (requiere THE_ODDS_API_KEY)."""

    def __init__(self, sesion: requests.Session, equipos: Equipos, api_key: str) -> None:
        self._sesion = sesion
        self._equipos = equipos
        self._api_key = api_key

    def obtener_cuotas(self) -> pd.DataFrame:
        if not self._api_key:
            raise ValueError(
                "Falta THE_ODDS_API_KEY para usar el proveedor the_odds_api."
            )

        respuesta = self._sesion.get(
            URL,
            params={
                "apiKey": self._api_key,
                "regions": "eu",
                "markets": "h2h",
                "oddsFormat": "decimal",
            },
            timeout=60,
        )
        respuesta.raise_for_status()

        filas = []
        for evento in respuesta.json():
            cuotas = self._cuotas_evento(evento)
            if cuotas is None:
                continue
            filas.append(
                {
                    "equipo_local": self._equipos.normalizar(evento["home_team"]),
                    "equipo_visitante": self._equipos.normalizar(evento["away_team"]),
                    **cuotas,
                }
            )

        return pd.DataFrame(filas, columns=COLUMNAS_CUOTAS)

    @staticmethod
    def _cuotas_evento(evento: dict) -> dict | None:
        for casa in evento.get("bookmakers", []):
            for mercado in casa.get("markets", []):
                if mercado.get("key") != "h2h":
                    continue
                precios = {
                    resultado["name"]: resultado["price"]
                    for resultado in mercado.get("outcomes", [])
                }
                local = precios.get(evento["home_team"])
                empate = precios.get("Draw")
                visitante = precios.get(evento["away_team"])
                if local and empate and visitante:
                    return {
                        "cuota_local": float(local),
                        "cuota_empate": float(empate),
                        "cuota_visitante": float(visitante),
                    }
        return None
