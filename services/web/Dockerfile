FROM python:3.14-slim
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /usr/local/bin/uv
WORKDIR /app
ENV PATH="/app/.venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --locked --no-install-project --no-dev
COPY src ./src
RUN uv sync --locked --no-dev
USER 10001
CMD ["sh", "-c", "ai-demo db upgrade && exec uvicorn app.app:create_app --factory --host 0.0.0.0 --port 8000"]
