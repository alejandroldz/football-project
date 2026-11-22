# Football Project

[![CI](https://github.com/alejandroldz/football-project/actions/workflows/ci.yml/badge.svg)](https://github.com/alejandroldz/football-project/actions/workflows/ci.yml)

Pipeline para descargar partidos de LaLiga, calcular variables históricas y
predecir el resultado 1X2.

## Datos

La fuente principal es [Football-Data.co.uk](https://www.football-data.co.uk/).
Los datos de xG pueden completarse con [Understat](https://understat.com/).

**Licencia:** los datos provienen de fuentes públicas de terceros. Respeta los términos de uso de cada proveedor antes de usarlos en un proyecto público o comercial.

Si ya existen datos, el dataset se descarga de manera incremental por defecto. (DATASET_INCREMENTAL=true en .env)

El pipeline calcula:

1. Datos de partidos y estadísticas básicas.
2. Rating Elo.
3. Métricas históricas previas a cada partido.
4. Predicción del resultado con un modelo XGBoost.
5. Explicación opcional mediante un proveedor LLM.

## Instalación

Se necesita Python 3.12 o superior y [uv].

```bash
uv sync --dev
```

Para usar configuración local:

```bash
copy .env.example .env
```

## Capas y providers

El proyecto está separado en capas sencillas:

- **Dataset** (`dataset/`): descarga y prepara los partidos. Sus providers son
  `football_data` y `understat`.
- **Repositories** (`repositories/`): lee los datos preparados. Actualmente
  usa el provider `csv`.
- **ML** (`ml/`): entrena el modelo (`MatchTrainer`) y realiza inferencias
  (`MatchPredictor`).
- **GenAI** (`genai/`): genera respuestas sobre una predicción. Sus providers
  son `groq`, `huggingface`, `nvidia` y `mock`.
- **Pipeline de calidad** (`loader.py`, `validate.py`, `metrics.py` y
  `cli.py`): carga, valida, calcula métricas y expone el CLI.
- **API** (`api/`): expone los servicios de datos, ML y GenAI mediante FastAPI.
- **Frontend** (`frontend/`): aplicación Streamlit (`LaLiga Insights`) que
  consume la API.

### Modelos de lenguaje disponibles 

El cliente de borde es tipado e intercambiable. Se elige con `LLM_PROVIDER`
en `.env`:

| Proveedor | Tarea | Modelo ejemplo | Coste |
|-----------|-------|----------------|-------|
| **Groq** | `chat.completions` | `qwen/qwen3.8-27b` | Gratis (con límites de rate) |
| **NVIDIA** | `chat.completions` | `nvidia/nemotron-3.5-super-vl-120b-a12b` | Gratis (con límites de rate) |
| **Hugging Face** | `chat_completion` (Inference API) | `Qwen/Qwen2.5-72B-Instruct` | No gratuito (requiere `HF_TOKEN` y consumo de la API de HF) |
| **mock** | Sin llamada externa | Respuesta determinista | Gratis, solo para tests/CI |

**Nota:** Groq y NVIDIA ofrecen tiers gratuitos. Hugging Face Inference API requiere token y puede tener coste según el plan y el modelo. En CI y tests se usa obligatoriamente `LLM_PROVIDER=mock`.

El provider de dataset se configura con `DATASET_PROVIVER` y el de lenguaje
con `LLM_PROVIDER`.

## Ejecución

Descargar datos, calcular Elo y generar métricas:

```bash
uv run python -m football_project.dataset.main --output data/processed/laliga_features.csv 
```

Limpiar y validar un CSV:

```bash
uv run python -m football_project.cli --input data/processed/laliga_features.csv --output data/processed/laliga_limpio.csv
```

Entrenar y guardar un modelo:

```bash
uv run python -m football_project.ml.train --input data/processed/laliga_features.csv --output models --name XGB
```

Limpiar, entrenar e inferir:

```bash
uv run python -m football_project.cli --input data/processed/laliga_features.csv --output data/processed/laliga_limpio.csv --train --model-dir models
```

Para usar el analista GenAI, configura primero `LLM_PROVIDER` y su clave en
`.env`. `mock` funciona sin credenciales:

```bash
uv run python -m football_project.genai.main
```

## API y Frontend

### Levantar la API (FastAPI)

```bash
uv run football-api
```

La API queda en `http://localhost:8000` con documentación automática en
`/docs` y `/redoc`. Principales endpoints:

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| `GET` | `/` o `/health` | Health check |
| `GET` | `/metrics` | Resumen del dataset cargado |
| `GET` | `/matches/{local}/{visitante}?fecha=…` | Partido histórico del repositorio |
| `GET` | `/next-matches` | Próximos partidos de LaLiga |
| `POST` | `/predict` | Predicción 1X2 de un partido |
| `POST` | `/next-matches/predict` | Predicción de todos los próximos partidos |
| `POST` | `/next-matches/analyze` | Predicción + análisis LLM de un próximo partido |
| `POST` | `/next-matches/bets` | Predicción + estrategia de apuestas LLM |
| `POST` | `/chat` | Conversación libre con el agente de lenguaje |

### Levantar el frontend (Streamlit)

```bash
streamlit run frontend/streamlit_app.py
```

Abre `LaLiga Insights` en `http://localhost:8501`. Muestra los próximos partidos,
las predicciones 1X2 del modelo, y tiene un botón por partido para pedir el
análisis LLM y otro para las apuestas recomendadas. Incluye una pestaña de chat
para hacer preguntas al agente. Todo consume exclusivamente la API FastAPI.

Para usar el analista GenAI real (análisis, apuestas y chat), configura primero
`LLM_PROVIDER` y su clave en `.env`. `mock` funciona sin credenciales:

```bash
copy .env.example .env
# edita .env con tus claves si quieres usar groq/nvidia/huggingface
```

## Estructura

```text
football-project/
├── .github/workflows/ci.yml
├── data/
│   ├── raw/laliga.csv
│   ├── raw/laliga_elo.csv
│   ├── processed/laliga_features.csv
│   ├── processed/laliga_limpio.csv
│   └── processed/calidad_datos.json
├── models/
│   ├── model.joblib
│   └── manifest.json
├── src/football_project/
│   ├── cli.py
│   ├── loader.py
│   ├── metrics.py
│   ├── validate.py
│   ├── dataset/
│   │   ├── client.py
│   │   ├── config.py
│   │   ├── factory.py
│   │   ├── main.py
│   │   ├── descargar_laliga.py
│   │   ├── descargar_completo.py
│   │   ├── interfaces/match_data_provider.py
│   │   ├── providers/football_data.py
│   │   ├── providers/understat.py
│   │   └── scripts/{elo.py,equipos.py,metricas_acumuladas.py}
│   ├── repositories/
│   │   ├── config.py
│   │   ├── factory.py
│   │   ├── interfaces/match_repository.py
│   │   └── providers/csv_repository.py
│   ├── ml/
│   │   ├── train.py
│   │   ├── contracts/contracts.py
│   │   ├── interface/{predictor.py,trainer.py}
│   │   ├── predictors/match_predictor.py
│   │   └── trainers/match_trainer.py
│   └── genai/
│       ├── client.py
│       ├── config.py
│       ├── factory.py
│       ├── football_analyst.py
│       ├── interfaces/llm_provider.py
│       └── providers/{groq.py,huggingface.py,mock.py,nvidia.py}
│   ├── api/
│   │   ├── app.py
│   │   ├── deps.py
│   │   ├── main.py
│   │   └── schemas.py
├── frontend/
│   ├── __init__.py
│   └── streamlit_app.py
├── tests/
├── .env.example
├── AI_USAGE.md
├── pyproject.toml
└── uv.lock
```

## Tests y CI

```bash
uv run python -m pytest -q
uv run python -m pytest -q -m "not integration"
uv run python -m pytest -q --cov=football_project.loader --cov=football_project.validate --cov=football_project.metrics --cov=football_project.cli --cov-report=term-missing --cov-fail-under=60
```

La CI ejecuta los tests y exige al menos un 60 % de cobertura en los cuatro
módulos principales. El test `integration` usa el CSV real incluido en `data/`.

El badge de arriba es una imagen que GitHub actualiza automáticamente: muestra
si el último workflow de GitHub Actions terminó correctamente (`passing`) o
falló (`failing`). No es un test adicional ni sustituye a ejecutar pytest.

## Modelo sklearn y métricas

El núcleo de predicción es un modelo clásico de **scikit-learn** (actualmente
`XGBClassifier` dentro de un `Pipeline` con `StandardScaler` + `OneHotEncoder`, aunque no es necesario) entrenado sobre datos históricos de LaLiga.

- Entrenamiento reproducible: `uv run python -m football_project.ml.train`
- Persistencia: `models/model.joblib` (`joblib`) + `models/manifest.json`
- Inferencia integrada en el pipeline: `uv run python -m football_project.cli --train --model-dir models`

Métricas del modelo guardado (`models/manifest.json`):

| Métrica | Valor |
|---------|-------|
| CV accuracy (TimeSeriesSplit 5) | 0.5204 |
| Test accuracy | 0.5294 |
| Test log-loss | 0.9710 |

## Borde Hugging Face / API

El flujo puede enriquecer la predicción del modelo sklearn con un análisis
textual generado por un modelo de lenguaje a través de una API externa.

- **Tarea:** `chat_completion` (chat / generación de texto)
- **Modelo Hub (Hugging Face):** `Qwen/Qwen2.5-72B-Instruct`
- **Proveedor alternativo:** Groq o NVIDIA (ver tabla de modelos arriba)
- **Para qué:** generar un análisis explicativo del partido usando las métricas
  y la predicción 1X2 calculadas por el modelo sklearn. La predicción y sus
  probabilidades siempre provienen del modelo local; el LLM solo añade texto de
  apoyo.
- **En CI/tests:** se usa obligatoriamente `LLM_PROVIDER=mock` (sin llamadas
  externas).
- **Configuración:** `HF_API_KEY`, `HF_MODEL`, `HF_PROVIDER` en `.env` (ver`.env.example`). Nunca se suben tokens al repositorio.


