# Football Project

[![CI](https://github.com/alejandroldz/football-project/actions/workflows/ci.yml/badge.svg)](https://github.com/alejandroldz/football-project/actions/workflows/ci.yml)

Pipeline para descargar partidos de LaLiga, calcular variables históricas y
predecir el resultado 1X2.

## Datos

El histórico sale de [Football-Data.co.uk](https://www.football-data.co.uk/)
(resultados, estadísticas, xG y cuotas). Los resultados recientes entre
descargas completas salen de [football-data.org](https://www.football-data.org/)
y, si falla, de [Fixture Download](https://fixturedownload.com/), que también
da el calendario. [Understat](https://understat.com/) es un proveedor opcional
de xG que no se usa por defecto. Por qué se usan así: ver
[Decisiones de diseño](#decisiones-de-diseño).

### Licencia y uso de los datos

- **Football-Data.co.uk** aporta resultados, estadísticas y cuotas históricas, además de cuotas para partidos futuros. Su política permite el uso personal y la investigación académica con descargas manuales o automatización ligera, hasta dos veces por semana. También restringe el uso comercial y los proyectos de entrenamiento de IA con descargas intensivas. La política no concede un permiso explícito para redistribuir sus CSV. [Política de uso de Football-Data.co.uk](https://football-data.co.uk/contact.php)
- **football-data.org** (plan gratis) aporta los resultados de la actualización ligera. Exige una clave propia (`FOOTBALL_DATA_API_KEY`), que no puede estar en repositorios de código abierto, permite 10 llamadas por minuto en el plan gratis y obliga a mostrar en la web o la app el texto "Football data provided by the Football-Data.org API" (sale al pie de la página Modelo). [Condiciones de football-data.org](https://www.football-data.org/client/register)
- **Fixture Download** aporta el calendario por defecto y es la reserva de resultados de la ligera. Sus términos permiten la descarga para uso personal y no comercial y restringen la republicación sin permiso escrito. [Términos de Fixture Download](https://fixturedownload.com/terms)
- **Understat** es una fuente opcional de xG. No he podido verificar una licencia abierta para redistribuir sus datos. [Understat](https://understat.com/)
- **The Odds API** es una fuente opcional de cuotas. Sus términos permiten mostrar los datos en una aplicación, calcular valores derivados y entrenar modelos. Prohíben revender las cuotas como un servicio de datos. [Términos de The Odds API](https://the-odds-api.com/terms-and-conditions.html)

Si ya existen datos, el dataset se descarga de manera incremental por defecto. (DATASET_INCREMENTAL=true en .env)

### Actualización continua

El despliegue se actualiza solo en dos modos:

- **Ligera** (cada `MINUTOS_ENTRE_LIGERAS` minutos, 30 por defecto): solo
  añade los resultados con marcador, recalcula Elo y predicciones con los
  modelos ya entrenados y las cuotas guardadas. No descarga de
  Football-Data ni reentrena. Los resultados salen de football-data.org
  (requiere `FOOTBALL_DATA_API_KEY`; sin clave se omite) y, si falla o
  responde vacío, de fixturedownload. Corre con la web en marcha. Antes de
  empezar hace una comprobación barata (una llamada): si no hay resultados
  nuevos, no toca nada. Solo si los hay, para la API unos segundos mientras
  trabaja (Streamlit sigue vivo) y la vuelve a arrancar al terminar. Si nada
  cambió, no publica nada.
- **Completa** (semanal): cada `DIAS_REENTRENO` días desde la última,
  descarga la temporada actual de Football-Data (estadísticas y xG incluidos), reentrena
  los modelos y renueva las cuotas. Es la única que para la web y muestra el
  aviso de mantenimiento. Cadencia configurable con `DIAS_REENTRENO` (7 por
  defecto) y forzable con `FORCE_FULL=true`.

Los datos nuevos nunca pisan los guardados: un partido existente solo rellena
valores vacíos. Dos excepciones: si el calendario de la fuente trae otra fecha
u hora (partido aplazado), se corrigen con cualquier ejecución, y si el
marcador difiere, la ligera conserva el guardado y la descarga completa deja
ganar a Football-Data (y el cambio queda en el log). Un partido se identifica
por temporada y equipos, así que un aplazado sigue siendo el mismo partido.
Todas las horas de inicio están en hora de Madrid: la hora de Football-Data.co.uk
(Reino Unido) se convierte al leerla.
Un partido que entra por la ligera lleva solo el marcador: sus estadísticas y
xG se rellenan en la siguiente completa.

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
- **ML 1X2** (`ml_1x2/`) y **ML goles** (`ml_goals/`): entrenan los modelos y hacen las inferencias.
- **GenAI** (`genai/`): genera respuestas sobre una predicción. Sus providers
  son `groq`, `huggingface`, `nvidia` y `mock`.
- **Pipeline de calidad** (`loader.py`, `validate.py`, `metrics.py` y
  `cli.py`): carga, valida, calcula métricas y expone el CLI.
- **API** (`api/`): expone los servicios de datos, ML y GenAI mediante FastAPI.
- **Frontend** (`frontend/`): aplicación Streamlit (`LaLiga Analytics`) que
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
| `POST` | `/next-matches/analyze` | Predicción + análisis LLM de un próximo partido |
| `POST` | `/next-matches/bets` | Predicción + estrategia de apuestas LLM |
| `POST` | `/chat` | Conversación libre con el agente de lenguaje |

### Levantar el frontend (Streamlit)

```bash
streamlit run frontend/streamlit_app.py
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

```text
football-project/
├── .github/workflows/{ci.yml,pipeline-legacy.yml}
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
│   │   ├── config.py
│   │   ├── factory.py
│   │   ├── main.py
│   │   ├── descargar_laliga.py
│   │   ├── esquema.py        (columnas, tipos y reglas comunes)
│   │   ├── devig.py
│   │   ├── interfaces/match_data_provider.py
│   │   ├── providers/football_data.py
│   │   ├── providers/football_data_org.py
│   │   ├── providers/resultados.py   (cadena de resultados)
│   │   ├── providers/understat.py
│   │   └── scripts/{elo.py,equipos.py,metricas_acumuladas.py}
│   ├── next_matches/        (calendario y cuotas de próximos partidos)
│   ├── deployment/{service.py,update.py,maintenance.py}
│   ├── composicion.py       (proveedores de cada ejecución)
│   ├── pipeline.py
│   ├── repositories/
│   │   ├── config.py
│   │   ├── datos.py         (repositorios que recibe la actualización)
│   │   ├── factory.py       (único punto donde se elige el medio)
│   │   ├── formato.py       (validar, unir y reglas del historial: funciones comunes)
│   │   ├── ids_modelos.py   (identificadores de los modelos)
│   │   ├── snapshot.py      (versiones y puntero en R2)
│   │   ├── interfaces/      (cinco: partidos, proximos, historial, estado, modelo)
│   │   └── implementations/
│   │       ├── csv/         (partidos.py, proximos.py, historial.py, estado.py, modelos.py, ficheros.py)
│   │       ├── r2/          (los mismos cinco, más cliente.py y objetos.py)
│   │       └── memory/      (los mismos cinco, para tests)
│   ├── analitica/           (analytics.py y cache.py de la API)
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
│   │   ├── app.py           (create_app(datos, llm, calendario))
│   │   ├── deps.py
│   │   ├── main.py          (crear(): compone datos, LLM y calendario; arranca uvicorn)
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

## Actualización automática

En Render, un proceso del contenedor (`deployment/service.py`) revisa cada 60 segundos si toca actualizar. Al arrancar actualiza enseguida. Después repite la ligera cada `MINUTOS_ENTRE_LIGERAS` minutos y, cuando han pasado `DIAS_REENTRENO` días desde la última completa, hace la completa (ver [Actualización continua](#actualización-continua)). La actualización trabaja sobre una copia de trabajo y, solo si algo cambió, publica una versión nueva en Cloudflare R2. Si una ejecución falla, conserva la versión anterior y lo vuelve a intentar pasada una hora. El pipeline también tiene un tiempo máximo de 30 minutos.

Para ejecutar el pipeline sobre los archivos locales:

```bash
uv run python -m football_project.pipeline
```

Para forzar a mano la actualización completa o la ligera sobre los archivos locales:

```bash
FORCE_FULL=true uv run python -m football_project.deployment.update
UPDATE_COMPLETO=false uv run python -m football_project.deployment.update
```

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
el pipeline (o `uv run python -m football_project.ml_goals.train`
y con `--sin_cuotas`, que guarda en `models/goals/sin_cuotas`) para generarlos. Hasta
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

Docker Compose monta `data/` y `models/` para trabajar con los archivos locales. La web está en `http://localhost:8501`.

```bash
cp .env.docker.example .env
docker compose up --build
```

## Despliegue en Render

El Blueprint crea un servicio web. Streamlit escucha en el puerto público de Render y FastAPI escucha en `127.0.0.1:8000` dentro del mismo contenedor. Los repositorios conservan las mismas interfaces. En local se usa el proveedor CSV. Tras la primera publicación en Render, FastAPI usa el proveedor R2 para partidos, calendario e historial; el pipeline trabaja con CSV temporales.

### Configuración externa

1. Crea un bucket privado de Cloudflare R2 y un token **Object Read & Write** limitado a ese bucket. [Credenciales de R2](https://developers.cloudflare.com/r2/api/tokens/)
2. Vincula el Blueprint en Render a la rama del despliegue. Configura `R2_ENDPOINT_URL`, `R2_BUCKET`, `R2_ACCESS_KEY_ID` y `R2_SECRET_ACCESS_KEY` en el panel. El endpoint suele tener formato `https://<ACCOUNT_ID>.r2.cloudflarestorage.com`. Una vez verificado el servicio unificado, se pueden retirar los servicios anteriores para dejar de consumir su cuota.
3. En cron-job.org, programa un **GET cada 10 minutos** (`*/10 * * * *`) a `https://<servicio>.onrender.com/_stcore/health`. Comprueba que devuelve HTTP 200. Ese monitor mantiene el servicio activo entre visitas. El calendario de actualización lo gestiona el contenedor. [cron-job.org](https://cron-job.org/en/)

### Persistencia y recuperación

Cada repositorio R2 lee y escribe sus propios archivos en el bucket. El pipeline recupera los archivos de la última publicación o usa los iniciales si el bucket está vacío. Cuando termina, sube los archivos a una carpeta nueva en R2 y actualiza la referencia a la versión publicada. FastAPI arranca con esa versión y los modelos correspondientes. [Consistencia de R2](https://developers.cloudflare.com/r2/reference/consistency/)

### Límites del plan gratuito

- Render detiene la instancia tras 15 minutos sin peticiones. El monitor reduce las pausas por inactividad, aunque todavía puede haber reinicios. R2 conserva el estado entre arranques. [Render Free](https://render.com/docs/free)
- Una instancia activa durante un mes de 31 días consume 744 de las 750 horas gratuitas del workspace. Los demás servicios gratuitos del mismo workspace también cuentan para esa cuota. [Cuota mensual](https://render.com/docs/free#monthly-usage-limits)
- Streamlit, FastAPI y el pipeline comparten los 512 MB del servicio gratuito. Por eso la actualización ligera para la API mientras trabaja y la completa para toda la web. Detalle en [Decisiones de diseño](#decisiones-de-diseño). [Recursos del plan gratuito](https://render.com/articles/from-side-project-to-production-scaling-your-first-app)
- Las versiones viejas de R2 no se borran solas. Hay que crear en Cloudflare una regla de ciclo de vida que borre los objetos del prefijo `football/versions/` a los 30 días (R2, Settings del bucket, Object lifecycle rules). Esa regla no está en el código: la configura el dueño del bucket. No debe afectar a `football/current.json` (el puntero) ni a otros objetos fuera de `football/versions/`. Aviso: la versión activa también vive bajo ese prefijo y solo se republica cuando hay cambios; si pasaran más de 30 días sin publicar (por ejemplo, en el parón de verano), la regla borraría la versión en uso. Con una completa semanal publicando en temporada no ocurre, pero conviene vigilarlo fuera de temporada.

## Decisiones de diseño

### Por qué no se usa Football-Data.co.uk para todo

Es la única fuente con estadísticas, xG y cuotas, y por eso es la base del histórico. Pero publica los resultados con días de retraso (el 29 de noviembre de 2026 seguía en el 23) y su política solo permite una automatización ligera, hasta dos veces por semana. Por eso se usa una vez por semana, en la actualización completa. Los resultados de entre semana vienen de otra fuente.

### Por qué football-data.org primero y Fixture Download de respaldo

- **football-data.org** tiene condiciones claras: clave propia, atribución visible y 10 llamadas por minuto. No prohíbe guardar los marcadores, aunque tampoco lo autoriza de forma expresa. La actualización ligera gasta una sola llamada, así que va muy por debajo del límite. En una prueba del 5 de diciembre de 2026 el plan gratis llevaba menos de 24 horas de retraso. Solo se guarda el marcador final.
- **Fixture Download** no necesita clave, pero sus términos son más estrictos: uso personal y no comercial, sin republicar sin permiso escrito. Por eso queda de respaldo.
- La cadena (`dataset/providers/resultados.py`) prueba las fuentes en ese orden y pasa a la siguiente si una falla o devuelve la tabla vacía. Sin `FOOTBALL_DATA_API_KEY`, football-data.org se omite y solo se usa Fixture Download.
- El orden está fijo en el código, sin variable de entorno.

### Memoria en Render Free (512 MB)

Streamlit, FastAPI y el trabajo de actualización juntos no caben. En una medición en Render: la API ocupa unos 242 MB, Streamlit unos 56 MB y la actualización unos 246 MB, 544 MB en total. Por eso:

- La ligera hace antes una comprobación barata. Si no hay resultados nuevos, no copia nada ni para la API.
- Si los hay, para solo la API mientras trabaja. Streamlit sigue vivo y la API vuelve al terminar.
- La completa, que reentrena y es más pesada, para también la web y muestra la página de mantenimiento.
- En una ejecución ligera real con los datos de producción, el proceso de actualización llegó a unos 376 MB. Con la API parada y Streamlit en unos 56 MB cabe en los 512 MB.
- Los hilos de cálculo se limitan a uno (`OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`) y se devuelve la memoria al sistema tras recalcular las features.

### Ligera cada 30 minutos y completa cada semana

- **Ligera** (`MINUTOS_ENTRE_LIGERAS`, 30 por defecto): añade resultados con marcador, recalcula Elo y métricas, y predice con los modelos ya entrenados. Es barata: una llamada y pandas sobre CSV pequeños, sin reentrenar.
- **Completa** (`DIAS_REENTRENO`, 7 por defecto): descarga la temporada de Football-Data, rellena estadísticas y xG, renueva cuotas y reentrena.
- Recalcular todo cada 30 minutos daría datos más frescos, pero choca con el límite de memoria, con la política de Football-Data.co.uk y obligaría a parar la API cada vez. La completa semanal deja los datos consistentes.

### Por qué no se escribe directo en R2

Cada actualización trabaja sobre una copia de trabajo. Si algo cambió, sube todos los archivos a una carpeta nueva (`football/versions/<id>/`) y mueve un único puntero (`football/current.json`) con una escritura condicional por ETag. Las versiones publicadas no se modifican nunca.

R2 no permite cambiar varios archivos a la vez de forma atómica. Escribir directo dejaría unos segundos con un archivo nuevo y otro viejo (por ejemplo, el partido ya en el historial pero todavía en próximos). Con el puntero, la API ve la versión vieja completa o la nueva completa. El coste es que la API se reinicia para leer la versión nueva, y que las versiones viejas se acumulan en el bucket.

### Repositorios inyectados

La actualización y la API reciben un objeto `Datos` con los repositorios de histórico, Elo, features, próximos partidos, estado e historial, y una función para los modelos (`repositories/datos.py`). Solo `repositories/factory.py` decide el medio, según `DATABASE_PROVIDER`: `csv` (una carpeta), `r2` o `memory` (solo tests).

Hay una interfaz por tipo de dato y, por cada medio, una clase independiente que la implementa directamente: `CsvMatchRepository`, `R2MatchRepository`, `MemoryMatchRepository`, y así con los cinco tipos. No hay clase base ni almacén de bytes común. Cada clase lee y escribe lo suyo. Lo que es igual en todos los medios (validar, unir, reglas del historial, formato de los archivos) vive en funciones sueltas de `repositories/formato.py`, así que el formato publicado es idéntico en los tres. Lo que sí es propio de cada medio: la escritura atómica y el sello en carpeta (`csv/ficheros.py`), y la escritura condicional por ETag en R2 (`r2/objetos.py`).

Un test de contrato recorre los tres medios con la misma lógica, y otro comprueba que carpeta y R2 publican los mismos bytes en las mismas rutas. Con eso, la lógica de encima no depende de qué medio se use. Igual con los proveedores externos: cada fábrica (datos, cuotas, LLM) es un diccionario nombre a proveedor. Los proveedores solo descargan y los repositorios solo guardan.

Límites actuales: el servicio de despliegue sigue conociendo R2 y CSV a la vez para publicar versiones.

### Backtest: por qué valen las features atrasadas hasta una semana

Entre completas, un partido nuevo no tiene xG, tiros ni córners, así que las features llevan hasta una semana de retraso. Para ver cuánto importa, se compararon features completas con features con el xG vacío en 194 partidos de este año, con los modelos sin cuotas:

| Modelo | Log-loss con features completas | Con xG vacío |
|--------|------|------|
| 1X2 sin cuotas | 0,9236 | 0,9299 |
| Goles (más de 2,5) | 0,6386 | 0,6412 |

Es un empeoramiento de unos 0,006 de log-loss en el 1X2 y de 0,003 en goles, y las predicciones se mueven menos de 0,5 puntos porcentuales. El pronóstico cambia en un 1 o 2 % de los partidos. Dos matices: los modelos ya habían visto esos partidos al entrenar, así que los valores absolutos son optimistas (la diferencia entre variantes sí es válida), y no se probó la variante con cuotas. Este backtest no está en el repositorio.

### Limitaciones conocidas

- El xG, los tiros y los córners solo llegan con la completa semanal. Un partido recién jugado entra solo con marcador y esos campos quedan vacíos hasta 7 días aproximadamente.
- El xG sale de las columnas de Football-Data.co.uk. Understat es opcional, no se usa por defecto y no se ha verificado una licencia para redistribuir sus datos. El 5 de diciembre de 2026 estaba caído.
- La ligera no actualiza cuotas: reutiliza las guardadas, y los partidos sin cuota usan el modelo sin cuotas.
- Si football-data.org y Fixture Download fallan, la ligera lo registra y no actualiza hasta el siguiente ciclo.
- El plan gratis de football-data.org tiene retraso (menos de 24 h en la prueba) y un límite de 10 llamadas por minuto.
- Un partido que llega por la ligera con un marcador distinto al guardado no lo cambia. Solo la completa corrige marcadores. La ligera sí corrige la fecha y la hora de un partido aplazado.
- En la web, un xG que falta se muestra como "—" y no se dibuja como 0.
- Las versiones antiguas de R2 no se borran solas. Falta la regla de ciclo de vida de 30 días en Cloudflare (ver [Límites del plan gratuito](#límites-del-plan-gratuito)).
- Pendiente: unificar la configuración en un único `Settings.from_env`. Hoy hay tres clases de configuración (datos, repositorios y modelo de lenguaje) que leen el entorno al importar.

## Qué haré en el Proyecto III

Para el Proyecto III quiero que el proyecto se pueda usar semana a semana, desde que salen los próximos partidos hasta que se conocen los resultados. En `main` ya he incorporado estos cambios desde `proyecto-2`:

- **Datos y próxima jornada.** He añadido la descarga incremental y la generación del calendario con Elo, forma reciente y otras métricas calculadas antes de cada partido. El calendario y las cuotas tienen proveedores separados. Así puedo cambiar la fuente de cuotas o trabajar sin ellas. Con el de-vig calculo probabilidades de mercado quitando el margen de la casa para poder compararlas con las del modelo.
- **Predicciones 1X2 y de goles.** He separado los dos modelos. El primero estima victoria local, empate o victoria visitante. El segundo permite estimar goles, marcadores y líneas de goles. Ambos tienen una variante sin cuotas para poder predecir partidos para los que todavía no hay precios de mercado.
- **Historial de predicciones.** Guardo las predicciones 1X2 y de goles antes de conocer el resultado. Cuando llegan los marcadores, la API cruza los datos y muestra qué se acertó. Esto permite revisar las predicciones publicadas en su momento y seguir la evolución del modelo.
- **API y aplicación.** He añadido FastAPI para exponer datos, métricas y predicciones, y Streamlit para consultar la jornada, cada partido, los goles, la clasificación, los equipos, la liga, el modelo y el historial. La API y la interfaz se ejecutan en servicios separados y he añadido caché para evitar lecturas y cálculos repetidos.
- **Analista y chat.** He integrado las explicaciones y el análisis de apuestas en la página de partido mediante la API. El chat usa herramientas del proyecto para consultar datos y combinar las predicciones 1X2 y de goles. Uso `mock` por defecto para poder probar todo sin credenciales y mantengo la predicción disponible aunque falle el proveedor de lenguaje.
- **Actualización y despliegue.** Un solo servicio ejecuta Streamlit, FastAPI y la actualización (ligera cada 30 minutos y completa semanal). R2 conserva los datos y modelos aunque el disco local de Render se borre. [Despliegue en Render](#despliegue-en-render)
- **Pruebas e instalación.** He ampliado las pruebas de CI para cubrir datos, modelos, calendario, API, analista, historial y pipeline. He añadido `requirements.txt` para poder instalar las dependencias con `pip` y he documentado las fuentes y sus condiciones de uso.

Para cerrar el Proyecto III, quiero comprobar en Render que la actualización y el siguiente arranque recuperan juntos el calendario, el historial y los modelos, y comparar con más jornadas las predicciones con cuotas, sin cuotas y las probabilidades del mercado. Antes de activar la publicación automática con datos de terceros, queda confirmar que las fuentes permiten el uso y la redistribución previstos.
