# Flash Attention Setup Guide

## Overview

Flash Attention provides **3-4x faster TTS generation** by optimizing CUDA operations. This guide covers installation and troubleshooting.

## Performance Impact

| Configuration | Speed | Build Time | RAM Required |
|--------------|-------|------------|--------------|
| **With flash-attn** | ⚡ Fast (baseline) | 15-20 min | 16GB+ |
| **Without flash-attn (SDPA)** | 🐢 3-4x slower | 3-5 min | 4GB+ |

## Quick Start

### Development Build (Default - No Flash Attention)

By default, Flash Attention is **DISABLED** to avoid compilation issues on development machines:

```bash
cd /mnt/c/dev/sandbox/podforger/tts_service
docker-compose build
```

**Build time:** 3-5 minutes (no flash-attn compilation)

⚠️ You will see this warning on startup:
```
================================================================================
⚠️  WARNING: Flash Attention is NOT installed!
================================================================================
TTS generation will be 3-4x SLOWER than production configuration.
```

This is **EXPECTED** for development builds.

### Production Build (With Flash Attention)

For production/test environments with 16GB+ RAM:

**Option 1: Using environment variable (recommended)**
```bash
# Create or edit .env file
echo "INSTALL_FLASH_ATTN=true" >> .env

# Rebuild without cache
docker-compose build --no-cache
```

**Option 2: Using inline environment variable**
```bash
INSTALL_FLASH_ATTN=true docker-compose build --no-cache
```

**Expected build time:** 15-20 minutes (mostly flash-attn compilation)

## Build Configuration

### Conditional Build System

The TTS service uses a **conditional build system** controlled by the `INSTALL_FLASH_ATTN` build argument:

**Dockerfile (conditional installation):**
```dockerfile
ARG INSTALL_FLASH_ATTN=false               # Default: disabled for dev
ENV INSTALL_FLASH_ATTN=${INSTALL_FLASH_ATTN}

# Only install if INSTALL_FLASH_ATTN=true
RUN if [ "$INSTALL_FLASH_ATTN" = "true" ]; then \
        pip3 install --no-cache-dir flash-attn==2.7.3 --no-build-isolation; \
    fi
```

**docker-compose.yml (build argument passthrough):**
```yaml
build:
  args:
    INSTALL_FLASH_ATTN: ${INSTALL_FLASH_ATTN:-false}  # Read from .env or default to false
  shm_size: '2gb'                                      # Shared memory for compilation
```

### Optimizations Applied (When Enabled)

**Dockerfile settings:**
```dockerfile
ENV FLASH_ATTENTION_SKIP_CUDA_BUILD=FALSE
ENV MAX_JOBS=4                              # Parallel compilation jobs
ENV TORCH_CUDA_ARCH_LIST="8.0;8.6;8.9;9.0" # Target GPU architectures
```

### GPU Architecture Targets

The build targets these NVIDIA architectures:
- **8.0** - A100, A30
- **8.6** - RTX 3000 series, A40
- **8.9** - RTX 4000 series, L4, L40
- **9.0** - H100, H200

If your GPU is different, update `TORCH_CUDA_ARCH_LIST` accordingly.

## Verification

### Check if flash-attn is Active

```bash
# Check API container
docker-compose logs tts-service | grep flash

# Check worker container
docker-compose logs tts-job-worker | grep flash
```

**Expected output (SUCCESS):**
```
✅ Flash Attention 2.7.3 installed successfully
```

**Expected output (FALLBACK):**
```json
{"fallback": "sdpa", "performance_impact": "3-4x slower generation",
 "event": "flash_attention_unavailable", "level": "warning"}
```

### Verify in Container

```bash
# Enter container
docker exec -it podforger-tts-api bash

# Check flash-attn
python -c "import flash_attn; print(flash_attn.__version__)"
# Expected: 2.7.3

# Check if CUDA is available
python -c "import torch; print(f'CUDA: {torch.cuda.is_available()}, Version: {torch.version.cuda}')"
# Expected: CUDA: True, Version: 12.8
```

## Troubleshooting

### Build Timeout / Connection Lost

**Symptom:**
```
rpc error: code = Unavailable desc = error reading from server: EOF
```

**Solution:**
1. Increase Docker Desktop memory allocation to 8GB+
2. Close other applications to free RAM
3. Try building with fewer parallel jobs:
   ```dockerfile
   ENV MAX_JOBS=2  # Instead of 4
   ```

### Out of Memory During Build

**Symptom:**
```
c++: fatal error: Killed signal terminated program cc1plus
```

**Solution:**
1. Increase Docker memory limit (Settings → Resources → Memory)
2. Reduce MAX_JOBS:
   ```dockerfile
   ENV MAX_JOBS=1  # Use single-threaded build
   ```
3. Enable swap space

### flash-attn Installed but Not Used

**Symptom:**
- Build succeeds with flash-attn
- Container logs show `flash_attention_unavailable`

**Diagnosis:**
```bash
# Check import
docker exec -it podforger-tts-api python -c "import flash_attn"
# If this fails, reinstallation needed

# Check GPU visibility
docker exec -it podforger-tts-api nvidia-smi
# Should show GPU, not "No devices found"
```

**Solution:**
1. Verify NVIDIA runtime is configured:
   ```bash
   docker info | grep -i runtime
   # Should show: nvidia
   ```

2. Check GPU is accessible:
   ```bash
   docker run --rm --runtime=nvidia nvidia/cuda:12.8.0-base-ubuntu22.04 nvidia-smi
   ```

3. Rebuild with `--no-cache`:
   ```bash
   docker-compose build --no-cache
   ```

### Wrong CUDA Architecture

**Symptom:**
```
RuntimeError: CUDA error: no kernel image is available for execution on the device
```

**Solution:**
Check your GPU compute capability:
```bash
nvidia-smi --query-gpu=compute_cap --format=csv
```

Update `TORCH_CUDA_ARCH_LIST` to match:
- Compute 7.5 → `ENV TORCH_CUDA_ARCH_LIST="7.5"`
- Compute 8.6 → `ENV TORCH_CUDA_ARCH_LIST="8.6"`
- Compute 8.9 → `ENV TORCH_CUDA_ARCH_LIST="8.9"`

### Compilation Takes Too Long

**Options:**

**A) Pre-built Wheels (If Available):**
```dockerfile
# Try pre-built wheel first
RUN pip3 install flash-attn==2.7.3 || \
    pip3 install flash-attn==2.7.3 --no-build-isolation
```

**B) Use Docker BuildKit Cache:**
```bash
# Enable BuildKit caching
export DOCKER_BUILDKIT=1
export BUILDKIT_INLINE_CACHE=1
docker-compose build
```

**C) Multi-stage Build with Caching:**
```dockerfile
# Stage 1: Build flash-attn once
FROM nvidia/cuda:12.8.0-devel-ubuntu22.04 as builder
RUN pip3 install flash-attn==2.7.3 --no-build-isolation

# Stage 2: Copy pre-built package
FROM nvidia/cuda:12.8.0-runtime-ubuntu22.04
COPY --from=builder /usr/local/lib/python3.11/dist-packages/flash_attn /usr/local/lib/python3.11/dist-packages/flash_attn
```

## Performance Testing

### Benchmark TTS Generation

```bash
# Run TTS job and measure time
time docker exec podforger-tts-api python -c "
from tts_service.core.tts_engine import TTSEngine
import asyncio

async def test():
    engine = TTSEngine()
    await engine.initialize()
    result = await engine.generate_speech(
        text='This is a performance test for flash attention optimization.',
        voice_id='voice_001'
    )
    print(f'Generated audio in {result.duration}s')

asyncio.run(test())
"
```

### Compare Performance

| Metric | With flash-attn | Without (SDPA) |
|--------|----------------|----------------|
| Load model | ~5s | ~5s |
| Generate 10s audio | ~2s | ~6-8s |
| Generate 60s audio | ~8s | ~24-32s |

## Recommendations

### Development Environment
- **Use SDPA fallback** for faster iteration (5-10 min builds)
- Enable flash-attn only when testing performance

### Production Environment
- **Always use flash-attn** for 3-4x faster generation
- Build once, deploy multiple times
- Consider pre-building images with flash-attn

### CI/CD Pipeline
- Cache Docker layers with flash-attn
- Build on beefy machines (8GB+ RAM, 4+ cores)
- Use pre-built base images when possible

## Version Compatibility

| Component | Version | Notes |
|-----------|---------|-------|
| flash-attn | 2.7.3 | Latest stable |
| PyTorch | 2.5+ | CUDA 12.8 |
| CUDA | 12.8.0 | Match GPU drivers |
| Python | 3.11 | Required for flash-attn 2.7+ |

## Getting Help

If flash-attn build continues to fail:

1. **Check build.log:**
   ```bash
   cat tts_service/build.log | grep -A 10 "flash-attn"
   ```

2. **Try official flash-attn troubleshooting:**
   https://github.com/Dao-AILab/flash-attention#installation-and-features

3. **Fall back to SDPA:**
   - Comment out flash-attn in Dockerfile
   - Set `FLASH_ATTENTION_SKIP_CUDA_BUILD=TRUE`
   - Accept 3-4x slower performance
   - Service remains fully functional

## References

- [Flash Attention GitHub](https://github.com/Dao-AILab/flash-attention)
- [Flash Attention Paper](https://arxiv.org/abs/2205.14135)
- [PyTorch CUDA Installation](https://pytorch.org/get-started/locally/)
- [NVIDIA CUDA Compatibility](https://docs.nvidia.com/deploy/cuda-compatibility/)
