from datetime import date

from pydantic import BaseModel, ConfigDict


class GoalsRequest(BaseModel):
    """Features pre-partido del modelo de goles (mismas columnas `_pre` que el dataset)."""

    model_config = ConfigDict(extra="forbid")

    elo_diferencia_ajustada_pre: float | None = None
    prob_local_mercado: float | None = None
    prob_empate_mercado: float | None = None
    prob_visitante_mercado: float | None = None
    goles_favor_media_10_local_pre: float | None = None
    goles_contra_media_10_local_pre: float | None = None
    goles_favor_media_10_visitante_pre: float | None = None
    goles_contra_media_10_visitante_pre: float | None = None
    xg_favor_media_10_local_pre: float | None = None
    xg_contra_media_10_local_pre: float | None = None
    xg_favor_media_10_visitante_pre: float | None = None
    xg_contra_media_10_visitante_pre: float | None = None
    goles_favor_media_casa_5_local_pre: float | None = None
    goles_contra_media_casa_5_local_pre: float | None = None
    goles_favor_media_fuera_5_visitante_pre: float | None = None
    goles_contra_media_fuera_5_visitante_pre: float | None = None


# Una sola fuente de verdad de las columnas del modelo de goles.
FEATURES = list(GoalsRequest.model_fields)
MERCADO = ["prob_local_mercado", "prob_empate_mercado", "prob_visitante_mercado"]


class GoalsPrediction(BaseModel):
    """Goles esperados por equipo y probabilidades de los mercados de goles.

    Los diccionarios `*_mas` se indexan por la línea ("1.5"): P(goles > línea).
    El "menos de" es el complementario.
    """

    model_config = ConfigDict(extra="forbid")

    local: str
    visitante: str
    fecha: date
    goles_esperados_local: float
    goles_esperados_visitante: float
    probabilidad_ambos_marcan: float
    total_mas: dict[str, float]
    local_mas: dict[str, float]
    visitante_mas: dict[str, float]
    marcador_mas_probable: str
    probabilidad_marcador: float

