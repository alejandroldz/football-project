from __future__ import annotations

import unicodedata
from math import exp, factorial
from typing import Any

_MAX_GOLES = 10


def _norm(texto: object) -> str:
    sin_tildes = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return sin_tildes.lower().strip()


def _poisson(media: float) -> list[float]:
    return [exp(-media) * media**k / factorial(k) for k in range(_MAX_GOLES + 1)]


class LiveTools:
    """Estima un partido en juego: predicción previa guardada + minuto y marcador que da el usuario."""

    def __init__(self, history_repository):
        self.history_repository = history_repository

    def _prediccion_previa(self, local: str, visitante: str):
        df = self.history_repository.get()
        if df.empty:
            return None
        coincide = df["local"].map(_norm).str.contains(_norm(local), regex=False) & df[
            "visitante"
        ].map(_norm).str.contains(_norm(visitante), regex=False)
        filas = df[coincide].sort_values("fecha")
        return None if filas.empty else filas.iloc[-1]

    def estimar_partido_en_vivo(
        self,
        local: str,
        visitante: str,
        minuto: int,
        goles_local: int,
        goles_visitante: int,
        resultado_que_vale: str | None = None,
        cashout: float | None = None,
        ganancia_maxima: float | None = None,
    ) -> dict[str, Any]:
        fila = self._prediccion_previa(local, visitante)
        if fila is None:
            return {"error": "No hay predicción previa guardada de ese partido."}
        minuto = max(0, min(int(minuto), 90))
        resto = (90 - minuto) / 90
        pl = _poisson(float(fila["goles_esperados_local"]) * resto)
        pv = _poisson(float(fila["goles_esperados_visitante"]) * resto)
        final = {"1": 0.0, "X": 0.0, "2": 0.0}
        for i, a in enumerate(pl):
            for j, b in enumerate(pv):
                dif = int(goles_local) + i - (int(goles_visitante) + j)
                final["1" if dif > 0 else "X" if dif == 0 else "2"] += a * b
        resultado = {
            "partido": f"{fila['local']} - {fila['visitante']}",
            "fecha": str(fila["fecha"]),
            "prediccion_previa": {
                "1": float(fila["probabilidad_local"]),
                "X": float(fila["probabilidad_empate"]),
                "2": float(fila["probabilidad_visitante"]),
            },
            "goles_esperados_previos": [
                float(fila["goles_esperados_local"]),
                float(fila["goles_esperados_visitante"]),
            ],
            "minuto": minuto,
            "marcador": f"{int(goles_local)}-{int(goles_visitante)}",
            "probabilidad_final_estimada": {k: round(v, 3) for k, v in final.items()},
            "metodo": "goles esperados previos escalados al tiempo restante; sin datos en vivo (rojas, ritmo, lesiones)",
        }
        if resultado_que_vale:
            valen = resultado_que_vale.upper()
            p = sum(v for k, v in final.items() if k in valen)
            resultado["probabilidad_de_ganar_la_apuesta"] = round(p, 3)
            if ganancia_maxima is not None and cashout is not None:
                resultado["valor_esperado_aguantar"] = round(p * float(ganancia_maxima), 2)
                resultado["cashout"] = float(cashout)
        return resultado


LIVE_TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "estimar_partido_en_vivo",
            "description": (
                "Partido en juego: usa la predicción previa guardada y el minuto y marcador que "
                "da el usuario (acéptalos como ciertos) para estimar la probabilidad del resultado "
                "final. Con resultado_que_vale ('1', 'X', '2', '1X', 'X2', '12'), cashout y "
                "ganancia_maxima compara el valor esperado de aguantar frente al cashout."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "local": {"type": "string"},
                    "visitante": {"type": "string"},
                    "minuto": {"type": "integer"},
                    "goles_local": {"type": "integer"},
                    "goles_visitante": {"type": "integer"},
                    "resultado_que_vale": {"type": "string"},
                    "cashout": {"type": "number"},
                    "ganancia_maxima": {"type": "number"},
                },
                "required": ["local", "visitante", "minuto", "goles_local", "goles_visitante"],
            },
        },
    },
]
