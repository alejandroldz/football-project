from football_project.genai.client import LLMClient
from football_project.ml_1x2.contracts.contracts import MatchRequest, MatchPrediction

class FootballAnalyst:

    def __init__(self, llm: LLMClient | None = None):
        self.llm = llm or LLMClient()

    def analyze_match(self, match_data: MatchRequest, prediction: MatchPrediction ) -> str:

        messages = [
            {
                "role": "system",
                "content": """
                Eres un analista profesional de fútbol especializado
                en LaLiga.

                No inventes estadísticas ni probabilidades.
                Diferencia datos objetivos de interpretaciones.
                Escribe unicamente un parrafo conciso y claro, con análisis con los datos
                """
            },
            {
                "role": "user",
                "content": f"""
                Analiza el siguiente partido:

                Partido: {match_data.model_dump()}

                Predicción: {prediction.model_dump()}

                Incluye forma reciente, rendimiento ofensivo,
                rendimiento defensivo, probabilidades 1X2
                y conclusión. La respuesta debe ser resumida y clara.
                """
            }
        ]

        return self.llm.generate(messages)
    
    def analyze_match_bets(self, prediction: MatchPrediction) -> str:
        messages = [
            {
                "role": "system",
                "content": """
                Eres un tipster profesional de fútbol especializado
                en LaLiga. Realiza sugerencias de apuestas basadas en predicciones 1X2.
                Menciona unicamente apuestas de 1X2 y doble oportunidad

                No inventes estadísticas ni probabilidades.
                Diferencia datos objetivos de interpretaciones.
                Escribe unicamente un parrafo conciso y claro, con estrategias de apuestas y cuotas asumibles.
                """
            },
            {
                "role": "user",
                "content": f"""
                Dadas las siguientes predicciones 1X2, 
                proporciona estrategias de apuestas y cuotas asumibles:

                Predicción: {prediction.model_dump()}
                """
            }
        ]

        return self.llm.generate(messages)
    
    def answer_question_match(self, match_data: MatchRequest, prediction: MatchPrediction, question: str) -> str:
        messages = [
            {
                "role": "system",
                "content": """
                Eres un analista profesional de fútbol especializado
                en LaLiga. Responde preguntas sobre partidos de fútbol
                basándote en datos objetivos y análisis de rendimiento.
                """
            },
            {
                "role": "user",
                "content": f"""
                Dadas las siguientes predicciones y datos del partido, responde a la pregunta planteada, en un solo párrafo:
                
                Partido: {match_data.model_dump()}
                Predicción: {prediction.model_dump()}
                Pregunta: {question}
                """
            }
        ]

        return self.llm.generate(messages)