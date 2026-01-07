# F5-TTS Service for PodForger
# Based on working chatterbox Dockerfile - single-stage build with CUDA 12.8

FROM nvidia/cuda:12.8.0-devel-ubuntu22.04

# Prevent interactive prompts
ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1

# Python and system dependencies with FFmpeg shared libraries for torchcodec
# Use Python 3.10 like chatterbox for compatibility
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3.10 \
    python3.10-venv \
    python3-pip \
    git \
    libsndfile1 \
    xz-utils \
    wget \
    curl \
    software-properties-common \
    && rm -rf /var/lib/apt/lists/*

# Install FFmpeg 7.x from PPA for shared libraries (required by torchcodec)
# torchcodec needs FFmpeg shared libraries (libavcodec.so, etc.)
RUN add-apt-repository -y ppa:ubuntuhandbook1/ffmpeg7 \
    && apt-get update \
    && apt-get install -y ffmpeg \
    && rm -rf /var/lib/apt/lists/* \
    && ffmpeg -version | head -1 \
    && ls -la /usr/lib/x86_64-linux-gnu/libav* | head -5

# Set Python 3.10 as default (matches chatterbox)
RUN update-alternatives --install /usr/bin/python python /usr/bin/python3.10 1 \
    && update-alternatives --install /usr/bin/pip pip /usr/bin/pip3 1

# Create app directory
WORKDIR /app

# Upgrade pip
RUN pip install --no-cache-dir --upgrade pip setuptools wheel

# Install PyTorch with CUDA 12.8 support FIRST (before any other deps)
# This matches the chatterbox approach that works with RTX 50-series (Blackwell)
RUN pip3 install --no-cache-dir torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128

# Install tts_common first (shared TTS infrastructure)
COPY tts_common /app/tts_common
RUN pip install --no-cache-dir /app/tts_common

# Install F5-TTS package and other dependencies first
RUN pip install --no-cache-dir \
    f5-tts>=1.0.0 \
    fastapi>=0.109.0 \
    uvicorn>=0.27.0 \
    structlog>=24.1.0 \
    pydantic>=2.0.0 \
    pydantic-settings>=2.0.0 \
    asyncpg>=0.29.0 \
    sqlalchemy>=2.0.0 \
    httpx>=0.26.0

# Copy F5 service and install package
COPY tts_f5 /app/tts_f5
WORKDIR /app/tts_f5
RUN pip install --no-cache-dir -e .

# Create non-root user for security
RUN useradd -m -u 1000 ttsuser

# Create directories for voices and output with correct ownership
RUN mkdir -p /voices /output /models && \
    chown -R ttsuser:ttsuser /app /voices /output /models

# HuggingFace cache directory
ENV HF_HOME=/root/.cache/huggingface
ENV TRANSFORMERS_CACHE=/root/.cache/huggingface
RUN mkdir -p /root/.cache/huggingface && chmod -R 777 /root/.cache

# Environment variables
ENV PYTHONPATH=/app/src:/app/tts_f5/src
ENV DEVICE=cuda
ENV GPU_DEVICE=cuda
ENV VOICES_DIR=/voices
ENV OUTPUT_DIR=/output
ENV MODELS_DIR=/models
ENV HOST=0.0.0.0
ENV PORT=8000

# Expose port
EXPOSE 8000

# Health check with 120s start period for model loading
HEALTHCHECK --interval=30s --timeout=10s --start-period=120s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

# Run as root for GPU access (common for ML containers)
# USER ttsuser

# Run the service
CMD ["python", "-m", "f5_service.main"]
