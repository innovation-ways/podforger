# VibeVoice TTS Service

Standalone Docker service for VibeVoice TTS processing in PodForger.

## Overview

This service polls the `tts_jobs` table directly for jobs with `tts_provider='vibevoice'` and processes them using Microsoft's VibeVoice model. It uses the shared `tts_common` package for database operations and job processing infrastructure.

## Features

- GPU-accelerated audio generation with CUDA
- Multi-speaker support with voice cloning
- Flash Attention 2 optimization (3-4x speedup when available)
- Voice caching for improved performance
- Automatic retry on transient failures
- Health and readiness endpoints for container orchestration

## Requirements

- NVIDIA GPU with CUDA 12.1+ support
- 8GB+ GPU memory (16GB+ recommended for 7B model)
- Docker with NVIDIA Container Toolkit
- PostgreSQL database with `tts_jobs` table

## Quick Start

1. Copy environment configuration:
   ```bash
   cp .env.example .env
   ```

2. Configure environment variables:
   ```bash
   # Edit .env with your settings
   DATABASE_URL=postgresql://tts_user:password@postgres:5432/podforger
   HOST_MODELS_DIR=/path/to/vibevoice-models
   HOST_VOICES_DIR=/path/to/voice-samples
   ```

3. Build and run:
   ```bash
   docker-compose up -d
   ```

4. Check health:
   ```bash
   curl http://localhost:8001/api/health
   curl http://localhost:8001/api/ready
   ```

## Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | - | PostgreSQL connection URL |
| `MODELS_DIR` | `/models` | Path to VibeVoice model files |
| `VOICES_DIR` | `/voices` | Path to voice sample files |
| `OUTPUT_DIR` | `/output` | Path for generated audio files |
| `GPU_DEVICE` | `cuda` | PyTorch device (cuda or cpu) |
| `INFERENCE_STEPS` | `8` | Diffusion steps (1-50, higher = better quality) |
| `POLL_INTERVAL_SECONDS` | `5` | Seconds between job polls |
| `HEARTBEAT_INTERVAL_SECONDS` | `30` | Seconds between heartbeats |

### Inference Steps Guide

| Steps | Quality | Speed | Use Case |
|-------|---------|-------|----------|
| 4-6 | Low | Fast | Testing, drafts |
| 8-10 | Medium | Balanced | Production (recommended) |
| 15-20 | High | Slow | Final renders |
| 30-50 | Maximum | Very slow | Archival quality |

## API Endpoints

### Health Check
```
GET /api/health
```
Returns service status, model info, and GPU memory usage.

### Readiness Check
```
GET /api/ready
```
Returns 200 if service is ready to process jobs, 503 otherwise.

### List Voices
```
GET /api/voices
```
Returns list of cached voice samples.

## Architecture

```
tts_vibevoice/
├── src/vibevoice_service/
│   ├── api/           # Health endpoints
│   ├── config/        # Settings
│   ├── core/          # VibeVoice client
│   └── worker/        # Job processor/worker
├── tests/             # Unit and integration tests
├── Dockerfile
├── docker-compose.yml
└── pyproject.toml
```

## Development

### Install Dependencies
```bash
pip install -e ".[dev]"
pip install -e ../tts_common
```

### Run Tests
```bash
pytest tests/ -v --cov=src --cov-report=term-missing
```

### Type Checking
```bash
mypy src/
```

### Linting
```bash
ruff check src/
```

## Job Processing

The service processes jobs from `tts_jobs` table with:
- Status: `pending`
- Provider: `vibevoice`

### Job Lifecycle

1. Worker polls for pending `vibevoice` jobs
2. Job marked as `processing`
3. VibeVoice generates audio
4. Audio saved to output directory
5. Job marked as `completed` with metadata

### Error Handling

- **Validation errors** (ValueError, FileNotFoundError): Permanent failure, no retry
- **Transient errors** (RuntimeError, etc.): Retry up to `max_retries`

## Integration with PodForger

This service integrates with PodForger via:

1. **Database**: Shared `tts_jobs` table for job queue
2. **Storage**: Shared output directory for audio files
3. **Network**: Tailscale VPN for secure communication

The main PodForger backend submits jobs to `tts_jobs` and this service processes them asynchronously.

## License

MIT License - See LICENSE file for details.
