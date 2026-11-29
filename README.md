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
- **ML 1X2** (`ml_1x2/`) y **ML goles** (`ml_goals/`): entrenan los modelos (`MatchTrainer`, `GoalsTrainer`) y realiza inferencias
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

Entrenar y guardar el modelo:

```bash
uv run python -m football_project.ml_1x2.train --input data/processed/laliga_features.csv --name XGB
```

El modelo se guarda en `models/` (`model.joblib` + `manifest.json`).

Modelo de goles (`ml_goals`, misma estructura que `ml_1x2`):

```bash
uv run python -m football_project.ml_goals.train      # guarda en models/goals/
uv run python -m football_project.ml_goals.predict    # próximos partidos
```

Limpiar, entrenar e inferir:

```bash
uv run python -m football_project.cli --input data/processed/laliga_features.csv --output data/processed/laliga_limpio.csv --train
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
│   │   ├── devig.py
│   │   ├── interfaces/match_data_provider.py
│   │   ├── providers/football_data.py
│   │   ├── providers/understat.py
│   │   └── scripts/{elo.py,equipos.py,metricas_acumuladas.py}
│   ├── repositories/
│   │   ├── config.py
│   │   ├── factory.py
│   │   ├── interfaces/match_repository.py
│   │   └── providers/csv_repository.py
│   ├── ml_goals/            (misma estructura que ml_1x2, modelo de goles)
│   ├── ml_1x2/
│   │   ├── train.py
│   │   ├── predict.py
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

La CI ejecuta los tests y exige al menos un 60 % de cobertura en los 
módulos principales. El test `integration` usa el CSV real incluido en `data/`.

El badge de arriba es una imagen que GitHub actualiza automáticamente: muestra
si el último workflow de GitHub Actions terminó correctamente (`passing`) o
falló (`failing`). No es un test adicional ni sustituye a ejecutar pytest.

## Actualización automática (GitHub Actions)

El workflow `.github/workflows/pipeline.yml` se ejecuta **todos los días a las
12:00 (hora de Madrid)** y también a mano desde la pestaña Actions. En cada
ejecución:

1. Descarga los partidos nuevos y reentrena el modelo solo si hay partidos nuevos.
2. Regenera los próximos partidos con sus cuotas.
3. **Commitea y publica si cambia cualquiera de estas tres cosas**: los
   próximos partidos (`data/next/`), el histórico descargado y procesado
   (`data/raw/`, `data/processed/`) o los modelos (`models/`). Si no cambia
   ninguna, no hay commit.

El push a `main` dispara el auto-despliegue de Render.

Variables del repositorio que usa el pipeline (Settings > Secrets and
variables > Actions):

| Nombre | Tipo | Por defecto | Para qué |
|--------|------|-------------|----------|
| `THE_ODDS_API_KEY` | Secret | — | Clave de the-odds-api.com para las cuotas |
| `ODDS_PROVIDER` | Variable | `football_data` | Proveedor de cuotas (`football_data`, `the_odds_api`) |
| `DEVIG_METHOD` | Variable | `proporcional` | Método de de-vig |

## Modelo sklearn y métricas

El núcleo de predicción es un modelo clásico de **scikit-learn** (actualmente
`XGBClassifier` dentro de un `Pipeline` con `StandardScaler` + `OneHotEncoder`, aunque no es necesario) entrenado sobre datos históricos de LaLiga.

- Entrenamiento reproducible: `uv run python -m football_project.ml_1x2.train`
- Persistencia: `models/` (`model.joblib` + `manifest.json`)
- Inferencia integrada en el pipeline: `uv run python -m football_project.cli --train`

### Modelo de goles (`ml_goals`)

Predice los goles esperados de cada equipo (regresión de Poisson regularizada y
XGBoost de Poisson, promediados, con las mismas features `_pre` y modelo aparte
sin cuotas) y de ahí la matriz de marcadores: ambos marcan, más/menos goles de
cada equipo y del total, y marcador más probable. Se guarda en `models/goals/`
(`model.joblib` + `manifest.json`, y `sin_cuotas/` para partidos sin cuotas).
La API lo expone en `POST /predict/goals` y `POST /next-matches/goals`, y el
pipeline lo reentrena junto al modelo 1X2. Todo el acceso a ficheros (datos,
modelos) pasa por repositorios.

Los `.joblib` de goles no se versionan en la rama: tras fusionar hay que lanzar
el workflow `pipeline` (o `uv run python -m football_project.ml_goals.train`
y `--sin_cuotas --output models/goals/sin_cuotas`) para generarlos. Hasta
entonces la API responde 503 en los endpoints de goles y la ventana Goles
muestra un aviso. Entrenar los dos modelos de goles tarda unos 2 segundos.
Si el entrenamiento o la validación de goles falla, el pipeline lo registra y
el modelo 1X2 sigue publicando. `docker/entrypoint.sh` copia `models/goals`
a un volumen ya poblado solo si todavía no existe (no pisa modelos entrenados).

Métricas del modelo 1X2 guardado (`models/manifest.json`):

| Métrica | Valor |
|---------|-------|
| CV accuracy (TimeSeriesSplit 5) | 0.5281 |
| Test accuracy | 0.5500 |
| Test log-loss | 0.9544 |

### Cuotas y de-vig

Las cuotas `B365H/D/A` de football-data se convierten en tres features
(`prob_local_mercado`, `prob_empate_mercado`, `prob_visitante_mercado`)
quitando el margen de la casa. El método se elige con `DEVIG_METHOD`:

| Valor | Método |
|-------|--------|
| `proporcional` | Reparte el margen de forma proporcional (por defecto) |
| `aditivo` | Resta la misma parte del margen a cada resultado |
| `power` | Ajusta un exponente hasta que las probabilidades sumen 1 |
| `shin` | Modelo de Shin (apostadores informados) |

El modelo siempre incluye esas tres columnas, como cualquier otra variable. La
inferencia no tiene ningún caso especial: usa exactamente las columnas del
`manifest.json` y en su mismo orden.

Las cuotas de los próximos partidos se obtienen con un `OddsProvider`
seleccionable por `ODDS_PROVIDER`:

| Valor | Fuente |
|-------|--------|
| `football_data` | `football-data.co.uk/fixtures.csv` (sin clave, por defecto) |
| `the_odds_api` | `the-odds-api.com` (requiere `THE_ODDS_API_KEY`) |
| `mock` | datos en memoria para tests |

La interfaz está en `next_matches/interfaces/odds_provider.py` y los proveedores
en `next_matches/providers/`, así que añadir otra fuente no requiere tocar el
generador de próximos partidos. El generador añade `cuota_*` y las tres
probabilidades de mercado al CSV de próximos partidos.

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

## Despliegue con Docker

El proyecto incluye dos imágenes (API y frontend) orquestadas con Docker Compose, listas para desplegar en un servidor.

### 1. Preparar la configuración

```bash
cp .env.docker.example .env
# edita .env con tus claves reales (NVIDIA_API_KEY, GROQ_API_KEY, etc.)
```

### 2. Construir y levantar

```bash
docker compose up -d --build
```

Esto levanta dos servicios:

| Servicio | Puerto | Descripción |
|----------|--------|-------------|
| `api` | 8000 | FastAPI + uvicorn (docs en `/docs`) |
| `frontend` | 8501 | Streamlit (consumió la API) |

La frontend se conecta a la API a través de la red interna Docker (`http://api:8000`), por lo que no necesitas publicar el puerto de la API si solo usas el frontend.

### 3. Comandos útiles

```bash
# Ver logs
docker compose logs -f

# Parar servicios
docker compose stop

# Parar y eliminar contenedores (mantiene volumes)
docker compose down

# Parar y eliminar todo incl. volumes (borra datos/modelos persistidos)
docker compose down -v

# Reconstruir tras cambios de código
docker compose up -d --build
```

### 4. Estructura de archivos Docker

```
Dockerfile.api        # Imagen del backend (FastAPI/uvicorn)
Dockerfile.frontend   # Imagen del frontend (Streamlit)
docker-compose.yml    # Orquestación de ambos servicios
.dockerignore         # Archivos excluidos del contexto de build
.env.docker.example   # Ejemplo de variables de entorno
```

### 5. Notas de despliegue en servidor

- **Persistencia:** `docker-compose.yml` define volumes nombrados (`football_data`, `football_models`) para que los datos y el modelo ML persistan entre reinicios sin reconstruir la imagen.
- **Variables de entorno:** el `.env` se monta en ambos contenedores. Cambia `LLM_PROVIDER` y sus claves según el proveedor que quieras usar (`mock` funciona sin credenciales).
- **Puertos:** expone solo los puertos que necesites (`8000` para la API, `8501` para el frontend). Usa un reverse proxy (Nginx, Traefik, Caddy) frente a ellos si quieres HTTPS o un dominio.
- **Imagen ligera:** se usa `python:3.12-slim` y `uv` para dependencias, con usuario no root y healthchecks en ambos servicios.

## Despliegue en Render (CD)

Render es una plataforma cloud que despliega directamente desde GitHub. El proyecto incluye un **blueprint** (`render.yaml`) que crea dos servicios web (API + frontend) y un **workflow de CD** (`.github/workflows/cd.yml`).

### 1. Conectar el repositorio a Render

1. Entra en [Render Dashboard](https://dashboard.render.com).
2. Crea un **Blueprint** o conecta el repositorio de GitHub.
3. Render detectará `render.yaml` y provisionará dos servicios:
   - `football-api` (FastAPI, expone `/health`)
   - `football-frontend` (Streamlit)

### 2. Variables de entorno en Render

En **Render Dashboard > cada servicio > Environment**, añade:

**API (`football-api`)** — variables obligatorias (no las subas a Git):
- `NVIDIA_API_KEY` (o `GROQ_API_KEY` / `HF_API_KEY` según el proveedor)
- `NVIDIA_MODEL`, `GROQ_MODEL`, `HF_MODEL`
- `LLM_PROVIDER` (por defecto `mock` si no quieres claves)
- `DATABASE_PROVIDER=csv`, `DATABASE_PATH=data/processed/laliga_features.csv`
- `PYTHONPATH=/app/src`

**Frontend (`football-frontend`)**:
- `API_URL=https://football-api.onrender.com` (usa la URL real que te asigne Render)

> Las variables no sensibles ya están en `render.yaml`; las sensibles (API keys) configúralas solo en el dashboard de Render.

### 3. CD automático

- **Render hace auto-despliegue** en cada `push` a `main` cuando el repo está conectado (CD nativo).
- El workflow `.github/workflows/cd.yml` puede disparar desplegues manuales o vía deploy hooks si configuras los secretos `RENDER_DEPLOY_HOOK_API` y `RENDER_DEPLOY_HOOK_FRONTEND` en GitHub.

### 4. Archivos de Render

```
render.yaml          # Blueprint de Render (dos servicios web + discos persistentes)
.github/workflows/cd.yml  # Workflow de CD (despliegue opcional vía hook)
docker/entrypoint.sh # Pobla los volúmenes si están vacíos y arranca uvicorn
```

### 5. Persistencia de datos y modelos en Render

Los servicios web de Render tienen un sistema de archivos efímero por defecto: al reiniciar o redplegar, se pierden los cambios. Para que los **CSV** (`data/`) y el **modelo ML** (`models/`) persistan, `render.yaml` define dos discos persistentes montados en la API:

| Disco | Ruta montada | Tamaño | Contenido |
|-------|-------------|--------|-----------|
| `football-data` | `/app/data` | 1 GB | CSV de entrada, procesados y próximos partidos |
| `football-models` | `/app/models` | 1 GB | `model.joblib` y `manifest.json` |

El `docker/entrypoint.sh` se encarga de:

1. Si el disco está vacío (primer despliegue), copia los datos y el modelo desde la semilla incluida en la imagen (`/app/data_seed`, `/app/models_seed`).
2. Si el disco ya tiene datos, los respeta y no los sobrescribe.
3. Arranca uvicorn.

Esto significa que:
- El primer despliegue usa los CSV y modelo incluidos en el repositorio.
- En despliegues posteriores, los datos y el modelo generados o actualizados en el servidor se conservan.
- Los datos y modelos viajan en la imagen como semilla de respaldo, pero el volumen persistente tiene prioridad en runtime.

> Si prefieres crear los discos desde la UI de Render en lugar de `render.yaml`, ve a **Dashboard > Servicio football-api > Disks** y añade dos discos de 1 GB montados en `/app/data` y `/app/models`.

### 6. Despliegue local con Docker Compose (volumes)

Para probar localmente con persistencia, `docker-compose.yml` ya monta volumes nombrados:

```bash
cp .env.docker.example .env
docker compose up -d --build
```

Los volumes `football_data` y `football_models` se montan en `/app/data` y `/app/models`, igual que en Render.




