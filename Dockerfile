# =================================================================
# CareerMatch AI – Production Dockerfile
# =================================================================

# Stage 1: Runtime Base
FROM python:3.11-slim-bookworm

# Metadata
LABEL maintainer="CareerMatch AI Team"
LABEL description="AI-Powered Resume & Job Intelligence Platform"

# Prevent Python from writing .pyc files and enable unbuffered logging
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=5000 \
    DATABASE_PATH=/app/data/careermatch.db

# Set working directory
WORKDIR /app

# Install security updates & minimal runtime packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create a non-root system user and data directory
RUN groupadd -r appgroup && useradd -r -g appgroup -d /app -s /sbin/nologin appuser \
    && mkdir -p /app/data \
    && chown -R appuser:appgroup /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Copy application source code with non-root ownership
COPY --chown=appuser:appgroup . .

# Ensure data directory has full write permissions for SQLite
RUN chmod 775 /app/data

# Switch to non-root user for security
USER appuser

# Expose internal service port
EXPOSE 5000

# Container Healthcheck (Checks /api/health endpoint)
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/api/health')" || exit 1

# Production WSGI server execution
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--threads", "4", "--timeout", "120", "--access-logfile", "-", "--error-logfile", "-", "app:app"]
