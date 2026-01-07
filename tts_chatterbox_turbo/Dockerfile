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

# Install tts_common first (shared TTS infrastructure)
# Build context should be set to parent directory in docker-compose.yml
# so tts_common can be accessed
COPY tts_common /app/tts_common
RUN pip install --no-cache-dir /app/tts_common

# Install chatterbox-tts WITHOUT deps to avoid torch version conflicts
# This provides the tts_turbo module with ChatterboxTurboTTS
RUN pip install --no-cache-dir --no-deps chatterbox-tts==0.1.6

# Install chatterbox-tts dependencies (excluding torch - installed separately with CUDA)
RUN pip install --no-cache-dir \
    numpy>=1.24.0 \
    librosa==0.11.0 \
    s3tokenizer \
    transformers==4.46.3 \
    diffusers==0.29.0 \
    resemble-perth==1.0.1 \
    conformer==0.3.2 \
    safetensors==0.5.3 \
    huggingface_hub \
    einops \
    tqdm \
    tokenizers \
    scipy

# Install PyTorch with CUDA 12.8 support LAST to ensure correct CUDA versions
# This prevents chatterbox deps from pulling CPU-only or mismatched torch
RUN pip3 install --no-cache-dir --force-reinstall \
    torch torchvision torchaudio \
    --index-url https://download.pytorch.org/whl/cu128

# Copy chatterbox turbo service and install package
COPY tts_chatterbox_turbo /app/tts_chatterbox_turbo

WORKDIR /app/tts_chatterbox_turbo
RUN pip install --no-cache-dir -e .

# Create non-root user for security
RUN useradd -m -u 1000 ttsuser

# Create directories for voices and output with correct ownership
RUN mkdir -p /voices /output && \
    chown -R ttsuser:ttsuser /app /voices /output

# Environment variables
ENV PYTHONPATH=/app/src
ENV DEVICE=cuda
ENV GPU_DEVICE=cuda
ENV VOICES_DIR=/voices
ENV OUTPUT_DIR=/output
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
