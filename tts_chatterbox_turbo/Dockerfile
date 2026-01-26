# Chatterbox Turbo TTS Service for PodForger
# Based on tts_chatterbox Dockerfile - uses Chatterbox Turbo for 6x faster inference

FROM nvidia/cuda:12.8.0-devel-ubuntu22.04

# Prevent interactive prompts
ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1

# Python and system dependencies (excluding ffmpeg - installed separately)
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3.10 \
    python3.10-venv \
    python3-pip \
    git \
    libsndfile1 \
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
# This matches the approach that works with RTX 50-series (Blackwell/Ada)
# MUST be first to prevent other packages from pulling incompatible versions
RUN pip3 install --no-cache-dir torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128

# Install tts_common (shared TTS infrastructure)
# Build context should be set to parent directory in docker-compose.yml
# so tts_common can be accessed
COPY tts_common /app/tts_common
RUN pip install --no-cache-dir /app/tts_common

# Install chatterbox-tts dependencies (excluding torch - already installed with CUDA)
# NOTE: numpy<1.26.0 is required by chatterbox-tts, but works with newer numpy too
RUN pip install --no-cache-dir \
    "numpy>=1.24.0,<1.26.0" \
    librosa==0.11.0 \
    s3tokenizer \
    "transformers>=4.46.0,<4.50.0" \
    diffusers==0.29.0 \
    resemble-perth==1.0.1 \
    conformer==0.3.2 \
    safetensors==0.5.3 \
    huggingface_hub \
    einops \
    tqdm \
    tokenizers \
    scipy \
    omegaconf \
    pykakasi==2.3.0 \
    pyloudnorm \
    spacy-pkuseg

# Install chatterbox-tts WITHOUT deps to avoid torch version conflicts
# This provides the tts_turbo module with ChatterboxTurboTTS
RUN pip install --no-cache-dir --no-deps chatterbox-tts==0.1.6

# Copy chatterbox turbo service and install package
COPY tts_chatterbox_turbo /app/tts_chatterbox_turbo

WORKDIR /app/tts_chatterbox_turbo

# Install service dependencies (not included with --no-deps)
RUN pip install --no-cache-dir \
    "asyncpg>=0.29.0" \
    "fastapi>=0.115.0" \
    "pydantic>=2.0.0" \
    "pydantic-settings>=2.0.0" \
    "uvicorn[standard]>=0.30.0" \
    "structlog>=24.0.0" \
    "soundfile>=0.12.0" \
    "httpx>=0.27.0"

# Install service package with --no-deps (deps already installed above)
RUN pip install --no-cache-dir --no-deps -e .

# Reinstall PyTorch with CUDA 12.8 support LAST to fix any version conflicts
# This ensures torch, torchvision, torchaudio are all the correct CUDA versions
RUN pip3 install --no-cache-dir --force-reinstall \
    torch torchvision torchaudio \
    --index-url https://download.pytorch.org/whl/cu128

# CRITICAL: Force numpy<1.26 after PyTorch (which pulls numpy 2.x)
# chatterbox-tts expects float32 from librosa, but numpy 2.x defaults to float64
# This causes "expected scalar type Float but found Double" errors
RUN pip install --no-cache-dir --force-reinstall "numpy>=1.24.0,<1.26.0"

# Verify PyTorch CUDA is working and numpy version
RUN python -c "import torch; import numpy; print(f'PyTorch: {torch.__version__}'); print(f'NumPy: {numpy.__version__}'); print(f'CUDA available: {torch.cuda.is_available()}')"

# Create non-root user for security
RUN useradd -m -u 1000 ttsuser

# Create directories for voices and output with correct ownership
RUN mkdir -p /voices /output && \
    chown -R ttsuser:ttsuser /app /voices /output

# Copy voice files into image (baked-in approach for simpler deployment)
# Voice files are in tts_chatterbox_turbo/voices/ relative to build context
COPY --chown=ttsuser:ttsuser tts_chatterbox_turbo/voices/*.wav /voices/

# Environment variables
ENV PYTHONPATH=/app/src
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

# Switch to non-root user for runtime security
USER ttsuser

# Run the service
CMD ["python", "-m", "chatterbox_turbo_service.main"]
