"""Un equipo con dos próximos partidos: al jugarse el primero, el segundo se
recalcula contando ese resultado (Elo, forma, descanso...) y su predicción cambia.
Todo con repositorios en memoria: la lógica no depende del almacén."""
import pandas as pd

from football_project.next_matches.interfaces.odds_provider import COLUMNAS_CUOTAS
from football_project.next_matches.next_matches_generator import generar_next_matches
from football_project.pipeline import actualizar_datos
from tests.fakes import proveedores
from tests.memoria import datos_en_memoria

REAL = pd.read_csv("data/raw/laliga.csv").tail(1500).reset_index(drop=True)
ULTIMO = pd.to_datetime(REAL["fecha_partido"]).max()
TEMPORADA = REAL["temporada"].iloc[-1]
PRIMERO = (ULTIMO + pd.Timedelta(days=3), "rayo vallecano", "levante")
SEGUNDO = (ULTIMO + pd.Timedelta(days=7), "rayo vallecano", "athletic bilbao")


class Proximos:
    def __init__(self, partidos):
        self.partidos = partidos

    def obtener_proximos(self, limite=None):
        return pd.DataFrame(self.partidos, columns=["fecha_partido", "equipo_local", "equipo_visitante"])


class SinCuotas:
    def obtener_cuotas(self):
        return pd.DataFrame(columns=COLUMNAS_CUOTAS)


class Resultados:
    def resultados(self):
        fecha, local, visitante = PRIMERO
        return pd.DataFrame([{
            "temporada": TEMPORADA, "fecha_partido": fecha, "hora_inicio": "21:00",
            "equipo_local": local, "equipo_visitante": visitante,
            "goles_local": 4, "goles_visitante": 0, "resultado_final": "H",
        }])


def prediccion(fila):
    """Predictor de mentira que solo mira las features: si cambian, cambia."""
    return fila["elo_expectativa_local_pre"]


def test_el_segundo_partido_cuenta_el_resultado_del_primero():
    datos = datos_en_memoria(historico=REAL)

    generar_next_matches(Proximos([PRIMERO, SEGUNDO]), 10, datos.proximos, datos.raw, proveedor_cuotas=SinCuotas())
    antes = datos.proximos.get()
    antes = antes[antes["equipo_visitante"] == "athletic bilbao"].iloc[0]

    _, _, cambios = actualizar_datos(datos, False, proveedores(resultados=Resultados()))
    assert cambios is True
    generar_next_matches(Proximos([SEGUNDO]), 10, datos.proximos, datos.raw, proveedor_cuotas=SinCuotas())
    despues = datos.proximos.get()
    assert len(despues) == 1  # el jugado ya no está en próximos
    despues = despues.iloc[0]

    assert despues["elo_local_pre"] > antes["elo_local_pre"]  # Rayo ganó 4-0
    assert prediccion(despues) > prediccion(antes)
    cambiadas = [c for c in despues.index
                 if c.endswith("_local_pre") and str(despues[c]) != str(antes[c])]
    assert len(cambiadas) > 3  # no solo el Elo: forma, descanso, etc.
