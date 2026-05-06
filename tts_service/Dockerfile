# TTS Service Dockerfile with NVIDIA GPU support and VibeVoice
FROM nvidia/cuda:12.8.0-devel-ubuntu22.04 as cuda-base

# Build argument to control Flash Attention installation
# Set to "true" for production builds with sufficient RAM (16GB+)
# Default: "false" for development environments
ARG INSTALL_FLASH_ATTN=false

# Set environment variables
ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONPATH=/app
ENV FLASH_ATTENTION_SKIP_CUDA_BUILD=FALSE
# Removed MAX_JOBS and TORCH_CUDA_ARCH_LIST to speed up compilation:
# - MAX_JOBS=4 limited to 4 cores (now uses all 16 cores)
# - TORCH_CUDA_ARCH_LIST compiled for 4 architectures (now auto-detects RTX 5080)
# Expected: 150 min → 15 min build time (10x faster)
ENV INSTALL_FLASH_ATTN=${INSTALL_FLASH_ATTN}

# Install system dependencies (including build tools for flash-attn)
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3.11 \
    python3.11-dev \
    python3-pip \
    build-essential \
    ninja-build \
    ffmpeg \
    libmp3lame0 \
    libsndfile1 \
    git \
    wget \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create python symlink for compatibility
RUN ln -sf /usr/bin/python3.11 /usr/bin/python && \
    ln -sf /usr/bin/python3.11 /usr/bin/python3

# Verify ffmpeg with MP3 support
RUN ffmpeg -version && ffmpeg -encoders | grep mp3

# Set working directory
WORKDIR /app

# Copy requirements first (for Docker layer caching)
COPY requirements.txt .

# Install Python dependencies
# 1. Upgrade pip
RUN pip3 install --no-cache-dir --upgrade pip

# 2. Install PyTorch with CUDA support (matching CUDA 12.8)
RUN pip3 install --no-cache-dir torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128

# 3. Install build dependencies for flash-attn (only if installing flash-attn)
RUN if [ "$INSTALL_FLASH_ATTN" = "true" ]; then \
        pip3 install --no-cache-dir packaging wheel setuptools psutil; \
    fi

# 4. Install flash-attn for 3-4x faster TTS generation (CONDITIONAL)
# This step takes 10-15 minutes to compile and requires 16GB+ RAM
# POC approach: No version pin - pip will install latest available (may use pre-built wheel)
# Set INSTALL_FLASH_ATTN=true in docker-compose.yml for production builds
RUN if [ "$INSTALL_FLASH_ATTN" = "true" ]; then \
        echo "🔨 Building flash-attn (this will take 10-15 minutes)..." && \
        pip3 install --no-cache-dir flash-attn --no-build-isolation && \
        python3 -c "import flash_attn; print(f'✅ Flash Attention {flash_attn.__version__} installed successfully')"; \
    else \
        echo "⚠️  Flash Attention DISABLED - using standard SDPA attention (3-4x slower)"; \
        echo "⚠️  For production builds, set INSTALL_FLASH_ATTN=true in docker-compose.yml"; \
    fi

# 5. Install bitsandbytes (needs CUDA)
RUN --mount=type=cache,target=/root/.cache/pip \
    pip3 install bitsandbytes>=0.48.1

# 6. Install other dependencies from requirements.txt (with BuildKit cache for faster rebuilds)
RUN --mount=type=cache,target=/root/.cache/pip \
    pip3 install -r requirements.txt

# 7. Install VibeVoice SDK from local source
# Using locally extracted package from POC container
# Copy vibevoice package directly to Python site-packages
COPY vibevoice_src/ /usr/local/lib/python3.11/dist-packages/vibevoice/
# Install VibeVoice dependencies (from setup.py requirements)
RUN --mount=type=cache,target=/root/.cache/pip \
    pip3 install accelerate>=0.20.0 diffusers>=0.21.0

# Create app user (non-root for security) after building everything
RUN useradd -m -u 1000 ttsuser && \
    mkdir -p /models /voices /output && \
    chown -R ttsuser:ttsuser /app /models /voices /output

# Copy application code as tts_service package
# Copy all Python package directories individually to avoid copying unnecessary files
COPY --chown=ttsuser:ttsuser api /app/tts_service/api
COPY --chown=ttsuser:ttsuser config /app/tts_service/config
COPY --chown=ttsuser:ttsuser core /app/tts_service/core
COPY --chown=ttsuser:ttsuser db /app/tts_service/db
COPY --chown=ttsuser:ttsuser providers /app/tts_service/providers
COPY --chown=ttsuser:ttsuser storage /app/tts_service/storage
COPY --chown=ttsuser:ttsuser utils /app/tts_service/utils
COPY --chown=ttsuser:ttsuser worker /app/tts_service/worker
COPY --chown=ttsuser:ttsuser __init__.py /app/tts_service/
COPY --chown=ttsuser:ttsuser healthcheck.py /app/tts_service/

# Switch to non-root user
USER ttsuser

# Health check - verifies Python imports and database connectivity
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD python /app/tts_service/healthcheck.py

# Copy API server
COPY --chown=ttsuser:ttsuser api_server.py /app/tts_service/

# Default command - run FastAPI server
CMD ["python", "-m", "uvicorn", "tts_service.api_server:app", "--host", "0.0.0.0", "--port", "5000"]
