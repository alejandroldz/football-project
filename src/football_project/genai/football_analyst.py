from football_project.genai.client import LLMClient
from football_project.ml.contracts.contracts import MatchRequest, MatchPrediction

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
                Si no hay información suficiente, indícalo claramente.
                Si el alcance de la pregunta es demasiado amplio, solicita más detalles.
                Si la pregunta no es relevante para el análisis de fútbol, indícalo y no respondas.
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
                y conclusión.
                """
            }
        ]

        return self.llm.generate(messages)