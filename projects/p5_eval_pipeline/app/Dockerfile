# Production AI Engineering Platform — Dockerfile
#
# Multi-stage build for minimal production image.
#
# Stage 1: Builder — install dependencies with uv
# Stage 2: Runtime — copy only what's needed
#
# Build:  docker build -t ai-platform .
# Run:    docker run -p 8000:8000 -e API_KEYS=your-key ai-platform

# ---------------------------------------------------------------------------
# Stage 1: Builder
# ---------------------------------------------------------------------------
FROM python:3.11-slim AS builder

# Install uv
RUN pip install --no-cache-dir uv

WORKDIR /build
COPY pyproject.toml .

# Create venv + install dependencies (no dev extras)
RUN uv venv .venv && \
    . .venv/bin/activate && \
    uv pip install fastapi uvicorn pydantic pydantic-settings python-dotenv python-multipart

# ---------------------------------------------------------------------------
# Stage 2: Runtime
# ---------------------------------------------------------------------------
FROM python:3.11-slim AS runtime

# Non-root user for security
RUN groupadd -r platform && useradd -r -g platform platform

WORKDIR /app

# Copy venv from builder
COPY --from=builder /build/.venv /app/.venv

# Copy application source
COPY src/ ./src/

# Set Python path
ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONPATH="/app/src"

# Platform configuration defaults
ENV HOST=0.0.0.0
ENV PORT=8000
ENV LOG_LEVEL=INFO
ENV ENVIRONMENT=production
ENV AUTH_ENABLED=true
ENV API_KEYS=change-me-in-production

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

# Switch to non-root user
USER platform

EXPOSE 8000

CMD ["uvicorn", "platform.api:app", "--host", "0.0.0.0", "--port", "8000"]
