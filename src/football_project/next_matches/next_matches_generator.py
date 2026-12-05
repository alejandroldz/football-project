from __future__ import annotations

from collections import deque
from pathlib import Path

import pandas as pd

from football_project.dataset.config import DatasetConfig
from football_project.dataset.devig import probabilidades
from football_project.dataset.scripts.elo import (
    ELO_INICIAL,
    actualizar_elo,
    calcular_elo,
    expectativa_local,
)
from football_project.dataset.scripts.elo import (
    iniciar_temporada as iniciar_temporada_elo,
)
from football_project.dataset.scripts.equipos import (
    equipos_desconocidos,
    normalizar_equipo,
)
from football_project.dataset.scripts.metricas_acumuladas import (
    actualizar_equipo,
    metricas_comparacion,
    metricas_equipo,
    metricas_h2h,
    registro_equipo,
)
from football_project.dataset.scripts.metricas_acumuladas import (
    iniciar_temporada as iniciar_temporada_metricas,
)
from football_project.next_matches.interfaces.next_matches_provider import (
    NextMatchesProvider,
)
from football_project.next_matches.interfaces.odds_provider import OddsProvider
from football_project.repositories.interfaces.match_repository import MatchRepository
from football_project.repositories.interfaces.next_matches_repository import (
    NextMatchesRepository,
)


class NextMatchesGenerator:
    """Calcula ELO y métricas acumuladas de los próximos partidos de LaLiga."""

    def __init__(
        self,
        proveedor: NextMatchesProvider,
        repositorio: NextMatchesRepository,
        historico: MatchRepository,
        proveedor_cuotas: OddsProvider | None = None,
    ) -> None:
        self._proveedor = proveedor
        self._repositorio = repositorio
        self._historico = historico
        self._proveedor_cuotas = proveedor_cuotas

    def generar(
        self,
        limite: int | None = None,
        despues_de: pd.Timestamp | None = None,
        guardar_como_defecto: bool = False,
    ) -> Path:
        """Obtiene los próximos partidos ordenados por fecha, les computa ELO y
        métricas acumuladas y los guarda por el repositorio. Devuelve la ruta.

        `limite` es el número máximo de partidos a devolver (None = todos los
        disponibles en la fuente).

        `despues_de`, si se indica, descarta los partidos con fecha menor o
        igual a esa marca y solo devuelve los partidos jugados a partir de ese
        momento (útil para saltarse el histórico ya procesado).

        `guardar_como_defecto` guarda el resultado en el archivo por defecto
        (next_matches.csv) aunque haya `limite`, en vez del archivo con el
        sufijo del límite.
        """
        # Si filtramos por fecha, no limitamos en el proveedor: así no perdemos
        # partidos futuros que queden por detrás de partidos pasados en el CSV
        # de football-data.co.uk.
        proveedor_limite = None if despues_de is not None else limite
        proximos = self._proveedor.obtener_proximos(limite=proveedor_limite)
        if proximos.empty:
            raise ValueError("No hay próximos partidos disponibles.")

        if despues_de is not None:
            proximos = proximos[
                pd.to_datetime(proximos["fecha_partido"]) > despues_de
            ].copy()
            if proximos.empty:
                raise ValueError(
                    f"No hay próximos partidos después de {despues_de.date()}"
                )
            proximos = proximos.sort_values("fecha_partido").reset_index(drop=True)

        if limite is not None:
            proximos = proximos.head(int(limite))

        ratings, estados, enfrentamientos = self._cargar_estados()

        filas = [
            self._fila_partido(p, ratings, estados, enfrentamientos)
            for _, p in proximos.iterrows()
        ]
        df_out = pd.DataFrame(filas)
        if self._proveedor_cuotas is not None:
            df_out = self._agregar_cuotas(df_out)

        return self._repositorio.save(
            df_out, limite=None if guardar_como_defecto else limite
        )

    def _agregar_cuotas(self, partidos: pd.DataFrame) -> pd.DataFrame:
        """Añade las cuotas 1X2 y las probabilidades de mercado a los partidos."""
        cuotas = self._proveedor_cuotas.obtener_cuotas()
        cuotas = cuotas.drop_duplicates(["equipo_local", "equipo_visitante"])
        partidos = partidos.merge(
            cuotas,
            on=["equipo_local", "equipo_visitante"],
            how="left",
        )

        mercado = [
            probabilidades(*fila, metodo=DatasetConfig.DEVIG)
            for fila in partidos[
                ["cuota_local", "cuota_empate", "cuota_visitante"]
            ].itertuples(index=False, name=None)
        ]
        columnas = ["prob_local_mercado", "prob_empate_mercado", "prob_visitante_mercado"]
        partidos[columnas] = pd.DataFrame(
            mercado, columns=columnas, index=partidos.index
        )
        return partidos

    def _cargar_estados(self):
        """Recorre el histórico jugado y deja el rating ELO y el estado de métricas
        acumuladas finales de cada equipo, más el historial de enfrentamientos."""
        df = self._historico.get_all()
        desconocidos = equipos_desconocidos(
            list(df.get("equipo_local", [])) + list(df.get("equipo_visitante", []))
        )
        if desconocidos:
            print(
                "Advertencia: equipos no reconocidos en el histórico "
                f"(se tratan como equipos nuevos): {sorted(desconocidos)}"
            )
        df["equipo_local"] = df["equipo_local"].map(normalizar_equipo)
        df["equipo_visitante"] = df["equipo_visitante"].map(normalizar_equipo)

        df_elo = calcular_elo(df)
        df_elo["fecha_partido"] = pd.to_datetime(df_elo["fecha_partido"])
        df_elo = df_elo.sort_values(
            ["fecha_partido", "equipo_local", "equipo_visitante"]
        ).reset_index(drop=True)

        ratings: dict[str, float] = {}
        estados: dict[str, dict] = {}
        enfrentamientos: dict[tuple[str, str], deque] = {}
        equipos_anteriores: set[str] = set()

        for temporada, partidos_temporada in df_elo.groupby("temporada", sort=True):
            equipos = (
                set(partidos_temporada["equipo_local"])
                | set(partidos_temporada["equipo_visitante"])
            )
            anio = int(temporada.split("/")[0])

            ratings = iniciar_temporada_elo(ratings, equipos, equipos_anteriores)
            iniciar_temporada_metricas(estados, equipos, anio)

            for fecha, partidos_dia in partidos_temporada.groupby(
                "fecha_partido", sort=True
            ):
                for _, partido in partidos_dia.iterrows():
                    local = partido["equipo_local"]
                    visitante = partido["equipo_visitante"]

                    elo_local = ratings[local]
                    elo_visitante = ratings[visitante]
                    expectativa = expectativa_local(elo_local, elo_visitante)

                    nuevo_local, nuevo_visitante = actualizar_elo(
                        elo_local,
                        elo_visitante,
                        partido["goles_local"],
                        partido["goles_visitante"],
                        expectativa,
                    )
                    ratings[local] = nuevo_local
                    ratings[visitante] = nuevo_visitante

                    actualizar_equipo(estados[local], registro_equipo(partido, True))
                    actualizar_equipo(estados[visitante], registro_equipo(partido, False))

                    clave = tuple(sorted((local, visitante)))
                    if clave not in enfrentamientos:
                        enfrentamientos[clave] = deque(maxlen=3)
                    r_local = registro_equipo(partido, True)
                    r_visitante = registro_equipo(partido, False)
                    enfrentamientos[clave].append(
                        {
                            "fecha": fecha,
                            "local": local,
                            "visitante": visitante,
                            "goles_totales": r_local["gf"] + r_local["gc"],
                            "puntos_local": r_local["puntos"],
                            "puntos_visitante": r_visitante["puntos"],
                        }
                    )

            equipos_anteriores = equipos

        return ratings, estados, enfrentamientos

    def _fila_partido(
        self, proximo: pd.Series, ratings, estados, enfrentamientos
    ) -> dict:
        """Construye la fila de un próximo partido con ELO y métricas previas."""
        local = proximo["equipo_local"]
        visitante = proximo["equipo_visitante"]
        fecha = proximo["fecha_partido"]

        elo_local = ratings.get(local, ELO_INICIAL)
        elo_visitante = ratings.get(visitante, ELO_INICIAL)
        expectativa = expectativa_local(elo_local, elo_visitante)

        met_local = metricas_equipo(estados[local], fecha) if local in estados else {}
        met_visitante = (
            metricas_equipo(estados[visitante], fecha)
            if visitante in estados
            else {}
        )

        fila = {
            "fecha_partido": fecha,
            "equipo_local": local,
            "equipo_visitante": visitante,
            "elo_local_pre": elo_local,
            "elo_visitante_pre": elo_visitante,
            "elo_diferencia_pre": elo_local - elo_visitante,
            "elo_expectativa_local_pre": expectativa,
        }

        for campo, valor in met_local.items():
            fila[f"{campo}_local_pre"] = valor
        for campo, valor in met_visitante.items():
            fila[f"{campo}_visitante_pre"] = valor

        partido_aux = {"elo_local_pre": elo_local, "elo_visitante_pre": elo_visitante}
        fila.update(metricas_comparacion(met_local, met_visitante, partido_aux))

        clave = tuple(sorted((local, visitante)))
        historial_h2h = enfrentamientos.get(clave, ())
        fila.update(metricas_h2h(historial_h2h, local, fecha))

        return fila


def generar_next_matches(
    proveedor: NextMatchesProvider | None = None,
    limite: int | None = None,
    repositorio: NextMatchesRepository | None = None,
    historico: MatchRepository | None = None,
    despues_de: pd.Timestamp | None = None,
    guardar_como_defecto: bool = False,
    proveedor_cuotas: OddsProvider | None = None,
) -> Path:
    """Función de conveniencia: construye el generador y ejecuta la jornada."""
    if proveedor is None:
        from football_project.next_matches.factory import create_next_matches_provider

        proveedor = create_next_matches_provider()

    if repositorio is None:
        from football_project.repositories.factory import (
            create_next_matches_repository,
        )

        repositorio = create_next_matches_repository()

    if historico is None:
        from football_project.repositories.factory import create_datos

        historico = create_datos().raw

    return NextMatchesGenerator(
        proveedor,
        repositorio,
        historico=historico,
        proveedor_cuotas=proveedor_cuotas,
    ).generar(
        limite=limite,
        despues_de=despues_de,
        guardar_como_defecto=guardar_como_defecto,
    )
