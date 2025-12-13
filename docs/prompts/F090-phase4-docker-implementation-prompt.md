# F090 Phase 4: Docker Configuration Update Implementation Prompt

**Feature**: F090 - TTS Architecture Refactoring
**Phase**: 4 - Docker Configuration Updates
**Design Document**: `docs/design/DD-F090-TTS-Architecture-Refactor.md`
**Depends On**: Phase 2 (tts_vibevoice service)

---

## Task Overview

Update Docker Compose configuration to:
1. Remove the `tts-api` service (no longer needed)
2. Replace `tts-worker` with `tts-vibevoice` service
3. Update backend environment variables to remove `AUDIO_API_URL`
4. Keep `chatterbox` service unchanged

---

## Files to Modify

| File | Changes |
|------|---------|
| `docker-compose.dev.yml` | Remove tts-api, rename tts-worker → tts-vibevoice |
| `docker-compose.yml` (if exists) | Same changes |
| `docker-compose.prod.yml` (if exists) | Same changes |
| `tts_service/docker-compose.prod.yml` | Archive or update |

---

## Implementation Specifications

### 1. docker-compose.dev.yml Changes

#### Services to REMOVE

```yaml
# REMOVE THIS ENTIRE SERVICE:
tts-api:
  build:
    context: ./tts_service
    dockerfile: Dockerfile
    args:
      INSTALL_FLASH_ATTN: ${INSTALL_FLASH_ATTN:-true}
  container_name: podforger-tts-api
  restart: unless-stopped
  runtime: nvidia
  # ... (entire service block)
```

#### Services to REPLACE

Replace `tts-worker` with new `tts-vibevoice` service:

```yaml
# REPLACE tts-worker with:
tts-vibevoice:
  build:
    context: .
    dockerfile: tts_vibevoice/Dockerfile
    args:
      INSTALL_FLASH_ATTN: ${INSTALL_FLASH_ATTN:-true}
  container_name: podforger-tts-vibevoice
  restart: unless-stopped
  runtime: nvidia
  shm_size: "8gb"
  environment:
    # Database - use container name 'postgres'
    DATABASE_URL: postgresql://tts_user:tts_secure_pass_2024@postgres:5432/podforger

    # Model Configuration
    MODELS_DIR: /models
    VOICES_DIR: /voices
    OUTPUT_DIR: /output
    GPU_DEVICE: cuda
    INFERENCE_STEPS: ${VIBEVOICE_INFERENCE_STEPS:-8}

    # Worker Configuration - picks up jobs where tts_provider='vibevoice'
    POLL_INTERVAL_SECONDS: ${VIBEVOICE_POLL_INTERVAL:-5}
    HEARTBEAT_INTERVAL_SECONDS: 30

    # Audio
    TARGET_LOUDNESS_LUFS: "-16.0"
    MP3_BITRATE: "192k"

    # Logging
    LOG_LEVEL: ${TTS_LOG_LEVEL:-INFO}

    # NVIDIA GPU
    NVIDIA_VISIBLE_DEVICES: "0"
  ports:
    - "8002:8000"  # Health check endpoint (different from chatterbox 8001)
  volumes:
    - ${VIBEVOICE_MODELS_DIR:-./tts_vibevoice/models}:/models:ro
    - ./tts_vibevoice/voices:/voices:ro
    - ./output:/output
    - vibevoice_hf_cache:/root/.cache/huggingface
  deploy:
    resources:
      limits:
        cpus: "4"
        memory: 16G
      reservations:
        devices:
          - driver: nvidia
            count: 1
            capabilities: [gpu]
  depends_on:
    postgres:
      condition: service_healthy
  healthcheck:
    test: ["CMD", "curl", "-f", "http://localhost:8000/api/ready"]
    interval: 30s
    timeout: 10s
    retries: 3
    start_period: 120s  # Model loading takes time
  networks:
    - podforger-network
  logging:
    driver: "json-file"
    options:
      max-size: "10m"
      max-file: "3"
      compress: "true"
```

#### Backend Environment Updates

Remove `AUDIO_API_URL` from backend and queue-worker services:

```yaml
# In 'backend' service environment, REMOVE:
# AUDIO_API_URL: http://tts-api:5000

# In 'queue-worker' service environment, REMOVE:
# AUDIO_API_URL: http://tts-api:5000
```

Also remove dependency on tts-api:

```yaml
# In 'queue-worker' service depends_on, REMOVE:
# tts-api:
#   condition: service_healthy
```

#### Volume Updates

Add new volume for vibevoice cache:

```yaml
volumes:
  # ... existing volumes ...
  vibevoice_hf_cache:
    driver: local
```

### 2. Container Name Changes

| Old Container | New Container | Purpose |
|---------------|---------------|---------|
| `podforger-tts-api` | **REMOVED** | No longer needed |
| `podforger-tts-worker` | `podforger-tts-vibevoice` | VibeVoice TTS processor |
| `podforger-chatterbox` | `podforger-chatterbox` | Unchanged |

### 3. Port Mappings

| Port | Service | Purpose |
|------|---------|---------|
| 8000 | (internal) | FastAPI within containers |
| 8001 | chatterbox | Chatterbox health endpoint |
| 8002 | tts-vibevoice | VibeVoice health endpoint |

---

## Validation Steps

### After applying changes:

```bash
# 1. Verify configuration syntax
docker-compose -f docker-compose.dev.yml config

# 2. Build new service
docker-compose -f docker-compose.dev.yml build tts-vibevoice

# 3. Start services (excluding GPU services for validation)
docker-compose -f docker-compose.dev.yml up -d postgres backend

# 4. Verify no tts-api references remain
docker-compose -f docker-compose.dev.yml ps | grep tts-api
# Should return empty

# 5. Health check endpoints
curl http://localhost:8001/api/health  # Chatterbox
curl http://localhost:8002/api/health  # VibeVoice (when running)
```

---

## Full Updated TTS Section

```yaml
  # ==================== TTS SERVICES ====================

  # VibeVoice TTS Service - F090 Standalone Architecture
  # Processes jobs from tts_jobs table where tts_provider='vibevoice'
  tts-vibevoice:
    build:
      context: .
      dockerfile: tts_vibevoice/Dockerfile
      args:
        INSTALL_FLASH_ATTN: ${INSTALL_FLASH_ATTN:-true}
    container_name: podforger-tts-vibevoice
    restart: unless-stopped
    runtime: nvidia
    shm_size: "8gb"
    environment:
      # Database - use container name 'postgres'
      DATABASE_URL: postgresql://tts_user:tts_secure_pass_2024@postgres:5432/podforger

      # Model Configuration
      MODELS_DIR: /models
      VOICES_DIR: /voices
      OUTPUT_DIR: /output
      GPU_DEVICE: cuda
      INFERENCE_STEPS: ${VIBEVOICE_INFERENCE_STEPS:-8}

      # Worker Configuration
      POLL_INTERVAL_SECONDS: ${VIBEVOICE_POLL_INTERVAL:-5}
      HEARTBEAT_INTERVAL_SECONDS: 30

      # Audio
      TARGET_LOUDNESS_LUFS: "-16.0"
      MP3_BITRATE: "192k"

      # Logging
      LOG_LEVEL: ${TTS_LOG_LEVEL:-INFO}

      # NVIDIA GPU
      NVIDIA_VISIBLE_DEVICES: "0"
    ports:
      - "8002:8000"
    volumes:
      - ${VIBEVOICE_MODELS_DIR:-./tts_vibevoice/models}:/models:ro
      - ./tts_vibevoice/voices:/voices:ro
      - ./output:/output
      - vibevoice_hf_cache:/root/.cache/huggingface
    deploy:
      resources:
        limits:
          cpus: "4"
          memory: 16G
        reservations:
          devices:
            - driver: nvidia
            count: 1
            capabilities: [gpu]
    depends_on:
      postgres:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/api/ready"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 120s
    networks:
      - podforger-network
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"
        compress: "true"

  # Chatterbox TTS Service - F085 Multi-Provider Support
  # Processes jobs from tts_jobs table where tts_provider='chatterbox'
  chatterbox:
    build:
      context: ./tts_chatterbox
      dockerfile: Dockerfile
    container_name: podforger-chatterbox
    restart: unless-stopped
    runtime: nvidia
    shm_size: "4gb"
    environment:
      # Database - use container name 'postgres'
      DATABASE_URL: postgresql://tts_user:tts_secure_pass_2024@postgres:5432/podforger

      # Directories
      VOICES_DIR: /voices
      OUTPUT_DIR: /output
      GPU_DEVICE: cuda
      DEVICE: cuda

      # Worker Configuration
      POLL_INTERVAL_SECONDS: ${CHATTERBOX_POLL_INTERVAL:-5}
      HEARTBEAT_INTERVAL_SECONDS: 30
      TARGET_LOUDNESS_LUFS: "-16.0"

      # Logging
      LOG_LEVEL: ${TTS_LOG_LEVEL:-INFO}

      # NVIDIA GPU
      NVIDIA_VISIBLE_DEVICES: "0"
    ports:
      - "8001:8000"
    volumes:
      - ./tts_chatterbox/voices:/voices:ro
      - ./output:/output
      - chatterbox_hf_cache:/root/.cache/huggingface
    deploy:
      resources:
        limits:
          cpus: "4"
          memory: 12G
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
    depends_on:
      postgres:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/api/ready"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 60s
    networks:
      - podforger-network
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"
        compress: "true"
```

---

## Environment Variable Changes

### Removed Variables

| Variable | Old Value | Reason |
|----------|-----------|--------|
| `AUDIO_API_URL` | `http://tts-api:5000` | Direct DB insertion, no HTTP API |

### New Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `VIBEVOICE_MODELS_DIR` | `./tts_vibevoice/models` | Host path for VibeVoice models |
| `VIBEVOICE_INFERENCE_STEPS` | `8` | VibeVoice inference steps |
| `VIBEVOICE_POLL_INTERVAL` | `5` | Job polling interval (seconds) |

---

## Testing

### Manual Validation

```bash
# 1. Start infrastructure only
docker-compose -f docker-compose.dev.yml up -d postgres

# 2. Wait for postgres
sleep 10

# 3. Start backend without TTS services
docker-compose -f docker-compose.dev.yml up -d backend

# 4. Verify backend starts without AUDIO_API_URL
docker-compose -f docker-compose.dev.yml logs backend | grep -i "tts\|audio"

# 5. If GPU available, start TTS services
docker-compose -f docker-compose.dev.yml up -d tts-vibevoice chatterbox

# 6. Check health endpoints
curl http://localhost:8001/api/health  # Chatterbox
curl http://localhost:8002/api/health  # VibeVoice
```

### Automated Test Script

Create `scripts/test_tts_docker_config.sh`:

```bash
#!/bin/bash
set -e

echo "Testing F090 Docker configuration..."

# Validate config
echo "1. Validating docker-compose.dev.yml..."
docker-compose -f docker-compose.dev.yml config > /dev/null
echo "   ✓ Config valid"

# Check for removed services
echo "2. Checking tts-api is removed..."
if docker-compose -f docker-compose.dev.yml config | grep -q "tts-api:"; then
    echo "   ✗ tts-api still present!"
    exit 1
fi
echo "   ✓ tts-api removed"

# Check for new service
echo "3. Checking tts-vibevoice exists..."
if ! docker-compose -f docker-compose.dev.yml config | grep -q "tts-vibevoice:"; then
    echo "   ✗ tts-vibevoice not found!"
    exit 1
fi
echo "   ✓ tts-vibevoice present"

# Check backend doesn't have AUDIO_API_URL
echo "4. Checking AUDIO_API_URL removed from backend..."
if docker-compose -f docker-compose.dev.yml config | grep -q "AUDIO_API_URL"; then
    echo "   ✗ AUDIO_API_URL still present!"
    exit 1
fi
echo "   ✓ AUDIO_API_URL removed"

echo ""
echo "All checks passed! ✓"
```

---

## Rollback Plan

If issues occur, the old configuration can be restored:

1. Keep backup of `docker-compose.dev.yml` before changes
2. Keep `tts_service/` directory intact until validation complete
3. Revert by restoring the backup file

```bash
# Before changes
cp docker-compose.dev.yml docker-compose.dev.yml.backup

# To rollback
cp docker-compose.dev.yml.backup docker-compose.dev.yml
```

---

## Quality Checklist

Before completing, verify:

- [ ] `docker-compose.dev.yml config` validates without errors
- [ ] `tts-api` service completely removed
- [ ] `tts-worker` replaced with `tts-vibevoice`
- [ ] `AUDIO_API_URL` removed from all services
- [ ] `chatterbox` service unchanged (except minor cleanup)
- [ ] New volume `vibevoice_hf_cache` added
- [ ] Port mappings don't conflict (8001 chatterbox, 8002 vibevoice)
- [ ] Backend starts without TTS service dependencies
- [ ] Health endpoints accessible on expected ports

---

## Implementation Report

When complete, create report at: `docs/reports/F090-phase4-docker-implementation-report.md`

Include:
- Lines changed in docker-compose files
- Services added/removed/modified
- Environment variables changed
- Validation test results
- Any issues encountered

---

**Document End**
