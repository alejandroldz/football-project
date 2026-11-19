# Uso de IA

- **Proveedor principal:** Groq, mediante su cliente oficial.
- **Tarea:** `chat.completions`, para generar un análisis textual de un partido
  usando las métricas y la predicción 1X2 calculadas por el proyecto.
- **Modelo:** se configura con `GROQ_MODEL` (por ejemplo,
  `qwen/qwen3.8-27b`).
- **Proveedor alternativo:** Hugging Face Inference API, con la misma tarea
  `chat_completion`; se configura con `HF_TOKEN` y `HF_MODEL`.
- **Credencial:** `GROQ_API_KEY` o `HF_TOKEN`, según el proveedor. No se guarda
  ningún token en el repositorio.
- **Modo de pruebas:** `LLM_PROVIDER=mock`, sin llamadas externas y con
  respuesta determinista.
- **Qué se acepta:** solo se usa el texto generado como apoyo explicativo; la
  predicción y sus probabilidades proceden del modelo scikit-learn/XGBoost y
  los datos del pipeline.
