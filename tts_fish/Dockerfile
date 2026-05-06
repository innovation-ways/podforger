# Fish Speech 1.5 TTS Service for PodForger
# Based on working chatterbox/f5 Dockerfiles - CUDA 12.8 with Python 3.10

FROM nvidia/cuda:12.8.0-devel-ubuntu22.04

# Prevent interactive prompts
ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1

# Python and system dependencies
# Fish Speech requires: portaudio19-dev, libsox-dev for audio processing
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3.10 \
    python3.10-venv \
    python3.10-dev \
    python3-pip \
    git \
    libsndfile1 \
    libsox-dev \
    portaudio19-dev \
    xz-utils \
    wget \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install FFmpeg 7.x static build (has dynaudnorm, speechnorm, loudnorm filters)
RUN wget -q https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz \
    && tar xf ffmpeg-release-amd64-static.tar.xz \
    && mv ffmpeg-*-amd64-static/ffmpeg /usr/local/bin/ \
    && mv ffmpeg-*-amd64-static/ffprobe /usr/local/bin/ \
    && rm -rf ffmpeg-* \
    && ffmpeg -version | head -1

# Set Python 3.10 as default
RUN update-alternatives --install /usr/bin/python python /usr/bin/python3.10 1 \
    && update-alternatives --install /usr/bin/pip pip /usr/bin/pip3 1

# Create app directory
WORKDIR /app

# Upgrade pip
RUN pip install --no-cache-dir --upgrade pip setuptools wheel

# Install PyTorch with CUDA 12.8 support FIRST (before any other deps)
# This matches the approach that works with RTX 50-series (Blackwell)
RUN pip3 install --no-cache-dir torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128

# Install tts_common first (shared TTS infrastructure)
COPY tts_common /app/tts_common
RUN pip install --no-cache-dir /app/tts_common

# Install Fish Speech from GitHub (not available on PyPI as 1.5)
# Fish Speech 1.5 has Dual-AR architecture for high-quality TTS
RUN pip install --no-cache-dir \
    "git+https://github.com/fishaudio/fish-speech.git@v1.5.0" \
    fastapi>=0.109.0 \
    uvicorn>=0.27.0 \
    structlog>=24.1.0 \
    pydantic>=2.0.0 \
    pydantic-settings>=2.0.0 \
    asyncpg>=0.29.0 \
    sqlalchemy>=2.0.0 \
    httpx>=0.26.0 \
    numpy>=1.24.0 \
    scipy>=1.10.0 \
    soundfile>=0.12.0 \
    pydub>=0.25.0 \
    huggingface_hub>=0.20.0

# Copy Fish Speech service and install package
COPY tts_fish /app/tts_fish
WORKDIR /app/tts_fish
RUN pip install --no-cache-dir -e .

# Create non-root user for security
RUN useradd -m -u 1000 ttsuser

# Create directories for voices, output, and models with correct ownership
RUN mkdir -p /voices /output /models && \
    chown -R ttsuser:ttsuser /app /voices /output /models

# HuggingFace cache directory - use /models for persistent storage
# Models will be downloaded to /models/fish-speech-1.5/ via snapshot_download(local_dir=...)
ENV HF_HOME=/models
ENV TRANSFORMERS_CACHE=/models
RUN mkdir -p /models && chmod -R 777 /models

# torch.compile cache directory (for accelerated mode)
ENV TORCH_COMPILE_CACHE_DIR=/root/.cache/torch_compile
RUN mkdir -p /root/.cache/torch_compile && chmod -R 777 /root/.cache/torch_compile

# Environment variables
ENV PYTHONPATH=/app/src:/app/tts_fish/src
ENV DEVICE=cuda
ENV GPU_DEVICE=cuda
ENV VOICES_DIR=/voices
ENV OUTPUT_DIR=/output
ENV MODELS_DIR=/models
ENV HOST=0.0.0.0
ENV PORT=8000

# Fish Speech specific defaults
ENV COMPILE=false
ENV PRECISION=bfloat16
ENV TOP_P=0.7
ENV TEMPERATURE=0.7
ENV REPETITION_PENALTY=1.2

# Expose port
EXPOSE 8000

# Health check with 180s start period for model loading (Fish Speech models are larger)
HEALTHCHECK --interval=30s --timeout=10s --start-period=180s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

# Run as root for GPU access (common for ML containers)
# USER ttsuser

# Run the service
CMD ["python", "-m", "fish_service.main"]
