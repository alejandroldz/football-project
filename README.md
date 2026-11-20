# Football Project

[![CI](https://github.com/alejandroldz/football-project/actions/workflows/ci.yml/badge.svg)](https://github.com/alejandroldz/football-project/actions/workflows/ci.yml)

Pipeline para descargar partidos de LaLiga, calcular variables históricas y
predecir el resultado 1X2.

## Datos

La fuente principal es [Football-Data.co.uk](https://www.football-data.co.uk/).
Los datos de xG pueden completarse con [Understat](https://understat.com/).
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

El provider de dataset se configura con `DATASET_PROVIVER` y el de lenguaje
con `LLM_PROVIDER`.

## Ejecución

Descargar datos, calcular Elo y generar métricas:

```bash
uv run python -m football_project.dataset.main --output data/processed/laliga_features.csv --output-raw data/raw/laliga.csv --output-elo data/raw/laliga_elo.csv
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
