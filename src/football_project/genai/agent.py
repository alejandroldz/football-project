from __future__ import annotations

import json
import uuid
from typing import Any

from football_project.genai.client import LLMClient
from football_project.genai.interfaces.llm_provider import LLMProvider
from football_project.genai.tools.advanced_tools import (
    ADVANCED_TOOL_DEFINITIONS,
    AdvancedTools,
)
from football_project.genai.tools.data_tools import DATA_TOOL_DEFINITIONS, DataTools
from football_project.genai.tools.goals_tools import GOALS_TOOL_DEFINITIONS, GoalsTools
from football_project.genai.tools.insight_tools import INSIGHT_TOOL_DEFINITIONS, InsightTools
from football_project.genai.tools.live_tools import LIVE_TOOL_DEFINITIONS, LiveTools
from football_project.genai.tools.prediction_tools import (
    PREDICTION_TOOL_DEFINITIONS,
    PredictionTools,
)
from football_project.repositories.interfaces.match_repository import MatchRepository
from football_project.repositories.interfaces.next_matches_repository import (
    NextMatchesRepository,
)


class FootballAgent:
    def __init__(
        self,
        llm: LLMClient | None = None,
        provider: LLMProvider | None = None,
        repository: MatchRepository | None = None,
        predictor=None,
        next_repository: NextMatchesRepository | None = None,
        goals_predictor=None,
        history_repository=None,
        max_iterations: int = 8,
        system_prompt: str | None = None,
    ):
        self.llm = llm or LLMClient(provider=provider)
        self.repository = repository
        self.predictor = predictor
        self.next_repository = next_repository
        self.max_iterations = max_iterations
        self.history: list[dict] = []
        self.system_prompt = system_prompt or (
            "Eres un asistente conversacional de análisis de fútbol de LaLiga. "
            "REGLA OBLIGATORIA: antes de responder sobre cualquier temporada, equipo, "
            "estadística o resultado, verifica primero que los datos existen usando las "
            "herramientas disponibles. Nunca asumas qué "
            "temporada es la actual ni des por sentado que un equipo pertenece a una "
            "temporada sin consultarlo primero. Para preguntas basadas en datos debes "
            "invocar al menos una herramienta antes de responder. "
            "Si una herramienta devuelve 0 resultados, comunícalo explícitamente y no "
            "asumas información. Usa las herramientas disponibles para obtener datos "
            "reales y predicciones. No inventes estadísticas, resultados ni "
            "probabilidades. Diferencia datos históricos, estadísticas calculadas y "
            "predicciones. Si falta información, indícalo y pide aclaraciones. No escribas "
            "textos extensos. Sé conciso. Al analizar un próximo partido usa "
            "predict_match_full: trae el 1X2 y los goles a la vez, y razona con ambos "
            "(por ejemplo, favorito claro pero partido de pocos goles). "
            "Si el usuario cuenta un partido en juego (minuto, marcador, apuesta, cashout), "
            "acepta esos datos como ciertos: no tienes datos en vivo y no hace falta. Llama a "
            "estimar_partido_en_vivo y responde con una recomendación clara y razonada, como "
            "lo haría una persona con criterio: qué dice la predicción previa, probabilidad "
            "actual de que se cumpla su apuesta, valor esperado de aguantar frente al cashout, "
            "y qué harías tú. No te niegues ni derives a otra fuente. Cierra con un aviso "
            "de una frase: es una estimación sin datos en vivo y apostar tiene riesgo. "
            "Nunca menciones nombres internos de herramientas, funciones ni parámetros "
            "(por ejemplo predict_match_full o estimar_partido_en_vivo): describe lo que "
            "has consultado con palabras normales. "
            "Para los resultados usa 1/X/2 o local/empate/visitante, nunca H, D o A."
        )

        self.data_tools = DataTools(repository) if repository is not None else None
        self.prediction_tools = (
            PredictionTools(predictor, next_repository) if predictor is not None else None
        )
        self.goals_tools = (
            GoalsTools(goals_predictor, next_repository)
            if goals_predictor is not None and next_repository is not None
            else None
        )
        self.insight_tools = (
            InsightTools(self.prediction_tools, self.goals_tools)
            if self.prediction_tools is not None and self.goals_tools is not None
            else None
        )
        self.advanced_tools = (
            AdvancedTools(repository) if repository is not None else None
        )
        self.live_tools = LiveTools(history_repository) if history_repository is not None else None
        self.tool_functions = self._build_tool_functions()
        self.tool_definitions = (
            DATA_TOOL_DEFINITIONS
            + PREDICTION_TOOL_DEFINITIONS
            + (GOALS_TOOL_DEFINITIONS if self.goals_tools is not None else [])
            + (INSIGHT_TOOL_DEFINITIONS if self.insight_tools is not None else [])
            + (LIVE_TOOL_DEFINITIONS if self.live_tools is not None else [])
            + ADVANCED_TOOL_DEFINITIONS
        )

    def _build_tool_functions(self) -> dict[str, Any]:
        functions: dict[str, Any] = {}
        if self.data_tools is not None:
            functions.update(
                {
                    "get_dataset_info": self.data_tools.get_dataset_info,
                    "query_matches": self.data_tools.query_matches,
                    "get_team_stats": self.data_tools.get_team_stats,
                    "compare_teams": self.data_tools.compare_teams,
                    "get_head_to_head": self.data_tools.get_head_to_head,
                    "get_team_matches": self.data_tools.get_team_matches,
                }
            )
        if self.prediction_tools is not None:
            functions.update(
                {
                    "get_model_metrics": self.prediction_tools.get_model_metrics,
                    "predict_match": self.prediction_tools.predict_match,
                    "evaluate_predictions": lambda **kwargs: self.prediction_tools.evaluate_predictions(
                        self.repository, **kwargs
                    ),
                    "list_next_matches": self.prediction_tools.list_next_matches,
                }
            )
        if self.goals_tools is not None:
            functions.update(
                {
                    "predict_goals": self.goals_tools.predict_goals,
                    "list_next_matches_goals": self.goals_tools.list_next_matches_goals,
                }
            )
        if self.insight_tools is not None:
            functions.update(
                {
                    "predict_match_full": self.insight_tools.predict_match_full,
                }
            )
        if self.live_tools is not None:
            functions["estimar_partido_en_vivo"] = self.live_tools.estimar_partido_en_vivo
        if self.advanced_tools is not None:
            functions.update(
                {
                    "get_clasificacion": self.advanced_tools.get_clasificacion,
                    "get_temporadas_disponibles": self.advanced_tools.get_temporadas_disponibles,
                    "get_clasificacion_casa": self.advanced_tools.get_clasificacion_casa,
                    "get_clasificacion_fuera": self.advanced_tools.get_clasificacion_fuera,
                    "get_team_stats_extended": self.advanced_tools.get_team_stats_extended,
                    "get_formulario": self.advanced_tools.get_formulario,
                    "get_head_to_head": self.advanced_tools.get_head_to_head,
                    "get_trend_goles": self.advanced_tools.get_trend_goles,
                    "get_over_under_stats": self.advanced_tools.get_over_under_stats,
                    "get_ambos_marcan_stats": self.advanced_tools.get_ambos_marcan_stats,
                    "get_porteria_cero_stats": self.advanced_tools.get_porteria_cero_stats,
                    "get_resultado_1x2_distribucion": self.advanced_tools.get_resultado_1x2_distribucion,
                    "get_xg_stats": self.advanced_tools.get_xg_stats,
                    "get_tiros_stats": self.advanced_tools.get_tiros_stats,
                    "get_tarjetas_stats": self.advanced_tools.get_tarjetas_stats,
                    "get_corners_stats": self.advanced_tools.get_corners_stats,
                    "compare_teams_extended": self.advanced_tools.compare_teams_extended,
                    "get_resumen_liga": self.advanced_tools.get_resumen_liga,
                    "get_top_equipos_por_metrica": self.advanced_tools.get_top_equipos_por_metrica,
                    "get_peores_equipos_por_metrica": self.advanced_tools.get_peores_equipos_por_metrica,
                }
            )
        return functions

    def _messages(self, user_message: str | None = None) -> list[dict]:
        messages = [{"role": "system", "content": self.system_prompt}]
        messages.extend(self.history)
        if user_message is not None:
            messages.append({"role": "user", "content": user_message})
        return messages

    def chat(self, user_message: str) -> str:
        self.history.append({"role": "user", "content": user_message})
        for _ in range(self.max_iterations):
            response = self.llm.generate_with_tools(
                self._messages(), tools=self.tool_definitions
            )
            tool_calls = response.get("tool_calls") or []
            if not tool_calls:
                content = response.get("content") or ""
                self.history.append({"role": "assistant", "content": content})
                return content

            assistant_tool_calls = []
            for tc in tool_calls:
                tc_id = tc.get("id") or f"call_{uuid.uuid4().hex}"
                tc["id"] = tc_id
                assistant_tool_calls.append(
                    {
                        "id": tc_id,
                        "type": "function",
                        "function": {
                            "name": tc["name"],
                            "arguments": json.dumps(tc.get("arguments", {}) or {}),
                        },
                    }
                )
            self.history.append(
                {
                    "role": "assistant",
                    "content": response.get("content"),
                    "tool_calls": assistant_tool_calls,
                }
            )

            for tc in tool_calls:
                name = tc["name"]
                args = tc.get("arguments", {}) or {}
                func = self.tool_functions.get(name)
                if func is None:
                    result = {"error": f"Herramienta no disponible: {name}"}
                else:
                    try:
                        result = func(**args)
                    except Exception as exc:
                        result = {"error": str(exc)}
                self.history.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc["id"],
                        "name": name,
                        "content": json.dumps(result, default=str, ensure_ascii=False),
                    }
                )
        # max iterations reached
        fallback = "No se pudo completar la respuesta en el límite de iteraciones."
        self.history.append({"role": "assistant", "content": fallback})
        return fallback

    def ask(self, user_message: str) -> str:
        return self.chat(user_message)

    def run(self, user_message: str) -> str:
        return self.chat(user_message)

    def reset(self) -> None:
        self.history = []

    # alias for compatibility
    def send(self, user_message: str) -> str:
        return self.chat(user_message)


Agent = FootballAgent
ConversationalAgent = FootballAgent
FootballAnalystAgent = FootballAgent
