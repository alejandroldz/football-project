from datetime import date
from contextlib import asynccontextmanager
from asyncio import to_thread
from threading import Lock

from football_project.analitica.cache import Cache

import pandas as pd
from fastapi import FastAPI, Depends, HTTPException

from football_project.analitica import analytics
from football_project.api import history as history_stats
from football_project.api.deps import (
    get_analyst,
    get_goals_manifest,
    get_calendario,
    get_datos,
    get_hoy,
    get_goals_predictor,
    get_goals_predictor_or_none,
    get_llm_client,
    get_next_matches_repository,
    get_prediction_history_repository,
    get_predictor,
    get_raw_repository,
    predictor_de,
    get_repository,
)
from football_project.api.schemas import (
    AnalyzeBetsIn,
    AnalyzeQuestionIn,
    ChatIn,
    ChatOut,
    GoalsPredictIn,
    PredictIn,
)
from football_project.genai.agent import FootballAgent
from football_project.genai.football_analyst import FootballAnalyst
from football_project.genai.client import LLMError, LLM_UNAVAILABLE
from football_project.ml_1x2.contracts.contracts import MatchPrediction, MatchRequest
from football_project.ml_goals.contracts.contracts import GoalsPrediction, GoalsRequest
from football_project.ml_liga import cache as liga_cache


def _clean_records(df: pd.DataFrame) -> list[dict]:
    return [
        {k: (None if pd.isna(v) else v) for k, v in row.items()}
        for row in df.to_dict(orient="records")
    ]


def _row_to_match_request(row: pd.Series, feature_columns: list[str], schema=MatchRequest):
    features = {
        c: (None if pd.isna(row[c]) else row[c])
        for c in feature_columns
        if c in row.index
    }
    return schema(**features)


def _with_analysis(prediction, analyze, *args):
    try:
        analysis = analyze(*args)
    except LLMError:
        analysis = LLM_UNAVAILABLE
    return {"prediction": prediction, "analisis": analysis}


def _require_analysis(analyze, *args):
    try:
        return analyze(*args)
    except LLMError as exc:
        raise HTTPException(status_code=503, detail=LLM_UNAVAILABLE) from exc


def _to_date(value) -> date:
    return pd.to_datetime(value).date()


def create_app(datos, llm, calendario=None) -> FastAPI:
    """La API. `datos` (repositorios), `llm` y `calendario` los compone api/main; aquí solo se usan."""
    analisis = Cache()
    simulaciones = liga_cache.Simulaciones(analisis)
    _history, summary = analisis.history, analisis.summary

    @asynccontextmanager
    async def lifespan(app):
        precargar = app.dependency_overrides.get(get_predictor)
        await to_thread(precargar) if precargar else await to_thread(predictor_de, app)
        yield

    app = FastAPI(title="LaLiga_Insights", version="0.1.0", lifespan=lifespan)
    app.state.datos = datos
    app.state.modelos_lock = Lock()
    app.state.llm = llm
    app.state.analyst = FootballAnalyst(llm)
    app.state.calendario = calendario
    app.state.analisis = analisis  # cachés de esta app: otra create_app no las comparte
    app.state.simulaciones = simulaciones

    @app.get("/", tags=["health"])
    @app.get("/health", tags=["health"])
    def health(datos=Depends(get_datos)):
        version = getattr(datos, "version_publicada", None)
        return {"status": "ok", "version": version} if version else {"status": "ok"}

    @app.get("/metrics", tags=["data"])
    def metrics(repository=Depends(get_repository)):
        """Resumen del dataset cargado en el repositorio."""
        return summary(repository, "metrics")

    # -------------------------------------------------------------------------
    # Analítica (clasificación, equipos, liga, modelo)
    # -------------------------------------------------------------------------

    @app.get("/seasons", tags=["analytics"])
    def seasons(repository=Depends(get_repository)):
        """Temporadas disponibles con número de partidos y rango de fechas."""
        return summary(repository, "seasons")

    @app.get("/teams", tags=["analytics"])
    def teams(repository=Depends(get_repository)):
        """Catálogo de equipos con temporadas disputadas y rango de fechas."""
        return {"equipos": analytics.teams_index(_history(repository))}

    @app.get("/league/overview", tags=["analytics"])
    def league_overview(repository=Depends(get_repository)):
        """KPIs globales, evolución por temporada y ranking Elo."""
        return summary(repository, "overview")

    @app.get("/standings", tags=["analytics"])
    def standings(temporada: str | None = None, repository=Depends(get_repository)):
        """Clasificación calculada de una temporada (por defecto la última)."""
        df = _history(repository)
        season = temporada or analytics.latest_season(df)
        try:
            return analytics.standings(df, season)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @app.get("/standings/evolution", tags=["analytics"])
    def standings_evolution(
        temporada: str | None = None, repository=Depends(get_repository)
    ):
        """Evolución de la posición de cada equipo jornada a jornada."""
        df = _history(repository)
        season = temporada or analytics.latest_season(df)
        try:
            return analytics.standings_evolution(df, season)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @app.get("/teams/{equipo}/profile", tags=["analytics"])
    def team_profile(
        equipo: str,
        temporada: str | None = None,
        ultimos: int = 12,
        repository=Depends(get_repository),
    ):
        """Perfil de un equipo: resumen, partidos, splits y radar vs la liga."""
        df = _history(repository)
        season = temporada or analytics.latest_season(df)
        try:
            return analytics.team_profile(df, equipo, season, ultimos=ultimos)
        except KeyError:
            seasons_team = df[
                (df["equipo_local"] == equipo) | (df["equipo_visitante"] == equipo)
            ]["temporada"]
            if seasons_team.empty:
                raise HTTPException(
                    status_code=404, detail=f"Equipo no encontrado: {equipo}"
                )
            season = sorted(seasons_team.unique())[-1]
            return analytics.team_profile(df, equipo, season, ultimos=ultimos)

    @app.get("/teams/{equipo}/elo-history", tags=["analytics"])
    def team_elo_history(equipo: str, repository=Depends(get_repository)):
        """Serie histórica de Elo pre-partido de un equipo."""
        return {"equipo": equipo, "historial": analytics.elo_history(_history(repository), equipo)}

    @app.get("/h2h/{local}/{visitante}", tags=["analytics"])
    def head_to_head(
        local: str, visitante: str, repository=Depends(get_repository)
    ):
        """Historial de enfrentamientos directos entre dos equipos."""
        return analytics.head_to_head(_history(repository), local, visitante)

    @app.get("/model/info", tags=["ml"])
    def model_info(predictor=Depends(get_predictor)):
        """Metadatos del modelo: métricas, parámetros e importancias."""
        return analytics.model_info(predictor)

    @app.get("/model/goals/info", tags=["goals"])
    def goals_model_info(manifest=Depends(get_goals_manifest)):
        return manifest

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

        feature_columns = predictor.manifest["feature_columns"]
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

    @app.post("/predict/goals", response_model=GoalsPrediction, tags=["goals"])
    def predict_goals(payload: GoalsPredictIn, predictor=Depends(get_goals_predictor)):
        """Goles esperados, marcadores probables y más/menos goles de un partido."""
        try:
            return predictor.predict_request(
                payload.features, payload.local, payload.visitante, payload.fecha
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @app.post(
        "/next-matches/goals",
        response_model=list[GoalsPrediction],
        tags=["goals"],
    )
    def predict_next_matches_goals(
        limite: int | None = None,
        predictor=Depends(get_goals_predictor),
        repo=Depends(get_next_matches_repository),
    ):
        """Predice goles (marcadores, más/menos) para los próximos partidos."""
        try:
            df = repo.get(limite=limite)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

        feature_columns = predictor.feature_columns
        results: list[GoalsPrediction] = []
        for _, row in df.iterrows():
            try:
                request = _row_to_match_request(row, feature_columns, GoalsRequest)
                results.append(
                    predictor.predict_request(
                        request,
                        str(row["equipo_local"]),
                        str(row["equipo_visitante"]),
                        _to_date(row["fecha_partido"]),
                    )
                )
            except ValueError:
                continue  # un partido incompleto no rompe el resto
        return results

    @app.get("/simulation/season", tags=["simulation"])
    def season_simulation(
        n: int = 100_000,
        predictor=Depends(get_goals_predictor),
        repository=Depends(get_repository),
        raw=Depends(get_raw_repository),
        calendario=Depends(get_calendario),
        hoy=Depends(get_hoy),
    ):
        """Montecarlo de lo que queda de liga con el calendario real y el modelo de goles."""
        n = max(1_000, min(n, liga_cache.MAX_SIMULACIONES))
        try:
            return simulaciones.simulacion(repository, raw, predictor, n, calendario, hoy)
        except Exception as exc:
            raise HTTPException(status_code=503, detail=f"Simulación no disponible: {exc}") from exc

    @app.get("/history", tags=["history"])
    def prediction_history(
        desde: date | None = None,
        hasta: date | None = None,
        history_repo=Depends(get_prediction_history_repository),
        repository=Depends(get_repository),
    ):
        """Historial de predicciones con el resultado real y datos de los partidos."""
        df = history_stats.resolver(history_repo.get(desde, hasta), _history(repository))
        return {"partidos": history_stats.registros(df), "resumen": history_stats.resumen(df)}

    @app.post("/next-matches/summary", tags=["next-matches"])
    def next_matches_summary(
        limite: int | None = None,
        predictor=Depends(get_predictor),
        repo=Depends(get_next_matches_repository),
    ):
        """Próxima jornada: fixtures, predicciones 1X2 y KPIs agregados."""
        try:
            df = repo.get(limite=limite)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

        feature_columns = predictor.manifest["feature_columns"]
        predictions: list[MatchPrediction] = []
        for _, row in df.iterrows():
            request = _row_to_match_request(row, feature_columns)
            try:
                predictions.append(
                    predictor.predict_request(
                        request,
                        str(row["equipo_local"]),
                        str(row["equipo_visitante"]),
                        _to_date(row["fecha_partido"]),
                    )
                )
            except ValueError:
                continue
        return analytics.next_matches_summary(df, predictions)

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
        feature_columns = predictor.manifest["feature_columns"]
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
        return _with_analysis(prediction, analyst.analyze_match, request, prediction)

    @app.post("/next-matches/bets", tags=["genai"])
    def bets_next_match(
        payload: dict,
        predictor=Depends(get_predictor),
        analyst=Depends(get_analyst),
        repo=Depends(get_next_matches_repository),
    ):
        """Apuestas LLM (1X2 / doble oportunidad) de un próximo partido por identidad."""
        _, request, prediction = _next_match_prediction(payload, predictor, repo)
        return _with_analysis(prediction, analyst.analyze_match_bets, prediction)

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
        return _with_analysis(prediction, analyst.analyze_match, payload.features, prediction)

    @app.post("/analyze/bets", tags=["genai"])
    def analyze_bets(payload: AnalyzeBetsIn, analyst=Depends(get_analyst)):
        """Estrategias de apuestas 1X2 / doble oportunidad (analyze_match_bets)."""
        prediction = MatchPrediction(**payload.prediction)
        return {"analisis": _require_analysis(analyst.analyze_match_bets, prediction)}

    @app.post("/analyze/question", tags=["genai"])
    def answer_question(payload: AnalyzeQuestionIn, analyst=Depends(get_analyst)):
        """Respuesta a una pregunta sobre un partido (answer_question_match)."""
        match_data = MatchRequest(**payload.match_data)
        prediction = MatchPrediction(**payload.prediction)
        return {
            "respuesta": _require_analysis(
                analyst.answer_question_match, match_data, prediction, payload.question
            )
        }

    @app.post("/chat", response_model=ChatOut, tags=["genai"])
    def chat(
        payload: ChatIn,
        repository=Depends(get_repository),
        predictor=Depends(get_predictor),
        next_repo=Depends(get_next_matches_repository),
        llm=Depends(get_llm_client),
        goals_predictor=Depends(get_goals_predictor_or_none),
        history_repo=Depends(get_prediction_history_repository),
    ):
        """Mantener conversación libre con el agente de fútbol (usa FootballAgent + tools)."""
        agent = FootballAgent(
            llm=llm,
            repository=repository,
            predictor=predictor,
            next_repository=next_repo,
            goals_predictor=goals_predictor,
            history_repository=history_repo,
        )
        messages = [m.model_dump() for m in payload.messages]
        if not messages:
            return {"response": "No enviaste ningún mensaje."}
        # El historial previo va al agente; el último es el mensaje de usuario actual.
        agent.history = messages[:-1]
        current = messages[-1]["content"]
        response = _require_analysis(agent.chat, current)
        return {"response": response}

    return app


