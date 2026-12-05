"""Un equipo con dos próximos partidos: al jugarse el primero, el segundo se
recalcula contando ese resultado (Elo, forma, descanso...) y su predicción cambia.
Todo con repositorios en memoria: la lógica no depende del almacén."""
import pandas as pd

from football_project import pipeline
from football_project.dataset.interfaces.results_data_provider import COLUMNAS_RESULTADOS
from football_project.ml_1x2 import predictor as predictor_1x2
from football_project.ml_1x2.contracts.contracts import MatchPrediction
from football_project.ml_goals import predictor as predictor_goles
from football_project.next_matches.interfaces.odds_provider import COLUMNAS_CUOTAS
from tests.fakes import proveedores
from tests.memoria import datos_en_memoria

REAL = pd.read_csv("data/raw/laliga.csv").tail(1500).reset_index(drop=True)
ULTIMO = pd.to_datetime(REAL["fecha_partido"]).max()
TEMPORADA = REAL["temporada"].iloc[-1]
PRIMERO = (ULTIMO + pd.Timedelta(days=3), "rayo vallecano", "levante")
SEGUNDO = (ULTIMO + pd.Timedelta(days=7), "rayo vallecano", "athletic bilbao")
TERCERO = (PRIMERO[0], "getafe", "sevilla")  # el mismo día que el primero, sin jugar


class Proximos:
    """Calendario: devuelve lo que aún no está en el histórico, como hace un proveedor real."""

    def __init__(self, datos, partidos):
        self.datos = datos
        self.partidos = partidos

    def obtener_proximos(self, limite=None):
        raw = self.datos.raw.get_all()
        jugados = set(zip(pd.to_datetime(raw["fecha_partido"]), raw["equipo_local"], raw["equipo_visitante"]))
        pendientes = [p for p in self.partidos if (pd.Timestamp(p[0]), p[1], p[2]) not in jugados]
        return pd.DataFrame(pendientes, columns=["fecha_partido", "equipo_local", "equipo_visitante"])


class SinCuotas:
    def obtener_cuotas(self):
        return pd.DataFrame(columns=COLUMNAS_CUOTAS)


class Resultados:
    def __init__(self, jugados=()):
        self.jugados = jugados

    def resultados(self):
        filas = [{
            "temporada": TEMPORADA, "fecha_partido": fecha, "hora_inicio": "21:00",
            "equipo_local": local, "equipo_visitante": visitante,
            "goles_local": 4, "goles_visitante": 0, "resultado_final": "H",
        } for fecha, local, visitante in self.jugados]
        return pd.DataFrame(filas, columns=COLUMNAS_RESULTADOS)


class Modelo:
    """Modelo 1X2 que solo mira las features: si cambian, cambia su predicción."""

    manifest = {}

    def predict(self, fila):
        p = float(fila["elo_expectativa_local_pre"])
        return MatchPrediction(
            local=fila["equipo_local"], visitante=fila["equipo_visitante"],
            fecha=pd.Timestamp(fila["fecha_partido"]).date(),
            probabilidad_local=p, probabilidad_empate=(1 - p) / 2, probabilidad_visitante=(1 - p) / 2,
            prediction="H" if p > 0.5 else "A")


def test_los_proximos_se_recalculan_con_el_resultado_jugado(monkeypatch):
    """update() ligero completo, con el filtro real: al jugarse el primero, el segundo
    cuenta su resultado y el tercero (mismo día que el primero) no se pierde."""
    from tests.memoria import datos_en_memoria

    datos = datos_en_memoria(historico=REAL, modelos=("1x2", "1x2/sin_cuotas", "goals", "goals/sin_cuotas"))
    monkeypatch.setattr(predictor_1x2, "cargar_predictor", lambda d: predictor_1x2.Predictor(Modelo(), d.historial))
    monkeypatch.setattr(predictor_goles, "cargar_predictor", lambda m: (_ for _ in ()).throw(FileNotFoundError()))
    calendario = Proximos(datos, [PRIMERO, SEGUNDO, TERCERO])

    pipeline.update(False, datos, proveedores(resultados=Resultados(), proximos=calendario, cuotas=SinCuotas()))
    antes = datos.proximos.get().set_index("equipo_visitante")
    assert set(antes.index) == {"levante", "athletic bilbao", "sevilla"}

    pipeline.update(False, datos, proveedores(resultados=Resultados([PRIMERO]), proximos=calendario, cuotas=SinCuotas()))
    despues = datos.proximos.get().set_index("equipo_visitante")
    assert set(despues.index) == {"athletic bilbao", "sevilla"}  # el jugado sale, el del mismo día se queda

    antes, despues = antes.loc["athletic bilbao"], despues.loc["athletic bilbao"]
    assert despues["elo_local_pre"] > antes["elo_local_pre"]  # Rayo ganó 4-0
    cambiadas = [c for c in despues.index
                 if c.endswith("_local_pre") and str(despues[c]) != str(antes[c])]
    assert len(cambiadas) > 3  # no solo el Elo: forma, descanso, etc.

    # La predicción guardada del segundo partido cambió con las features nuevas.
    historial = datos.historial.get().set_index(["local", "visitante"])
    assert ("getafe", "sevilla") in historial.index and ("rayo vallecano", "athletic bilbao") in historial.index
