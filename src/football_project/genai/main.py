from football_project.genai.agent import FootballAgent
from football_project.genai.client import LLMClient
from football_project.ml_1x2.predictor import cargar_predictor
from football_project.repositories.factory import create_datos


def build_agent() -> FootballAgent:
    datos = create_datos()
    predictor = cargar_predictor(datos)
    return FootballAgent(
        llm=LLMClient(),
        repository=datos.features,
        predictor=predictor,
        next_repository=datos.proximos,
    )


def main() -> None:
    agent = build_agent()
    print("Asistente de análisis de fútbol listo. Escribe 'salir' para terminar.")
    while True:
        try:
            user_input = input("Tú: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not user_input:
            continue
        if user_input.lower() in {"salir", "exit", "quit"}:
            break
        response = agent.chat(user_input)
        print(f"Asistente: {response}")


if __name__ == "__main__":
    main()
