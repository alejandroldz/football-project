# Uso de IA

## IA durante el desarrollo

Durante el desarrollo usé OpenCode con las cuotas gratuitas que ofrece, junto
con Nemotron de NVIDIA. En la fase final también usé Codex. Me apoyé en estas
herramientas para implementar partes concretas del proyecto. En cada tarea yo
marcaba qué había que resolver y revisaba las propuestas antes de incorporarlas.

Yo dirigí el desarrollo, supervisé todo el trabajo realizado con ayuda de la
IA y tomé todas las decisiones de diseño, incluida la arquitectura del código, 
entrenamiento de modelos y la infraestructura de producción, entre otros.
Decidía qué propuestas aceptar, ajustar o descartar según cómo encajaban en el
proyecto y qué efecto tenían sobre lo que ya funcionaba.

Para mí, la prueba de que domino el proyecto es que podría seguir manteniéndolo,
depurándolo y ampliándolo por mi cuenta si mañana desaparecieran estas
herramientas. Sé cómo encajan las piezas y cómo se desacoplan, por qué se tomaron las decisiones
principales y dónde buscar si algo falla. Revisar y entender los cambios antes
de incorporarlos es lo que me permitió conservar esa autonomía.

## Proveedores del analista de la aplicación

- **Principal:** Groq, mediante su cliente oficial (`GROQ_API_KEY`, modelo `qwen/qwen3.8-27b`, configurable mediante `GROQ_MODEL`).
- **Alternativos:**
  - NVIDIA (`NVIDIA_API_KEY`, modelo `nvidia/nemotron-3.5-super-vl-120b-a12b`).
  - Hugging Face Inference API (`HF_TOKEN`, modelo `Qwen/Qwen2.5-72B-Instruct`).
- **Tests / CI:** `LLM_PROVIDER=mock` (sin llamadas externas, respuesta determinista).

## Tarea

El analista usa generación de texto en modo chat para explicar los pronósticos
de LaLiga y responder preguntas sobre partidos, equipos y la competición. En
el análisis de un partido, pone las probabilidades de victoria local, empate y
victoria visitante (1X2) en contexto con datos como la forma reciente y el
rendimiento ofensivo y defensivo. En el chat, puede consultar estadísticas y
pronósticos mediante las tools implementadas.

## Papel del modelo de lenguaje

Los modelos predictivos del proyecto calculan las probabilidades 1X2 y los goles
esperados a partir de los datos preparados por el pipeline. El modelo de
lenguaje recibe esos resultados o los consulta mediante las tools del
chat y redacta una explicación en lenguaje natural. Si el proveedor de IA
falla al explicar un partido, la API conserva el pronóstico y avisa de que el
análisis no está disponible.

Las claves de API se configuran mediante variables de entorno. El fichero
`.env.example` documenta los nombres de las variables.
