# Multi-stage Dockerfile for FlightScanner
# Uses uv for fast, reproducible installs

# ---------- Stage 1: Build ----------
FROM python:3.11-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

# Install dependencies first (layer caching)
COPY pyproject.toml ./
RUN uv pip install --system --no-cache -r pyproject.toml

# Copy source
COPY src/ src/

# ---------- Stage 2: Runtime ----------
FROM python:3.11-slim

WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy application source
COPY --from=builder /app/src /app/src
COPY alembic.ini alembic/

# Non-root user for security
RUN useradd --create-home appuser
USER appuser

EXPOSE 8000

CMD ["uvicorn", "flightscanner.app:app", "--host", "0.0.0.0", "--port", "8000"]
