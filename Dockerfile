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
RUN useradd --create-home appuser
USER appuser
CMD ["python", "-m", "football_project.deployment.service"]
