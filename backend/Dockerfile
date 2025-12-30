# PodForger FastAPI Backend Dockerfile
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies including FFmpeg and Playwright browser dependencies
RUN apt-get update && apt-get install -y \
    curl \
    gcc \
    postgresql-client \
    ffmpeg \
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

# Copy requirements
COPY requirements.txt .
COPY requirements-test.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Install test dependencies (needed for test workers)
RUN pip install --no-cache-dir -r requirements-test.txt

# Install Playwright browsers (chromium for content extraction)
RUN playwright install chromium

# Copy application code
COPY . .

# Copy entrypoint scripts and make them executable
COPY entrypoint.sh /entrypoint.sh
COPY entrypoint-e2e.sh /app/entrypoint-e2e.sh
RUN chmod +x /entrypoint.sh /app/entrypoint-e2e.sh

# Create audio files directory
RUN mkdir -p /app/audio_files

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Set entrypoint to run migrations before starting the app
ENTRYPOINT ["/entrypoint.sh"]

# Default command (can be overridden in docker-compose)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
