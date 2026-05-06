# PodForger FastAPI Backend Dockerfile
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies including FFmpeg and Playwright browser dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    gcc \
    postgresql-client \
    ffmpeg \
    tini \
    # Playwright browser dependencies
    libnss3 \
    libnspr4 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libdbus-1-3 \
    libxkbcommon0 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libasound2 \
    libatspi2.0-0 \
    libxshmfence1 \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user and group for security
# Using UID/GID 1000 which is standard for the first non-root user
RUN groupadd --gid 1000 podforger \
    && useradd --uid 1000 --gid podforger --shell /bin/bash --create-home podforger

# Copy requirements first for better layer caching
COPY --chown=podforger:podforger requirements.txt .
COPY --chown=podforger:podforger requirements-test.txt .

# Install Python dependencies (as root for system-wide installation)
RUN pip install --no-cache-dir -r requirements.txt

# Install test dependencies (needed for test workers)
RUN pip install --no-cache-dir -r requirements-test.txt

# Set Playwright browsers path to user-accessible location
ENV PLAYWRIGHT_BROWSERS_PATH=/home/podforger/.cache/ms-playwright

# Install Playwright browsers (chromium for content extraction)
# Need to run as podforger user to install in correct location
RUN mkdir -p /home/podforger/.cache \
    && chown -R podforger:podforger /home/podforger/.cache \
    && su podforger -c "playwright install chromium"

# Copy application code with correct ownership
COPY --chown=podforger:podforger . .

# Copy entrypoint scripts and make them executable
COPY --chown=podforger:podforger entrypoint.sh /entrypoint.sh
COPY --chown=podforger:podforger entrypoint-e2e.sh /app/entrypoint-e2e.sh
RUN chmod +x /entrypoint.sh /app/entrypoint-e2e.sh

# Create necessary directories with correct ownership
RUN mkdir -p /app/audio_files /app/logs /app/data \
    && chown -R podforger:podforger /app

# Switch to non-root user for runtime security
USER podforger

# Expose port (ports > 1024 don't require root)
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Set entrypoint: tini as PID 1 to properly reap zombie child processes
# (prevents Playwright headless_shell zombies from accumulating)
ENTRYPOINT ["/usr/bin/tini", "--", "/entrypoint.sh"]

# Default command (can be overridden in docker-compose)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
