#!/bin/sh
# entrypoint.sh — Punto de entrada de la API en contenedor (Render y local).
#
# Pobla los volúmenes persistentes (/app/data, /app/models) desde la semilla
# incluida en la imagen (/app/data_seed, /app/models_seed) si están vacíos.
# Así los CSV y el modelo ML persisten entre despliegues sin perder los datos
# ya presentes en el volumen.

set -e

SEED_DATA="/app/data_seed"
SEED_MODELS="/app/models_seed"

if [ -d "$SEED_DATA" ]; then
  echo "==> Verificando volumen de datos en /app/data ..."
  if [ ! -f /app/data/processed/laliga_features.csv ]; then
    echo "    Volumen de datos vacío. Poblando desde semilla..."
    mkdir -p /app/data
    cp -rn "$SEED_DATA"/. /app/data/
  else
    echo "    Volumen de datos ya poblado. Se conserva."
  fi
  # Los próximos partidos los regenera el pipeline diario en CI: se refrescan
  # desde la semilla para no dejar CSV antiguos (p. ej. sin columnas de cuotas).
  if [ -d "$SEED_DATA/next" ]; then
    echo "==> Actualizando próximos partidos desde la semilla ..."
    mkdir -p /app/data/next
    cp -f "$SEED_DATA"/next/*.csv /app/data/next/ 2>/dev/null || true
  fi
  # El historial de predicciones lo escribe el pipeline en CI: se refresca
  # desde la semilla para que cada despliegue muestre las filas nuevas.
  if [ -d "$SEED_DATA/history" ]; then
    echo "==> Actualizando historial de predicciones desde la semilla ..."
    mkdir -p /app/data/history
    cp -f "$SEED_DATA"/history/*.csv /app/data/history/ 2>/dev/null || true
  fi
fi

if [ -d "$SEED_MODELS" ]; then
  echo "==> Verificando volumen de modelos en /app/models ..."
  if [ ! -f /app/models/model.joblib ]; then
    echo "    Volumen de modelos sin modelo entrenado. Poblando desde semilla..."
    mkdir -p /app/models
    cp -rn "$SEED_MODELS"/. /app/models/
  else
    echo "    Volumen de modelos ya poblado. Se conserva."
  fi
  # El modelo de goles se añadió después: no debe faltar en volúmenes ya poblados.
  if [ -d "$SEED_MODELS/goals" ] && [ ! -f /app/models/goals/model.joblib ]; then
    echo "    Modelo de goles ausente. Poblando desde semilla..."
    mkdir -p /app/models
    cp -rn "$SEED_MODELS/goals" /app/models/
  fi
fi

echo "==> Iniciando API en puerto ${PORT:-8000} ..."
exec uvicorn football_project.api.app:create_app --factory --host 0.0.0.0 --port "${PORT:-8000}"


