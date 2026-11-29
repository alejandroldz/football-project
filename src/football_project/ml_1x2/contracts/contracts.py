from typing import Literal

from pydantic import BaseModel, ConfigDict
from datetime import date


class MatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    elo_local_pre: float | None = None
    elo_visitante_pre: float | None = None
    elo_diferencia_pre: float | None = None
    elo_expectativa_local_pre: float | None = None
    partidos_previos_5_local_pre: int | None = None
    partidos_previos_10_local_pre: int | None = None
    partidos_temporada_local_pre: int | None = None
    partidos_casa_temporada_local_pre: int | None = None
    partidos_fuera_temporada_local_pre: int | None = None
    partidos_casa_5_local_pre: int | None = None
    partidos_fuera_5_local_pre: int | None = None
    racha_tipo_local_pre: Literal["D", "E", "V"] | None = None
    racha_longitud_local_pre: int | None = None
    puntos_por_partido_temporada_local_pre: float | None = None
    puntos_por_partido_casa_temporada_local_pre: float | None = None
    puntos_por_partido_fuera_temporada_local_pre: float | None = None
    dias_desde_ultimo_partido_liga_local_pre: int | None = None
    puntos_3_local_pre: int | None = None
    puntos_5_local_pre: int | None = None
    puntos_10_local_pre: int | None = None
    victorias_5_local_pre: int | None = None
    empates_5_local_pre: int | None = None
    goles_favor_media_5_local_pre: float | None = None
    goles_contra_media_5_local_pre: float | None = None
    xg_favor_media_5_local_pre: float | None = None
    xg_contra_media_5_local_pre: float | None = None
    tiros_puerta_favor_media_5_local_pre: float | None = None
    tiros_puerta_contra_media_5_local_pre: float | None = None
    partidos_con_xg_5_local_pre: int | None = None
    elo_medio_rivales_5_local_pre: float | None = None
    goles_favor_media_10_local_pre: float | None = None
    goles_contra_media_10_local_pre: float | None = None
    xg_favor_media_10_local_pre: float | None = None
    xg_contra_media_10_local_pre: float | None = None
    tiros_puerta_favor_media_10_local_pre: float | None = None
    tiros_puerta_contra_media_10_local_pre: float | None = None
    partidos_con_xg_10_local_pre: int | None = None
    elo_medio_rivales_10_local_pre: float | None = None
    porterias_cero_proporcion_10_local_pre: float | None = None
    sin_marcar_proporcion_10_local_pre: float | None = None
    mas_1_5_goles_proporcion_10_local_pre: float | None = None
    mas_2_5_goles_proporcion_10_local_pre: float | None = None
    mas_3_5_goles_proporcion_10_local_pre: float | None = None
    ambos_marcan_proporcion_10_local_pre: float | None = None
    goles_favor_media_casa_5_local_pre: float | None = None
    goles_contra_media_casa_5_local_pre: float | None = None
    xg_favor_media_casa_5_local_pre: float | None = None
    xg_contra_media_casa_5_local_pre: float | None = None
    sin_perder_proporcion_casa_5_local_pre: float | None = None
    goles_favor_media_fuera_5_local_pre: float | None = None
    goles_contra_media_fuera_5_local_pre: float | None = None
    xg_favor_media_fuera_5_local_pre: float | None = None
    xg_contra_media_fuera_5_local_pre: float | None = None
    sin_perder_proporcion_fuera_5_local_pre: float | None = None
    goles_menos_xg_media_5_local_pre: float | None = None
    goles_recibidos_menos_xga_media_5_local_pre: float | None = None
    xg_por_tiro_5_local_pre: float | None = None
    xga_por_tiro_recibido_5_local_pre: float | None = None
    tiros_a_puerta_proporcion_5_local_pre: float | None = None
    goles_por_tiro_5_local_pre: float | None = None
    goles_por_tiro_a_puerta_5_local_pre: float | None = None
    tiros_favor_media_5_local_pre: float | None = None
    tiros_contra_media_5_local_pre: float | None = None
    faltas_media_10_local_pre: float | None = None
    amarillas_media_10_local_pre: float | None = None
    rojas_media_10_local_pre: float | None = None
    corners_favor_media_10_local_pre: float | None = None
    corners_contra_media_10_local_pre: float | None = None
    partidos_con_roja_proporcion_10_local_pre: float | None = None
    goles_favor_descanso_media_10_local_pre: float | None = None
    goles_contra_descanso_media_10_local_pre: float | None = None
    ganando_descanso_proporcion_10_local_pre: float | None = None
    empatando_descanso_proporcion_10_local_pre: float | None = None

    partidos_previos_5_visitante_pre: int | None = None
    partidos_previos_10_visitante_pre: int | None = None
    partidos_temporada_visitante_pre: int | None = None
    partidos_casa_temporada_visitante_pre: int | None = None
    partidos_fuera_temporada_visitante_pre: int | None = None
    partidos_casa_5_visitante_pre: int | None = None
    partidos_fuera_5_visitante_pre: int | None = None
    racha_tipo_visitante_pre: Literal["D", "E", "V"] | None = None
    racha_longitud_visitante_pre: int | None = None
    puntos_por_partido_temporada_visitante_pre: float | None = None
    puntos_por_partido_casa_temporada_visitante_pre: float | None = None
    puntos_por_partido_fuera_temporada_visitante_pre: float | None = None
    dias_desde_ultimo_partido_liga_visitante_pre: int | None = None
    puntos_3_visitante_pre: int | None = None
    puntos_5_visitante_pre: int | None = None
    puntos_10_visitante_pre: int | None = None
    victorias_5_visitante_pre: int | None = None
    empates_5_visitante_pre: int | None = None
    goles_favor_media_5_visitante_pre: float | None = None
    goles_contra_media_5_visitante_pre: float | None = None
    xg_favor_media_5_visitante_pre: float | None = None
    xg_contra_media_5_visitante_pre: float | None = None
    tiros_puerta_favor_media_5_visitante_pre: float | None = None
    tiros_puerta_contra_media_5_visitante_pre: float | None = None
    partidos_con_xg_5_visitante_pre: int | None = None
    elo_medio_rivales_5_visitante_pre: float | None = None
    goles_favor_media_10_visitante_pre: float | None = None
    goles_contra_media_10_visitante_pre: float | None = None
    xg_favor_media_10_visitante_pre: float | None = None
    xg_contra_media_10_visitante_pre: float | None = None
    tiros_puerta_favor_media_10_visitante_pre: float | None = None
    tiros_puerta_contra_media_10_visitante_pre: float | None = None
    partidos_con_xg_10_visitante_pre: int | None = None
    elo_medio_rivales_10_visitante_pre: float | None = None
    porterias_cero_proporcion_10_visitante_pre: float | None = None
    sin_marcar_proporcion_10_visitante_pre: float | None = None
    mas_1_5_goles_proporcion_10_visitante_pre: float | None = None
    mas_2_5_goles_proporcion_10_visitante_pre: float | None = None
    mas_3_5_goles_proporcion_10_visitante_pre: float | None = None
    ambos_marcan_proporcion_10_visitante_pre: float | None = None
    goles_favor_media_casa_5_visitante_pre: float | None = None
    goles_contra_media_casa_5_visitante_pre: float | None = None
    xg_favor_media_casa_5_visitante_pre: float | None = None
    xg_contra_media_casa_5_visitante_pre: float | None = None
    sin_perder_proporcion_casa_5_visitante_pre: float | None = None
    goles_favor_media_fuera_5_visitante_pre: float | None = None
    goles_contra_media_fuera_5_visitante_pre: float | None = None
    xg_favor_media_fuera_5_visitante_pre: float | None = None
    xg_contra_media_fuera_5_visitante_pre: float | None = None
    sin_perder_proporcion_fuera_5_visitante_pre: float | None = None
    goles_menos_xg_media_5_visitante_pre: float | None = None
    goles_recibidos_menos_xga_media_5_visitante_pre: float | None = None
    xg_por_tiro_5_visitante_pre: float | None = None
    xga_por_tiro_recibido_5_visitante_pre: float | None = None
    tiros_a_puerta_proporcion_5_visitante_pre: float | None = None
    goles_por_tiro_5_visitante_pre: float | None = None
    goles_por_tiro_a_puerta_5_visitante_pre: float | None = None
    tiros_favor_media_5_visitante_pre: float | None = None
    tiros_contra_media_5_visitante_pre: float | None = None
    faltas_media_10_visitante_pre: float | None = None
    amarillas_media_10_visitante_pre: float | None = None
    rojas_media_10_visitante_pre: float | None = None
    corners_favor_media_10_visitante_pre: float | None = None
    corners_contra_media_10_visitante_pre: float | None = None
    partidos_con_roja_proporcion_10_visitante_pre: float | None = None
    goles_favor_descanso_media_10_visitante_pre: float | None = None
    goles_contra_descanso_media_10_visitante_pre: float | None = None
    ganando_descanso_proporcion_10_visitante_pre: float | None = None
    empatando_descanso_proporcion_10_visitante_pre: float | None = None

    diferencia_puntos_5_pre: float | None = None
    diferencia_puntos_10_pre: float | None = None
    diferencia_puntos_por_partido_temporada_pre: float | None = None
    diferencia_goles_favor_media_5_pre: float | None = None
    diferencia_goles_contra_media_5_pre: float | None = None
    diferencia_xg_favor_media_5_pre: float | None = None
    diferencia_xg_contra_media_5_pre: float | None = None
    diferencia_tiros_puerta_favor_media_5_pre: float | None = None
    diferencia_corners_favor_media_10_pre: float | None = None
    diferencia_dias_desde_ultimo_partido_liga_pre: float | None = None
    suma_goles_favor_media_5_pre: float | None = None
    suma_goles_contra_media_5_pre: float | None = None
    suma_xg_favor_media_5_pre: float | None = None
    suma_xg_contra_media_5_pre: float | None = None
    elo_diferencia_ajustada_pre: float | None = None
    h2h_partidos_previos_3_pre: int | None = None
    h2h_puntos_equipo_local_3_pre: float | None = None
    h2h_goles_totales_media_3_pre: float | None = None
    h2h_dias_desde_ultimo_pre: float | None = None

    prob_local_mercado: float | None = None
    prob_empate_mercado: float | None = None
    prob_visitante_mercado: float | None = None


class MatchPrediction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    local: str
    visitante: str
    fecha: date
    probabilidad_local: float
    probabilidad_empate: float
    probabilidad_visitante: float
    prediction: Literal["A", "D", "H"]