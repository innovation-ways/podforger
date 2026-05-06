# Dia 1.6B TTS Service for PodForger
# CUDA 12.8 with Python 3.10 for RTX 50-series (Blackwell) support

FROM nvidia/cuda:12.8.0-devel-ubuntu22.04

# Prevent interactive prompts
ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1

# Python and system dependencies
# Dia requires: audio processing libraries
# FFmpeg is needed WITH shared libraries for torchcodec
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
    ffmpeg \
    libavcodec-dev \
    libavformat-dev \
    libavutil-dev \
    libswresample-dev \
    libavdevice-dev \
    && rm -rf /var/lib/apt/lists/* \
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

# Install Dia from GitHub (specific commit before config format change)
# Commit from May 28, 2025 - before PR #243 changed config format
# The model on HuggingFace uses the old config format
RUN pip install --no-cache-dir \
    "git+https://github.com/nari-labs/dia.git@2811af1c5f476b1f49f4744fabf56cf352be21e5" \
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

# Copy Dia service and install package
COPY tts_dia /app/tts_dia
WORKDIR /app/tts_dia
RUN pip install --no-cache-dir -e .

# CRITICAL: Reinstall PyTorch with CUDA 12.8 support LAST to fix version conflicts
# The old dia commit (May 2025) pulls in older PyTorch - we need 2.9+ for RTX 50-series
RUN pip3 install --no-cache-dir --force-reinstall \
    torch torchvision torchaudio \
    --index-url https://download.pytorch.org/whl/cu128

# Install torchcodec (required by torchaudio 2.9+ for audio loading)
RUN pip3 install --no-cache-dir torchcodec

# Verify PyTorch CUDA is working
RUN python -c "import torch; print(f'PyTorch: {torch.__version__}'); print(f'CUDA available: {torch.cuda.is_available()}')"

# Create non-root user for security
RUN useradd -m -u 1000 ttsuser

# Create directories for voices, output, and models with correct ownership
RUN mkdir -p /voices /output /models && \
    chown -R ttsuser:ttsuser /app /voices /output /models

# HuggingFace cache directory - use /models for persistent storage
# Models will be downloaded to /models/Dia-1.6B/
ENV HF_HOME=/models
ENV TRANSFORMERS_CACHE=/models
RUN mkdir -p /models && chmod -R 777 /models

# torch.compile cache directory (for accelerated mode)
ENV TORCH_COMPILE_CACHE_DIR=/root/.cache/torch_compile
RUN mkdir -p /root/.cache/torch_compile && chmod -R 777 /root/.cache/torch_compile

# Environment variables
ENV PYTHONPATH=/app/src:/app/tts_dia/src
ENV DEVICE=cuda
ENV GPU_DEVICE=cuda
ENV VOICES_DIR=/voices
ENV OUTPUT_DIR=/output
ENV MODELS_DIR=/models
ENV HOST=0.0.0.0
ENV PORT=8000

# Dia specific defaults
ENV USE_TORCH_COMPILE=false
ENV MAX_NEW_TOKENS=3072
ENV GUIDANCE_SCALE=3.0
ENV TEMPERATURE=1.8
ENV TOP_P=0.90
ENV TOP_K=45

# Expose port
EXPOSE 8000

# Health check with 180s start period for model loading (Dia models can be large)
HEALTHCHECK --interval=30s --timeout=10s --start-period=180s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

# Run as root for GPU access (common for ML containers)
# USER ttsuser

# Run the service
CMD ["python", "-m", "dia_service.main"]
