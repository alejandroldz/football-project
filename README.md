# Football Project

[![CI](https://github.com/alejandroldz/football-project/actions/workflows/ci.yml/badge.svg)](https://github.com/alejandroldz/football-project/actions/workflows/ci.yml)

Pipeline para descargar partidos de LaLiga, calcular variables históricas y
predecir el resultado 1X2.

## Datos

La fuente principal es [Football-Data.co.uk](https://www.football-data.co.uk/).
Los datos de xG pueden completarse con [Understat](https://understat.com/).

### Licencia y uso de los datos

- **Football-Data.co.uk** aporta resultados, estadísticas y cuotas históricas, además de cuotas para partidos futuros. Su política permite el uso personal y la investigación académica con descargas manuales o automatización ligera, hasta dos veces por semana. También restringe el uso comercial y los proyectos de entrenamiento de IA con descargas intensivas. La política no concede un permiso explícito para redistribuir sus CSV. [Política de uso de Football-Data.co.uk](https://football-data.co.uk/contact.php)
- **Fixture Download** aporta el calendario por defecto. Sus términos permiten la descarga para uso personal y no comercial y restringen la republicación sin permiso escrito. [Términos de Fixture Download](https://fixturedownload.com/terms)
- **Understat** es una fuente opcional de xG. No he podido verificar una licencia abierta para redistribuir sus datos. [Understat](https://understat.com/)
- **The Odds API** es una fuente opcional de cuotas. Sus términos permiten mostrar los datos en una aplicación, calcular valores derivados y entrenar modelos. Prohíben revender las cuotas como un servicio de datos. [Términos de The Odds API](https://the-odds-api.com/terms-and-conditions.html)

Si ya existen datos, el dataset se descarga de manera incremental por defecto. (DATASET_INCREMENTAL=true en .env)

El pipeline calcula:

1. Datos de partidos y estadísticas básicas.
2. Rating Elo.
3. Métricas históricas previas a cada partido.
4. Predicción del resultado con un modelo XGBoost.
5. Explicación opcional mediante un proveedor LLM.

## Instalación

Se necesita Python 3.12 o superior. Con `uv`:

```bash
uv sync --dev
```

Con `pip`, en un entorno virtual:

```bash
python -m pip install -r requirements.txt
python -m pip install --no-deps -e .
```

`requirements.txt` se genera desde `uv.lock` con `uv export --locked --no-dev --no-emit-project --no-hashes --no-annotate -o requirements.txt`.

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
| **mock** | Sin llamada externa | Respuesta determinista | Proveedor por defecto, gratis y sin claves |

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

Generar el calendario y predecir los próximos partidos:

```bash
uv run python -m football_project.next_matches.main --limite 10
uv run python -m football_project.ml_1x2.predict --limit 10
```

El CLI de validación también predice con el calendario por defecto (`data/next/next_matches.csv`) cuando se usa `--train` o `--model-dir`. Para actualizar ese calendario, ejecuta `next_matches.main` sin `--limite`.

El analista se usa desde la página de partido o desde `POST /next-matches/analyze`. Envía `local`, `visitante` y `fecha` de un partido devuelto por `GET /next-matches`. La respuesta incluye la predicción 1X2 y su análisis. `mock` funciona sin credenciales. Para usar un proveedor real, configura `LLM_PROVIDER` y su clave en `.env`.

El cliente usa por defecto un timeout de 10 segundos por intento y hasta dos reintentos ante errores de conexión, timeout, HTTP 408, HTTP 429 o HTTP 5xx. Se pueden ajustar con `LLM_TIMEOUT` y `LLM_MAX_RETRIES`. Si el análisis falla, la API devuelve la predicción y un mensaje de análisis no disponible.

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

El workflow `.github/workflows/pipeline.yml` está programado a las **11:00 UTC**
(12:00 en invierno y 13:00 en verano en Madrid). También se puede ejecutar
a mano desde la pestaña Actions. En cada
ejecución:

1. Descarga los partidos nuevos y reentrena el modelo solo si hay partidos nuevos.
2. Regenera los próximos partidos con sus cuotas.
3. Publica los cambios en los próximos partidos, los datos históricos, el
   historial de predicciones o los modelos. Si no hay cambios, no hace commit.

Con Render conectado a `main` en modo **On Commit**, el push del pipeline
dispara el despliegue nativo. GitHub no vuelve a lanzar el workflow de CD
por un push hecho con `GITHUB_TOKEN`. [Render](https://render.com/docs/deploys)
[GitHub Actions](https://docs.github.com/en/actions/concepts/security/github_token)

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
sin cuotas) y de ahí la matriz de marcadores: los marcadores más probables y
más/menos goles de cada equipo y del total. Se guarda en `models/goals/`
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
- Configura `HF_TOKEN`, `HF_MODEL` y `HF_PROVIDER` en `.env` (ver `.env.example`). Nunca se suben tokens al repositorio.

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
- `NVIDIA_API_KEY` (o `GROQ_API_KEY` / `HF_TOKEN` según el proveedor)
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
render.yaml          # Blueprint de Render (dos servicios web)
.github/workflows/cd.yml  # Workflow de CD (despliegue opcional vía hook)
docker/entrypoint.sh # Pobla los volúmenes si están vacíos y arranca uvicorn
```

### 5. Limitaciones del plan gratuito

- **Arranque en frío.** Render detiene cada servicio web gratuito tras 15 minutos sin tráfico entrante. La primera petición lo vuelve a arrancar y ese proceso puede tardar alrededor de un minuto. Como Streamlit y FastAPI son servicios separados, ambos pueden estar dormidos. La interfaz comprueba `/health` y muestra un estado de carga mientras espera a la API. [Servicios gratuitos en Render](https://render.com/docs/free#spinning-down-on-idle)
- **Cuota compartida.** La API y el frontend consumen las mismas 750 horas de instancia al mes del workspace. Si ambos estuvieran activos todo el día, consumirían 48 horas de instancia al día y agotarían la cuota en unos 16 días. Al agotarla, Render suspende los servicios gratuitos hasta el mes siguiente. Para esta entrega acepto el arranque en frío y dejo que los servicios se activen cuando alguien accede. [Cuota mensual de Render](https://render.com/docs/free#monthly-usage-limits)
- **Almacenamiento efímero.** Render pierde los cambios en el sistema de archivos local cuando un servicio gratuito se duerme, se reinicia o se vuelve a desplegar. El plan gratuito tampoco permite adjuntar un disco persistente. Al arrancar, la API recupera los CSV y modelos que trae la imagen, por lo que la jornada y el historial que muestra corresponden al último despliegue completado. [Sistema de archivos en Render](https://render.com/docs/free#local-files-lost-on-redeploy)

### 6. Por qué el pipeline se ejecuta en GitHub Actions

He separado la actualización de datos del servicio web para que el calendario y las predicciones se preparen aunque nadie visite la aplicación. Eso permite guardar los pronósticos antes de que se jueguen los partidos. El workflow descarga resultados de forma incremental, regenera los próximos partidos y reentrena cuando hay resultados nuevos o falta un modelo. El trabajo de descarga, validación y entrenamiento queda fuera del arranque de FastAPI.

El pipeline trabaja sobre una copia temporal y publica los cambios al terminar. El workflow hace un commit si cambian los datos, el historial o los modelos. Ese commit reúne el calendario, el histórico y los modelos que corresponde usar juntos. Render construye la imagen a partir de ese commit y el contenedor copia los archivos a las rutas que usa la API. Si el pipeline falla antes de publicar, la aplicación puede seguir sirviendo la última versión desplegada y el workflow abre o actualiza un aviso en GitHub. [Despliegues de Render](https://render.com/docs/deploys)

El coste de esta decisión es que se acumulan commits de datos y modelos en el repositorio y cada publicación requiere que termine un nuevo despliegue. Para el tamaño actual del proyecto, el mismo repositorio sirve para conservar las versiones y preparar la imagen. Si se configura un disco desde el dashboard sobre `/app/data` o `/app/models`, ese disco puede conservar una versión anterior de los archivos. El Blueprint de la entrega usa los artefactos incluidos en la imagen. Las condiciones de redistribución y frecuencia de descarga se explican en [Licencia y uso de los datos](#licencia-y-uso-de-los-datos).

### 7. Despliegue local con Docker Compose (volumes)

Para probar localmente con persistencia, `docker-compose.yml` ya monta volumes nombrados:

```bash
cp .env.docker.example .env
docker compose up -d --build
```

Los volúmenes `football_data` y `football_models` se montan en `/app/data` y `/app/models` para conservar datos y modelos en local.

## Qué haré en el Proyecto III

Para el Proyecto III quiero que el proyecto se pueda usar semana a semana, desde que salen los próximos partidos hasta que se conocen los resultados. En `main` ya he incorporado estos cambios desde `proyecto-2`:

- **Datos y próxima jornada.** He añadido la descarga incremental y la generación del calendario con Elo, forma reciente y otras métricas calculadas antes de cada partido. El calendario y las cuotas tienen proveedores separados. Así puedo cambiar la fuente de cuotas o trabajar sin ellas. Con el de-vig calculo probabilidades de mercado quitando el margen de la casa para poder compararlas con las del modelo.
- **Predicciones 1X2 y de goles.** He separado los dos modelos. El primero estima victoria local, empate o victoria visitante. El segundo permite estimar goles, marcadores y líneas de goles. Ambos tienen una variante sin cuotas para poder predecir partidos para los que todavía no hay precios de mercado.
- **Historial de predicciones.** Guardo las predicciones 1X2 y de goles antes de conocer el resultado. Cuando llegan los marcadores, la API cruza los datos y muestra qué se acertó. Esto permite revisar las predicciones publicadas en su momento y seguir la evolución del modelo.
- **API y aplicación.** He añadido FastAPI para exponer datos, métricas y predicciones, y Streamlit para consultar la jornada, cada partido, los goles, la clasificación, los equipos, la liga, el modelo y el historial. La API y la interfaz se ejecutan en servicios separados y he añadido caché para evitar lecturas y cálculos repetidos.
- **Analista y chat.** He integrado las explicaciones y el análisis de apuestas en la página de partido mediante la API. El chat usa herramientas del proyecto para consultar datos y combinar las predicciones 1X2 y de goles. Uso `mock` por defecto para poder probar todo sin credenciales y mantengo la predicción disponible aunque falle el proveedor de lenguaje.
- **Actualización y despliegue.** He añadido un workflow programado para tener predicciones antes de cada jornada y poder servirlas desde Render aunque la aplicación haya estado dormida. Los commits de actualización permiten desplegar el calendario, el historial y los modelos juntos. Docker Compose permite probar los dos servicios en local. [Por qué el pipeline se ejecuta en GitHub Actions](#6-por-qué-el-pipeline-se-ejecuta-en-github-actions)
- **Pruebas e instalación.** He ampliado las pruebas de CI para cubrir datos, modelos, calendario, API, analista, historial y pipeline. He añadido `requirements.txt` para poder instalar las dependencias con `pip` y he documentado las fuentes y sus condiciones de uso.

Para cerrar el Proyecto III, quiero comprobar en Render que un commit del pipeline actualiza juntos el calendario, el historial y los modelos, y comparar con más jornadas las predicciones con cuotas, sin cuotas y las probabilidades del mercado. Antes de activar la publicación automática con datos de terceros, queda confirmar los permisos y ajustar la frecuencia de descarga a las condiciones de la fuente.




