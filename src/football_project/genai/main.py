from pathlib import Path

from football_project.genai.agent import FootballAgent
from football_project.genai.client import LLMClient
from football_project.ml_1x2.predictor import Predictor
from football_project.repositories.factory import (
    create_next_matches_repository,
    create_repository,
)


def build_agent() -> FootballAgent:
    root = Path.cwd()
    repository = create_repository(path=root / "data" / "processed" / "laliga_features.csv")
    next_repository = create_next_matches_repository(base_dir=root / "data" / "next")
    predictor = Predictor(
        model_path=root / "models" / "model.joblib",
        manifest_path=root / "models" / "manifest.json",
    )
    return FootballAgent(
        llm=LLMClient(),
        repository=repository,
        predictor=predictor,
        next_repository=next_repository,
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
