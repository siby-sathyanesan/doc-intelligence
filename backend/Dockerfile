# syntax=docker/dockerfile:1

# Python version is a build arg so it can be changed in one place.
ARG PYTHON_VERSION=3.13

# ============================================================================
# Builder stage: installs locked dependencies with uv into an isolated venv.
# The C toolchain and -dev headers live ONLY here and never ship.
# ============================================================================
FROM python:${PYTHON_VERSION}-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Build-time system dependencies, only needed if a package falls back to an sdist.
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libc6-dev \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# UV_PYTHON_DOWNLOADS=0: use the image's Python so the venv works in the runtime stage.
# UV_PROJECT_ENVIRONMENT: venv outside /app so bind mounts never shadow it.
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0 \
    UV_PROJECT_ENVIRONMENT=/opt/venv

WORKDIR /app

# Dependencies only (cached until pyproject.toml / uv.lock change).
# Includes the dev group because tests, ruff and mypy run inside the container.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    uv sync --frozen --no-install-project

# ============================================================================
# Runtime stage: slim image, no compiler toolchain, no uv.
# postgresql-client provides libpq5 (for asyncpg tooling) and pg_isready
# (used by the entrypoint readiness wait).
# ============================================================================
FROM python:${PYTHON_VERSION}-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Pre-built virtual environment from the builder stage (same path, so it stays valid).
COPY --from=builder /opt/venv /opt/venv

COPY app/ ./app/
COPY scripts/ ./scripts/
COPY alembic/ ./alembic/
COPY alembic.ini .

COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["/entrypoint.sh"]
