FROM python:3.12-slim AS base
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1
COPY docker/install-packages.sh /usr/local/bin/install-packages
RUN chmod +x /usr/local/bin/install-packages && install-packages
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev || uv sync --no-dev

FROM base AS runtime
COPY . .
RUN chmod +x /app/docker/entrypoint.sh
ENTRYPOINT ["/app/docker/entrypoint.sh"]
EXPOSE 8000
CMD ["uv", "run", "gunicorn", "listing_insights.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "60"]
