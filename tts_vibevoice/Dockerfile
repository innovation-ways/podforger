# VibeVoice TTS Service Dockerfile with NVIDIA GPU support
# Based on working tts_service Dockerfile pattern for RTX 5080 compatibility

FROM nvidia/cuda:12.8.0-devel-ubuntu22.04 AS base

# Build argument to control Flash Attention installation
ARG INSTALL_FLASH_ATTN=false

# Set environment variables
ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONPATH=/app/src
ENV FLASH_ATTENTION_SKIP_CUDA_BUILD=FALSE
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

# Set working directory
WORKDIR /app

# Upgrade pip
RUN pip3 install --no-cache-dir --upgrade pip setuptools wheel

# Install PyTorch NIGHTLY with CUDA 12.8 support for RTX 5080 sm_120 (Blackwell)
# Stable PyTorch only supports up to sm_90, nightly builds include sm_120
# See: https://github.com/pytorch/pytorch/issues/159207
RUN pip3 install --no-cache-dir --pre torch torchvision torchaudio --index-url https://download.pytorch.org/whl/nightly/cu128

# Install build dependencies for flash-attn (only if installing flash-attn)
RUN if [ "$INSTALL_FLASH_ATTN" = "true" ]; then \
        pip3 install --no-cache-dir packaging wheel setuptools psutil; \
    fi

# Flash Attention Status:
# - Pre-built wheels are incompatible with PyTorch nightly (symbol mismatch)
# - Compiling from source crashes WSL due to high memory usage (5.3GB per job)
# - RTX 5080/5090 (Blackwell sm_120) requires CUDA 12.8+ which limits compatibility
#
# Solution: Use PyTorch's built-in SDPA (Scaled Dot-Product Attention)
# - SDPA performs nearly identically to Flash Attention (within 1% in benchmarks)
# - SDPA has native sm_120 support in PyTorch nightly
# - No compilation or pre-built wheel issues
#
# See: https://pytorch.org/docs/stable/generated/torch.nn.functional.scaled_dot_product_attention.html
RUN echo "Flash Attention DISABLED - using PyTorch SDPA (performs nearly identically)"

# Install bitsandbytes (needs CUDA)
RUN pip3 install --no-cache-dir bitsandbytes>=0.48.1

# Install VibeVoice SDK dependencies (from working POC)
RUN pip3 install --no-cache-dir \
    transformers==4.51.3 \
    accelerate==1.6.0 \
    datasets==3.5.0 \
    diffusers \
    peft \
    librosa>=0.10.0 \
    soundfile>=0.12.0 \
    numba>=0.57.0 \
    llvmlite>=0.40.0

# Install VibeVoice SDK from local source
COPY tts_vibevoice/vibevoice_src/ /usr/local/lib/python3.11/dist-packages/vibevoice/

# Install tts_common (shared dependency)
COPY tts_common /app/tts_common
RUN pip3 install --no-cache-dir /app/tts_common

# Copy vibevoice service files
COPY tts_vibevoice/pyproject.toml tts_vibevoice/README.md /app/
COPY tts_vibevoice/src /app/src

# Install vibevoice service
RUN pip3 install --no-cache-dir .

# Create non-root user for security
RUN useradd -m -u 1000 ttsuser

# Create directories for models, voices, and output with correct ownership
RUN mkdir -p /models /voices /output && \
    chown -R ttsuser:ttsuser /app /models /voices /output

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=120s --retries=3 \
    CMD curl -f http://localhost:8000/api/ready || exit 1

# Expose API port
EXPOSE 8000

# Switch to non-root user for runtime security
USER ttsuser

# Run the service
CMD ["python3", "-m", "vibevoice_service.main"]
