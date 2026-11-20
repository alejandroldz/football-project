# Uso de IA

## Proveedor
- **Principal:** Groq, mediante su cliente oficial (`GROQ_API_KEY`).
- **Alternativos:**
  - NVIDIA (`NVIDIA_API_KEY`, modelo `nvidia/nemotron-3.5-super-vl-120b-a12b`).
  - Hugging Face Inference API (`HF_API_KEY`, modelo `Qwen/Qwen2.5-72B-Instruct`).
- **Tests / CI:** `LLM_PROVIDER=mock` (sin llamadas externas, respuesta determinista).

## Tarea
`chat.completions` (generación de texto / chat). Se usa para redactar un análisis
explicativo del partido a partir de las métricas y la predicción 1X2 calculadas
por el modelo scikit-learn local.

## Papel del modelo de lenguaje
Solo se acepta el texto generado por el proveedor de IA como apoyo explicativo
para el usuario. La predicción y sus probabilidades (1X2) provienen siempre del
modelo scikit-learn entrenado localmente (`models/model.joblib`) y de los datos
del pipeline; el modelo de lenguaje no sustituye al entrenamiento sklearn ni
toma la decisión de predicción.

Ningún token o clave de API se guarda en el repositorio.