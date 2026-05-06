# Chatterbox TTS Service

Standalone Docker service for processing TTS jobs using Chatterbox TTS model.

## Overview

This service polls the `tts_jobs` table for pending jobs with `tts_provider='chatterbox'` and processes them using the Chatterbox TTS model running on GPU.

## Features

- Voice caching at startup for fast generation
- Two-pass loudness normalization at -16 LUFS
- MP3 output at 192kbps
- Health and readiness endpoints
- Heartbeat monitoring

## Requirements

- NVIDIA GPU with CUDA 12.8
- Docker with nvidia-container-toolkit
- PostgreSQL access

## Quick Start

```bash
# Copy environment file
cp .env.example .env
# Edit .env with your settings

# Build container
docker compose build

# Start service
docker compose up -d

# Check health
curl http://localhost:8000/api/health
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| DATABASE_URL | PostgreSQL connection URL | required |
| VOICES_DIR | Path to voice WAV files | /voices |
| OUTPUT_DIR | Path for output files | /output |
| GPU_DEVICE | cuda or cpu | cuda |
| POLL_INTERVAL_SECONDS | Job polling interval | 5 |
| TARGET_LOUDNESS_LUFS | Audio normalization target | -16.0 |

## API Endpoints

- `GET /api/health` - Health check
- `GET /api/ready` - Readiness check
- `GET /api/voices` - List cached voices

## Testing

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest tests/ -v --cov=src

# Run linting
ruff check src/ tests/
```
