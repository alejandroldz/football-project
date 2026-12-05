"""Esquema canónico del dataset de partidos y reglas comunes a todas las fuentes."""
import pandas as pd

# Un partido es único por temporada y equipos: si lo aplazan, cambia la fecha pero no el partido.
CLAVES = ["temporada", "equipo_local", "equipo_visitante"]
ORDEN = ["fecha_partido", "equipo_local", "equipo_visitante"]
MARCADOR = ["goles_local", "goles_visitante"]
DESCANSO = ["goles_local_descanso", "goles_visitante_descanso"]

ENTERAS = [
    "goles_local", "goles_visitante",
    "goles_local_descanso", "goles_visitante_descanso",
    "tiros_local", "tiros_visitante",
    "tiros_a_puerta_local", "tiros_a_puerta_visitante",
    "faltas_cometidas_local", "faltas_cometidas_visitante",
    "corners_local", "corners_visitante",
    "tarjetas_amarillas_local", "tarjetas_amarillas_visitante",
    "tarjetas_rojas_local", "tarjetas_rojas_visitante",
]

# Cuando una fuente trae un marcador distinto al guardado: se conserva el
# guardado o prevalece el de la fuente.
CONSERVAR_MARCADOR = "conservar"
SOBRESCRIBIR_MARCADOR = "sobrescribir"


def resultado(goles_local, goles_visitante) -> str:
    """H, D o A según el marcador."""
    if goles_local > goles_visitante:
        return "H"
    return "A" if goles_local < goles_visitante else "D"


def a_madrid(utc):
    """Instante UTC con zona (Timestamp o Serie) -> hora local de Madrid sin zona."""
    if isinstance(utc, pd.Series):
        return utc.dt.tz_convert("Europe/Madrid").dt.tz_localize(None)
    return utc.tz_convert("Europe/Madrid").tz_localize(None)


def hora_uk_a_madrid(fecha, hora):
    """Hora de inicio 'HH:MM' de football-data.co.uk (hora de Reino Unido, el día `fecha`)
    -> 'HH:MM' en hora de Madrid. Vacía donde falta la hora."""
    inicio = pd.to_datetime(fecha.dt.strftime("%Y-%m-%d") + " " + hora, errors="coerce")
    madrid = inicio.dt.tz_localize("Europe/London", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("Europe/Madrid")
    return madrid.dt.strftime("%H:%M").astype("string")


def fijar_tipos(df: pd.DataFrame) -> pd.DataFrame:
    for columna in ENTERAS:
        if columna in df.columns:
            df[columna] = df[columna].astype("Int64")
    return df


def temporada_actual(ahora: pd.Timestamp) -> int:
    """Año en que empieza la temporada en curso. La temporada empieza en agosto."""
    return ahora.year if ahora.month >= 8 else ahora.year - 1
