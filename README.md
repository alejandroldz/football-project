# Football Project

[![CI](https://github.com/alejandroldz/football-project/actions/workflows/ci.yml/badge.svg)](https://github.com/alejandroldz/football-project/actions/workflows/ci.yml)

LaLiga Analytics es una aplicación para consultar datos de LaLiga y pronósticos
de partidos. FastAPI sirve los datos y las predicciones, y Streamlit ofrece la
interfaz. El pipeline actualiza el histórico, el calendario y los modelos.

- **Liga y equipos:** clasificación, evolución, Elo y enfrentamientos.
- **Jornada y goles:** pronósticos 1X2, goles esperados y marcadores probables.
- **Historial:** predicciones guardadas antes de cada partido y su comparación con el resultado real.
- **Simulador:** probabilidades de acabar en cada posición de la liga.
- **Analista:** explicaciones de partidos y chat con un proveedor LLM opcional.

## Datos

El histórico sale de [Football-Data.co.uk](https://www.football-data.co.uk/)
(resultados, estadísticas, xG y cuotas). Los resultados recientes entre
descargas completas salen de [football-data.org](https://www.football-data.org/)
y, si falla, de [Fixture Download](https://fixturedownload.com/), que también
da el calendario. [Understat](https://understat.com/) es una fuente opcional
que se usó para recuperar xG de partidos antiguos. Por qué se usan así: ver
[Decisiones de diseño](#decisiones-de-diseño).

### Licencia y uso de los datos

- **Football-Data.co.uk** aporta resultados, estadísticas y cuotas históricas, además de cuotas para partidos futuros. Su política permite el uso personal y la investigación académica con descargas manuales o automatización ligera, hasta dos veces por semana. Debido a ese límite, se han tomado varias decisiones. [Política de uso de Football-Data.co.uk](https://football-data.co.uk/contact.php)
- **football-data.org** (plan gratis) aporta los resultados de la actualización ligera. Exige una clave propia (`FOOTBALL_DATA_API_KEY`), permite 10 llamadas por minuto en el plan gratis y obliga a mostrar en la web o la app el texto "Football data provided by the Football-Data.org API" (sale al pie de la página Modelo). [Condiciones de football-data.org](https://www.football-data.org/client/register)
- **Fixture Download** aporta el calendario por defecto y es la reserva de resultados de la ligera. Sus términos permiten la descarga para uso personal y no comercial. [Términos de Fixture Download](https://fixturedownload.com/terms)
- **Understat** es una fuente opcional de xG. No se ha verificado una licencia abierta para redistribuir sus datos, ya que actualmente la web está caída desde hace dos semanas. Antes de que pasase, se descargaron los datos antiguos, asi que ya no hace falta, ya que los csv están versionados. Se mantiene el código por si vuelve a estar operativa en el futuro[Understat](https://understat.com/)
- **The Odds API** es una fuente opcional de cuotas. Sus términos permiten mostrar los datos en una aplicación, calcular valores derivados y entrenar modelos. Prohíben revender las cuotas como un servicio de datos. [Términos de The Odds API](https://the-odds-api.com/terms-and-conditions.html)

Si ya existen datos, el dataset se descarga de manera incremental por defecto, para acelerar el pipeline. (DATASET_INCREMENTAL=true en .env)

### Actualización continua

El pipeline y los datos se ejecuta y actualizan en dos modos:

- **Ligera** (cada `MINUTOS_ENTRE_LIGERAS` minutos, 30 por defecto): solo
  añade los resultados con marcador, recalcula Elo y predicciones con los
  modelos ya entrenados y las cuotas guardadas. No descarga de
  Football-Data ni reentrena. Los resultados salen de football-data.org
  (requiere `FOOTBALL_DATA_API_KEY`; sin clave se omite) y, si falla o
  responde vacío, de fixturedownload. Corre con la web en marcha. Antes de
  empezar hace una comprobación barata (una llamada). Si no hay resultados
  nuevos, deja la API en marcha. Si los hay, para FastAPI durante el cálculo
  para liberar memoria. Streamlit sigue en marcha.
- **Completa** (dos veces por semana): cada `DIAS_REENTRENO` días desde la última,
  descarga la temporada actual de football-data.co.uk (estadísticas y xG incluidos), reentrena
  los modelos y renueva las cuotas. Este proceso para la web y muestra el
  aviso de mantenimiento, ya que se desactiva casi todo el backend y frontend para liberar memoria RAM y que no haya error OOM en render, ya que solo dispone de 512MB de RAM y realizar el reentrenamiento con todo operativo supera esa capacidad. Cadencia configurable con `DIAS_REENTRENO` (3,5 por
  defecto) y forzable con `FORCE_FULL=true`.

Un partido se identifica por temporada y equipos, así que un aplazado sigue siendo el mismo partido.

Un partido que entra por la ligera lleva solo el marcador: sus estadísticas y
xG se rellenan en la siguiente completa.

Cuando cambia el histórico, el pipeline recalcula Elo y métricas previas a cada
partido. Después genera el calendario con las variables de los partidos
pendientes y guarda los pronósticos 1X2 y de goles. Cuando llega el marcador, la
API lo cruza con la predicción guardada y muestra el acierto en el Historial.
El Simulador y el analista LLM se ejecutan cuando se solicitan desde la API.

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

![Pipeline de actualización y capas de LaLiga Analytics en Render, desde las fuentes de datos hasta la interfaz y R2](pipeline.png)

[Diagrama editable en Draw.io](pipeline.drawio)

El proyecto está separado en capas sencillas:

- **Dataset** (`dataset/`): descarga y prepara los partidos. Sus providers
  completos son `football_data` y `understat`. Los resultados de la ligera
  salen de una cadena fija: `football_data_org` y, si falla o viene vacío,
  `fixture_download`.
- **Repositories** (`repositories/`): leen y escriben datos, estado y
  modelos. Hay cinco interfaces (`interfaces/`: partidos, próximos partidos,
  historial de predicciones, estado y modelo) y una carpeta por medio en
  `implementations/` (`csv/`, `r2/` y `memory/`), con una clase independiente
  por interfaz. Los modelos se guardan con `joblib`.
- **Next matches** (`next_matches/`): calendario y cuotas de próximos partidos.
- **Deployment** (`deployment/`): servicio de Render (web, actualización,
  publicación en R2 y página de mantenimiento).
- **Modelos** (`ml_1x2/`, `ml_goals/`): entrenamiento e inferencia para resultados y goles.
- **Simulación** (`ml_liga/`): estima la clasificación final a partir del modelo de goles y los partidos pendientes.
- **GenAI** (`genai/`): genera respuestas sobre una predicción y responden consultas del usuario. Sus providers son `groq`, `huggingface`, `nvidia` y `mock`.
- **API** (`api/`): expone los servicios de datos, ML y GenAI mediante FastAPI.
- **Frontend** (`frontend/`): aplicación Streamlit (`LaLiga Analytics`) que
  consume la API.

### Modelos de lenguaje disponibles 

El cliente de borde es tipado e intercambiable. Se elige con `LLM_PROVIDER`
en `.env`:

| `LLM_PROVIDER` | Configuración |
|---|---|
| `mock` | Respuesta determinista sin credenciales. Es el valor por defecto y el que usa CI. |
| `groq` | `GROQ_API_KEY` y `GROQ_MODEL`. |
| `nvidia` | `NVIDIA_API_KEY` y `NVIDIA_MODEL`. |
| `huggingface` | `HF_TOKEN`, `HF_MODEL` y `HF_PROVIDER`. |

El provider de dataset se configura con `DATASET_PROVIDER` y el de lenguaje
con `LLM_PROVIDER`.

## Ejecución

Descargar datos, calcular Elo y generar métricas:

```bash
uv run python -m football_project.dataset.main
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

El CLI de validación también predice con el calendario por defecto (`data/next/next_matches.csv`) cuando se usa `--train` o `--predict`. Para actualizar ese calendario, ejecuta `next_matches.main` sin `--limite`.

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
| `POST` | `/next-matches/summary` | Calendario y resumen de pronósticos 1X2 |
| `POST` | `/predict/goals` | Pronóstico de goles y marcadores de un partido |
| `POST` | `/next-matches/goals` | Pronósticos de goles de los próximos partidos |
| `GET` | `/history` | Predicciones guardadas y resultados reales |
| `GET` | `/simulation/season` | Simulación de la clasificación final de LaLiga |
| `POST` | `/next-matches/analyze` | Predicción + análisis LLM de un próximo partido |
| `POST` | `/next-matches/bets` | Predicción + estrategia de apuestas LLM |
| `POST` | `/chat` | Conversación libre con el agente de lenguaje |

### Levantar el frontend (Streamlit)

```bash
uv run streamlit run frontend/streamlit_app.py
```

Abre `LaLiga Analytics` en `http://localhost:8501`. Muestra los próximos partidos,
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

Archivos y módulos principales del repositorio.

```text
football-project/
├── .github/workflows/ci.yml
├── .streamlit/config.toml
├── data/
│   ├── raw/                     # Histórico de partidos y Elo
│   ├── processed/               # Variables del modelo e informe de calidad
│   ├── next/next_matches.csv     # Calendario y variables de próximos partidos
│   └── history/predictions.csv  # Predicciones guardadas
├── models/
│   ├── model.joblib
│   ├── manifest.json
│   ├── sin_cuotas/               # Variante 1X2 sin cuotas
│   └── goals/                    # Modelo de goles, incluida su variante sin cuotas
├── src/football_project/
│   ├── cli.py                    # Validación, entrenamiento e inferencia local
│   ├── loader.py
│   ├── metrics.py
│   ├── validate.py
│   ├── composicion.py            # Proveedores de cada ejecución
│   ├── pipeline.py
│   ├── dataset/                  # Descarga, esquema, Elo y métricas acumuladas
│   ├── next_matches/             # Calendario, cuotas y variables de próximos partidos
│   ├── deployment/               # Supervisor, actualización y mantenimiento
│   ├── repositories/
│   │   ├── datos.py               # Repositorios inyectados en la API y el pipeline
│   │   ├── factory.py             # Selección y composición de repositorios
│   │   ├── formato.py             # Formatos y reglas del historial
│   │   ├── ids_modelos.py
│   │   ├── snapshot.py            # Versiones publicadas y puntero de R2
│   │   ├── interfaces/
│   │   └── implementations/
│   │       ├── csv/
│   │       ├── r2/
│   │       └── memory/
│   ├── analitica/                # Estadísticas, clasificación y caché
│   ├── ml_1x2/                   # Entrenamiento e inferencia 1X2
│   ├── ml_goals/                 # Entrenamiento e inferencia de goles
│   ├── ml_liga/                  # Simulación de temporada y caché
│   ├── genai/                    # Analista, agente y proveedores LLM
│   └── api/
│       ├── app.py                # Rutas de FastAPI
│       ├── deps.py
│       ├── history.py            # Cruce de predicciones y resultados
│       ├── main.py               # Composición y arranque de la API
│       └── schemas.py
├── frontend/
│   ├── streamlit_app.py
│   ├── nav.py
│   ├── common.py                 # Cliente HTTP y caché
│   ├── app_pages/
│   └── static/
├── tests/
├── .env.example
├── .env.docker.example
├── Dockerfile
├── docker-compose.yml
├── render.yaml
├── pipeline.drawio
├── pipeline.png
├── AI_USAGE.md
├── pyproject.toml
├── requirements.txt
└── uv.lock
```

## Tests y CI

```bash
uv run python -m pytest -q
uv run python -m pytest -q -m "not integration"
uv run python -m pytest -q --cov=src/football_project --cov=frontend --cov-report=term-missing --cov-fail-under=60
```

La CI ejecuta los tests y exige al menos un 60 % de cobertura sobre todo el
código Python de la aplicación, en `src/football_project/` y `frontend/`.
El test `integration` usa el CSV real incluido en `data/`.

## Actualización automática

En Render, un proceso del contenedor (`deployment/service.py`) revisa cada 60 segundos si toca actualizar. Al arrancar actualiza enseguida. Después repite la ligera cada `MINUTOS_ENTRE_LIGERAS` minutos y, cuando han pasado `DIAS_REENTRENO` días desde la última completa, hace la completa (ver [Actualización continua](#actualización-continua)). La actualización trabaja sobre una copia de trabajo y, solo si algo cambió, publica una versión nueva en Cloudflare R2. Si una ejecución falla, conserva la versión anterior y lo vuelve a intentar pasados 10 minutos. El pipeline también tiene un tiempo máximo de 30 minutos.

Para ejecutar el pipeline sobre los archivos locales, comprueba primero que
`DATABASE_PROVIDER=csv` en tu entorno. El proceso de actualización usa el
proveedor configurado.

```bash
uv run python -m football_project.pipeline
```

Para forzar a mano la actualización completa o la ligera sobre los archivos locales:

```bash
FORCE_FULL=true uv run python -m football_project.deployment.update
UPDATE_COMPLETO=false uv run python -m football_project.deployment.update
```

## Modelos y métricas

El modelo **1X2** usa `XGBClassifier` dentro de un pipeline de scikit-learn
entrenado con el histórico de LaLiga. Hay una variante sin cuotas para los
partidos que aún no tienen precios de mercado.

- Entrenamiento reproducible con `uv run python -m football_project.ml_1x2.train --name XGB`.
- Persistencia: `models/` (`model.joblib` + `manifest.json`)
- Inferencia local sobre el calendario guardado con `uv run python -m football_project.ml_1x2.predict`.

### Modelo de goles (`ml_goals`)

Predice los goles esperados de cada equipo (regresión de Poisson regularizada y
XGBoost de Poisson, promediados, con las mismas features `_pre` y modelo aparte
sin cuotas) y de ahí la matriz de marcadores: los marcadores más probables y
más/menos goles de cada equipo y del total. Se guarda en `models/goals/`
(`model.joblib` + `manifest.json`, y `sin_cuotas/` para partidos sin cuotas).
La API lo expone en `POST /predict/goals` y `POST /next-matches/goals`, y el
pipeline lo reentrena junto al modelo 1X2. Todo el acceso a ficheros (datos,
modelos) pasa por repositorios.


### Simulador de liga

`GET /simulation/season` parte de la clasificación actual y del calendario
pendiente. El modelo estima los goles esperados de cada cruce y se simulan
100.000 finales de temporada por defecto para estimar la posición final, el
título, la clasificación europea y el descenso. Se ejecuta bajo demanda.
FastAPI reutiliza el cálculo mientras coinciden los datos, el predictor de
goles, el día y el número de simulaciones. Streamlit guarda la respuesta
durante cinco minutos para las siguientes cargas.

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

Las cuotas de los próximos partidos se obtienen con un `OddsProvider`
seleccionable por `ODDS_PROVIDER`:

| Valor | Fuente |
|-------|--------|
| `football_data` | `football-data.co.uk/fixtures.csv` (sin clave, valor por defecto de la completa si no se configura un proveedor) |
| `the_odds_api` | `the-odds-api.com` (requiere `THE_ODDS_API_KEY`) |
| `mock` | datos en memoria para tests |

La interfaz está en `next_matches/interfaces/odds_provider.py` y los proveedores
en `next_matches/providers/`, así que añadir otra fuente no requiere tocar el
generador de próximos partidos. El generador añade `cuota_*` y las tres
probabilidades de mercado al CSV de próximos partidos.

## Analista LLM

FastAPI puede enriquecer los pronósticos con un análisis textual cuando el
usuario lo solicita. Con `mock` devuelve una respuesta determinista sin
llamadas externas.

- **Tarea:** `chat_completion` (chat / generación de texto)
- **Proveedor alternativo:** Groq o NVIDIA (ver tabla de modelos arriba)
- **Para qué:** generar un análisis explicativo del partido usando las métricas
  y predicciones calculadas por el modelo sklearn. La predicción y sus
  probabilidades siempre provienen del modelo local; el LLM solo añade texto de
  apoyo.
- **En CI/tests:** se usa obligatoriamente `LLM_PROVIDER=mock` (sin llamadas
  externas).
- Configura `HF_TOKEN`, `HF_MODEL` y `HF_PROVIDER` en `.env` (ver `.env.example`). Nunca se suben tokens al repositorio.

## Despliegue con Docker

Docker Compose monta `data/` y `models/` para trabajar con los archivos locales. La web está en `http://localhost:8501`.

```bash
cp .env.docker.example .env
docker compose up --build
```

## Despliegue en Render

El Blueprint de Render lee [`render.yaml`](render.yaml) para configurar un
servicio web Docker. Streamlit escucha en el puerto público y FastAPI en
`127.0.0.1:8000` dentro del mismo contenedor. En local se usa CSV. Tras la
primera publicación en Render, FastAPI lee datos y modelos de R2. El pipeline
trabaja con repositorios CSV en una copia temporal.

### Configuración externa

1. Crea un bucket privado de Cloudflare R2 y un token **Object Read & Write** limitado a ese bucket. [Credenciales de R2](https://developers.cloudflare.com/r2/api/tokens/)
2. Vincula el Blueprint en Render a la rama del despliegue. Configura `R2_ENDPOINT_URL`, `R2_BUCKET`, `R2_ACCESS_KEY_ID` y `R2_SECRET_ACCESS_KEY` en el panel. El endpoint suele tener formato `https://<ACCOUNT_ID>.r2.cloudflarestorage.com`.
3. Si quieres reducir las pausas por inactividad, programa un **GET cada 10 minutos** (`*/10 * * * *`) a `https://<servicio>.onrender.com/_stcore/health`. El monitor comprueba el servicio y el contenedor programa la actualización. [cron-job.org](https://cron-job.org/en/)

### Persistencia y recuperación

El servicio recupera la última publicación de R2 al arrancar o usa los archivos iniciales si el bucket está vacío. Después de una actualización correcta, publica un conjunto nuevo de archivos. FastAPI adopta el nuevo prefijo sin reiniciarse al publicarlo. [Consistencia de R2](https://developers.cloudflare.com/r2/reference/consistency/)

### Límites por haber mantenido todo gratis

- Render detiene la instancia tras 15 minutos sin peticiones. El ping reduce las pausas por inactividad, aunque todavía puede haber reinicios. R2 conserva el estado entre arranques. [Render Free](https://render.com/docs/free)
- Una instancia activa durante un mes de 31 días consume 744 de las 750 horas gratuitas del workspace. Los demás servicios gratuitos del mismo workspace también cuentan para esa cuota. [Cuota mensual](https://render.com/docs/free#monthly-usage-limits)
- Streamlit, FastAPI y el pipeline comparten los 512 MB del servicio gratuito. Por eso la actualización ligera para la API mientras trabaja y la completa para toda la web. Detalle en [Decisiones de diseño](#decisiones-de-diseño). [Recursos del plan gratuito](https://render.com/articles/from-side-project-to-production-scaling-your-first-app)

## Decisiones de diseño

### Por qué no se usa Football-Data.co.uk para todo

Es la única fuente con estadísticas, xG y cuotas, y por eso es la base del histórico. Pero publica los resultados con días de retraso (el 29 de noviembre de 2026 seguía en el 23, por ejemplo) y su política solo permite una automatización ligera, hasta dos veces por semana. Por eso se usa dos veces por semana (cada 3,5 días), en la actualización completa. Los resultados de entre semana vienen de otra fuente. Antes de descubrir estos limites de uso, el pipeline funcionaba con esta únicamente con esta fuente, a pesar de hacer varias peticiones a diario. Debido al retraso de los resultados, y para respetar la política de uso y evitar baneos, decidí dividir la actualización en ligera y completa, y usar otra fuente para los resultados recientes.

### Por qué football-data.org primero y Fixture Download de respaldo

- **football-data.org** aporta los marcadores recientes. El supervisor consulta primero si hay cambios y solo ejecuta el worker si encuentra novedades. En una prueba del 5 de diciembre de 2026 el plan gratis llevaba menos de 24 horas de retraso.
- **Fixture Download** no necesita clave, pero sus términos son más estrictos: uso personal y no comercial, sin republicar sin permiso escrito. Por eso queda de respaldo.
- La cadena (`dataset/providers/resultados.py`) prueba las fuentes en ese orden y pasa a la siguiente si una falla o devuelve la tabla vacía. Sin `FOOTBALL_DATA_API_KEY`, football-data.org se omite y solo se usa Fixture Download.
- El orden está fijo en el código, sin variable de entorno.

### Memoria en Render Free (512 MB)

Streamlit, FastAPI y el trabajo de actualización juntos no caben. En una medición en Render: la API ocupa unos 242 MB, Streamlit unos 56 MB y la actualización unos 246 MB, 544 MB en total. Por eso:

- La ligera hace antes una comprobación barata. Si no hay resultados nuevos, no copia nada ni para la API.
- Si los hay, para solo la API mientras trabaja. Streamlit sigue vivo y la API vuelve al terminar.
- La completa, que reentrena y es más pesada, para también la web y muestra la página de mantenimiento.
- En una ejecución ligera real con los datos de producción, el proceso de actualización llegó a unos 376 MB. Con la API parada y Streamlit en unos 56 MB cabe en los 512 MB.


### Ligera cada 30 minutos y completa dos veces por semana

- **Ligera** (`MINUTOS_ENTRE_LIGERAS`, 30 por defecto): añade resultados con marcador, recalcula Elo y métricas, y predice con los modelos ya entrenados.
- **Completa** (`DIAS_REENTRENO`, 3,5 por defecto, dos veces por semana): descarga la temporada de Football-Data, rellena estadísticas y xG, renueva cuotas y reentrena.
- Recalcular todo cada 30 minutos daría datos más frescos, pero choca con el límite de memoria, con la política de Football-Data.co.uk y obligaría a parar la API cada vez. La completa, dos veces por semana, deja los datos consistentes.


### Repositorios inyectados

La actualización y la API reciben un objeto `Datos` con los repositorios de histórico, Elo, features, próximos partidos, estado e historial, y una función para los modelos (`repositories/datos.py`). La fábrica construye esos repositorios para el medio elegido: `csv`, `r2` o `memory` para tests. Así, la lógica de actualización y predicción usa las mismas interfaces en los tres casos.
