# Qwen3 TTS Service for PodForger
# Based on tts_chatterbox_turbo Dockerfile - uses Qwen3-TTS for multi-language TTS with instruction control

FROM nvidia/cuda:12.8.0-devel-ubuntu22.04

# Prevent interactive prompts
ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1

# Python and system dependencies (excluding ffmpeg - installed separately)
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3.10 \
    python3.10-venv \
    python3.10-dev \
    python3-pip \
    git \
    libsndfile1 \
    xz-utils \
    wget \
    curl \
    sox \
    libsox-fmt-all \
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
# This matches the approach that works with RTX 50-series (Blackwell/Ada)
# MUST be first to prevent other packages from pulling incompatible versions
RUN pip3 install --no-cache-dir torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128

# Install tts_common (shared TTS infrastructure)
# Build context should be set to parent directory in docker-compose.yml
# so tts_common can be accessed
COPY tts_common /app/tts_common
RUN pip install --no-cache-dir /app/tts_common

# Install FlashAttention 2 for faster inference (~97ms vs ~150ms)
# This adds significant build time but provides better performance
RUN MAX_JOBS=4 pip install --no-cache-dir flash-attn --no-build-isolation

# Install Qwen3-TTS and its dependencies
# NOTE: qwen-tts requires transformers, huggingface_hub, soundfile, etc.
# Using latest available version from PyPI
RUN pip install --no-cache-dir \
    "qwen-tts>=0.0.5" \
    "transformers>=4.46.0" \
    huggingface_hub \
    soundfile \
    librosa \
    scipy \
    einops \
    tqdm

# Copy qwen3 service and install package
COPY tts_qwen3 /app/tts_qwen3

WORKDIR /app/tts_qwen3

# Install service dependencies (not included with --no-deps)
RUN pip install --no-cache-dir \
    "asyncpg>=0.29.0" \
    "fastapi>=0.115.0" \
    "pydantic>=2.0.0" \
    "pydantic-settings>=2.0.0" \
    "uvicorn[standard]>=0.30.0" \
    "structlog>=24.0.0" \
    "soundfile>=0.12.0" \
    "httpx>=0.27.0" \
    "pyloudnorm>=0.1.1"

# Install service package with --no-deps (deps already installed above)
RUN pip install --no-cache-dir --no-deps -e .

# Reinstall PyTorch with CUDA 12.8 support LAST to fix any version conflicts
# This ensures torch, torchvision, torchaudio are all the correct CUDA versions
RUN pip3 install --no-cache-dir --force-reinstall \
    torch torchvision torchaudio \
    --index-url https://download.pytorch.org/whl/cu128

# Verify PyTorch CUDA is working
RUN python -c "import torch; print(f'PyTorch: {torch.__version__}'); print(f'CUDA available: {torch.cuda.is_available()}')"

# Create non-root user for security
RUN useradd -m -u 1000 ttsuser

# Create directories for voices, output, and models with correct ownership
RUN mkdir -p /voices /output /models && \
    chown -R ttsuser:ttsuser /app /voices /output /models

# Environment variables
ENV PYTHONPATH=/app/src
ENV DEVICE=cuda
ENV GPU_DEVICE=cuda:0
ENV VOICES_DIR=/voices
ENV OUTPUT_DIR=/output
ENV MODELS_DIR=/models
ENV HOST=0.0.0.0
ENV PORT=8000
ENV QWEN3_MODEL_VARIANT=1.7B-CustomVoice
ENV QWEN3_USE_FLASH_ATTENTION=true
ENV QWEN3_DEFAULT_SPEAKER=Ryan

# Expose port
EXPOSE 8000

# Health check with 180s start period for model loading (Qwen3 1.7B models are large)
HEALTHCHECK --interval=30s --timeout=10s --start-period=180s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

# Switch to non-root user for runtime security
USER ttsuser

# Run the service
CMD ["python", "-m", "qwen3_service.main"]
