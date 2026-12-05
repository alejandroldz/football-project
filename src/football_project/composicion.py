"""Composición de los proveedores: único sitio donde se decide qué fuente se
usa, en qué orden y con qué sesión HTTP, reloj y normalizador. El resto del
código recibe los proveedores ya construidos."""
import logging
import os
from dataclasses import dataclass
from datetime import date
from typing import Callable

import pandas as pd
import requests

from football_project.dataset.config import DatasetConfig
from football_project.dataset.factory import create_match_dataset_provider
from football_project.dataset.interfaces.match_data_provider import MatchDataProvider
from football_project.dataset.providers.football_data_org import (
    FootballDataOrgNextMatchesProvider,
    FootballDataOrgResultsProvider,
)
from football_project.dataset.providers.resultados import ProveedoresEncadenados
from football_project.dataset.esquema import a_madrid
from football_project.next_matches.factory import create_odds_provider
from football_project.next_matches.interfaces.odds_provider import COLUMNAS_CUOTAS, OddsProvider
from football_project.next_matches.providers.fixture_download import (
    FixtureDownloadFeed,
    FixtureDownloadNextMatchesProvider,
    FixtureDownloadResultsProvider,
)

log = logging.getLogger(__name__)

BASICAS = ["cuota_local", "cuota_empate", "cuota_visitante"]


def ahora_utc() -> pd.Timestamp:
    return pd.Timestamp.now(tz="UTC")


def hoy_madrid() -> date:
    return a_madrid(ahora_utc()).date()


class CuotasGuardadas:
    """Cuotas 1X2 del último archivo de próximos partidos publicado.

    La actualización ligera no llama a football-data: reutiliza las cuotas ya
    guardadas; los partidos sin cuota predicen con el modelo sin_cuotas.
    """

    def __init__(self, proximos):
        self._proximos = proximos

    def obtener_cuotas(self) -> pd.DataFrame:
        try:
            guardados = self._proximos.get()
        except FileNotFoundError:
            return pd.DataFrame()
        if not set(BASICAS) <= set(guardados.columns):
            return guardados
        columnas = [c for c in COLUMNAS_CUOTAS if c in guardados.columns]
        return guardados[columnas].dropna(subset=BASICAS)


@dataclass(frozen=True)
class Proveedores:
    """Todo lo que el pipeline necesita del exterior.

    partidos: dataset completo (football-data.co.uk, semanal).
    resultados y proximos: cadena football-data.org y, si falla o no hay clave,
    fixturedownload. cuotas: las de la fuente en el modo completo, las ya
    guardadas en el ligero.
    """

    partidos: MatchDataProvider
    resultados: ProveedoresEncadenados
    proximos: ProveedoresEncadenados
    cuotas: OddsProvider
    reloj: Callable[[], pd.Timestamp]
    anio_inicio: int


def crear_calendario(sesion: requests.Session, reloj: Callable[[], pd.Timestamp]):
    """Calendario completo de la temporada, para la simulación de la liga."""
    return FixtureDownloadNextMatchesProvider(
        FixtureDownloadFeed(sesion, reloj), reloj
    )


def crear_proveedores(
    datos,
    completo: bool,
    entorno=os.environ,
    sesion: requests.Session | None = None,
    reloj: Callable[[], pd.Timestamp] = ahora_utc,
) -> Proveedores:
    """Los proveedores del pipeline. Solo los tests cambian entorno, sesión o reloj."""
    sesion = sesion or requests.Session()
    clave = entorno.get("FOOTBALL_DATA_API_KEY", "")
    feed = FixtureDownloadFeed(sesion, reloj)
    resultados = [FixtureDownloadResultsProvider(feed)]
    proximos = [FixtureDownloadNextMatchesProvider(feed, reloj)]
    if clave:
        resultados.insert(0, FootballDataOrgResultsProvider(sesion, clave))
        proximos.insert(0, FootballDataOrgNextMatchesProvider(sesion, clave, reloj))
    else:
        log.info("Sin FOOTBALL_DATA_API_KEY: football-data.org omitido, solo fixturedownload")

    if completo:
        cuotas = create_odds_provider(
            entorno.get("ODDS_PROVIDER", "football_data"),
            sesion, entorno.get("THE_ODDS_API_KEY", ""),
        )
    else:
        cuotas = CuotasGuardadas(datos.proximos)

    return Proveedores(
        partidos=create_match_dataset_provider(
            DatasetConfig.PROVEEDOR, sesion, DatasetConfig.ANIO_INICIO, reloj
        ),
        resultados=ProveedoresEncadenados(resultados),
        proximos=ProveedoresEncadenados(proximos),
        cuotas=cuotas,
        reloj=reloj,
        anio_inicio=DatasetConfig.ANIO_INICIO,
    )
