from datetime import date

import pandas as pd
from fastapi import FastAPI, Depends, HTTPException

from football_project.api.deps import (
    get_analyst,
    get_llm_client,
    get_next_matches_repository,
    get_predictor,
    get_repository,
)
from football_project.api.schemas import (
    AnalyzeBetsIn,
    AnalyzeQuestionIn,
    ChatIn,
    ChatOut,
    PredictIn,
)
from football_project.genai.agent import FootballAgent
from football_project.ml.contracts.contracts import MatchPrediction, MatchRequest


def _clean_records(df: pd.DataFrame) -> list[dict]:
    return [
        {k: (None if pd.isna(v) else v) for k, v in row.items()}
        for row in df.to_dict(orient="records")
    ]


def _row_to_match_request(row: pd.Series, feature_columns: list[str]) -> MatchRequest:
    features = {
        c: (None if pd.isna(row[c]) else row[c])
        for c in feature_columns
        if c in row.index
    }
    return MatchRequest(**features)


def _to_date(value) -> date:
    return pd.to_datetime(value).date()


def create_app() -> FastAPI:
    app = FastAPI(title="LaLiga_Insights", version="0.1.0")

    @app.get("/", tags=["health"])
    @app.get("/health", tags=["health"])
    def health():
        return {"status": "ok"}

    @app.get("/metrics", tags=["data"])
    def metrics(repository=Depends(get_repository)):
        """Resumen del dataset cargado en el repositorio."""
        df = repository.get_all()
        return {"filas": int(len(df)), "columnas": list(df.columns)}

    @app.get("/matches/{local}/{visitante}", tags=["data"])
    def get_match(
        local: str, visitante: str, fecha: str, repository=Depends(get_repository)
    ):
        """Devuelve un partido histórico del repositorio."""
        try:
            row = repository.get_match(local, visitante, fecha)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=404, detail=str(exc))
        return {k: (None if pd.isna(v) else v) for k, v in row.to_dict().items()}

    @app.post("/predict", response_model=MatchPrediction, tags=["ml"])
    def predict(payload: PredictIn, predictor=Depends(get_predictor)):
        """Predicción 1X2 de un partido con sus probabilidades."""
        try:
            return predictor.predict_request(
                payload.features, payload.local, payload.visitante, payload.fecha
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/next-matches", tags=["next-matches"])
    def next_matches(repo=Depends(get_next_matches_repository)):
        """Devuelve los próximos partidos de LaLiga"""
        try:
            df = repo.get()
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc))
        return {"partidos": _clean_records(df)}

    @app.post(
        "/next-matches/predict",
        response_model=list[MatchPrediction],
        tags=["ml"],
    )
    def predict_next_matches(
        limite: int | None = None,
        predictor=Depends(get_predictor),
        repo=Depends(get_next_matches_repository),
    ):
        """Predice 1X2 para todos los próximos partidos disponibles."""
        try:
            df = repo.get(limite=limite)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

        feature_columns = predictor.predictor.manifest["feature_columns"]
        results: list[MatchPrediction] = []
        for _, row in df.iterrows():
            request = _row_to_match_request(row, feature_columns)
            pred = predictor.predict_request(
                request,
                str(row["equipo_local"]),
                str(row["equipo_visitante"]),
                _to_date(row["fecha_partido"]),
            )
            results.append(pred)
        return results

    def _next_match_row(payload: dict, repo) -> pd.Series:
        """Busca un próximo partido por identidad (local, visitante, fecha)."""
        try:
            df = repo.get()
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc))
        fecha = str(payload.get("fecha", ""))
        match = df[
            (df["equipo_local"].astype(str) == str(payload.get("local", "")))
            & (df["equipo_visitante"].astype(str) == str(payload.get("visitante", "")))
            & (df["fecha_partido"].astype(str).str.startswith(fecha))
        ]
        if match.empty:
            raise HTTPException(status_code=404, detail="Partido no encontrado en próximos partidos")
        return match.iloc[0]

    def _next_match_prediction(payload: dict, predictor, repo):
        """Devuelve (row, request, prediction) de un próximo partido."""
        row = _next_match_row(payload, repo)
        feature_columns = predictor.predictor.manifest["feature_columns"]
        request = _row_to_match_request(row, feature_columns)
        try:
            prediction = predictor.predict_request(
                request,
                str(row["equipo_local"]),
                str(row["equipo_visitante"]),
                _to_date(row["fecha_partido"]),
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        return row, request, prediction

    @app.post("/next-matches/analyze", tags=["genai"])
    def analyze_next_match(
        payload: dict,
        predictor=Depends(get_predictor),
        analyst=Depends(get_analyst),
        repo=Depends(get_next_matches_repository),
    ):
        """Predicción del modelo + análisis LLM de un próximo partido por identidad."""
        _, request, prediction = _next_match_prediction(payload, predictor, repo)
        analisis = analyst.analyze_match(request, prediction)
        return {"prediction": prediction, "analisis": analisis}

    @app.post("/next-matches/bets", tags=["genai"])
    def bets_next_match(
        payload: dict,
        predictor=Depends(get_predictor),
        analyst=Depends(get_analyst),
        repo=Depends(get_next_matches_repository),
    ):
        """Apuestas LLM (1X2 / doble oportunidad) de un próximo partido por identidad."""
        _, request, prediction = _next_match_prediction(payload, predictor, repo)
        analisis = analyst.analyze_match_bets(prediction)
        return {"prediction": prediction, "analisis": analisis}

    @app.post("/analyze", tags=["genai"])
    def analyze(
        payload: PredictIn,
        predictor=Depends(get_predictor),
        analyst=Depends(get_analyst),
    ):
        """Predicción del modelo más análisis textual del analista (analyze_match)."""
        try:
            prediction = predictor.predict_request(
                payload.features, payload.local, payload.visitante, payload.fecha
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        analisis = analyst.analyze_match(payload.features, prediction)
        return {"prediction": prediction, "analisis": analisis}

    @app.post("/analyze/bets", tags=["genai"])
    def analyze_bets(payload: AnalyzeBetsIn, analyst=Depends(get_analyst)):
        """Estrategias de apuestas 1X2 / doble oportunidad (analyze_match_bets)."""
        prediction = MatchPrediction(**payload.prediction)
        return {"analisis": analyst.analyze_match_bets(prediction)}

    @app.post("/analyze/question", tags=["genai"])
    def answer_question(payload: AnalyzeQuestionIn, analyst=Depends(get_analyst)):
        """Respuesta a una pregunta sobre un partido (answer_question_match)."""
        match_data = MatchRequest(**payload.match_data)
        prediction = MatchPrediction(**payload.prediction)
        return {
            "respuesta": analyst.answer_question_match(
                match_data, prediction, payload.question
            )
        }

    @app.post("/chat", response_model=ChatOut, tags=["genai"])
    def chat(
        payload: ChatIn,
        repository=Depends(get_repository),
        predictor=Depends(get_predictor),
        next_repo=Depends(get_next_matches_repository),
        llm=Depends(get_llm_client),
    ):
        """Mantener conversación libre con el agente de fútbol (usa FootballAgent + tools)."""
        agent = FootballAgent(
            llm=llm,
            repository=repository,
            predictor=predictor,
            next_repository=next_repo,
        )
        messages = [m.model_dump() for m in payload.messages]
        if not messages:
            return {"response": "No enviaste ningún mensaje."}
        # El historial previo va al agente; el último es el mensaje de usuario actual.
        agent.history = messages[:-1]
        current = messages[-1]["content"]
        response = agent.chat(current)
        return {"response": response}

    return app


app = create_app()
