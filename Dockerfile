FROM python:3.12-slim AS builder
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
FROM python:3.12-slim
WORKDIR /app
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH=/app/src PYTHONUNBUFFERED=1
COPY --from=builder /app/.venv .venv/
COPY data/ seed/data/
COPY models/ seed/models/
COPY src/ src/
COPY frontend/ frontend/
COPY .streamlit/ .streamlit/
# Icono para "Añadir a pantalla de inicio" de iOS (Streamlit solo sirve favicon) e idioma de la página en español.
RUN python -c "p='/app/.venv/lib/python3.12/site-packages/streamlit/static/index.html'; s=open(p).read().replace('<html lang=\"en\">', '<html lang=\"es\">', 1); open(p,'w').write(s.replace('<head>', '<head><link rel=\"apple-touch-icon\" href=\"/app/static/apple-touch-icon.png\">', 1))"
RUN useradd --create-home appuser
USER appuser
CMD ["python", "-m", "football_project.deployment.service"]
