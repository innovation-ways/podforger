# PodForger TTS Service

Standalone Text-to-Speech service for PodForger podcast generation platform.

## Overview

This service extracts TTS functionality from the backend monolith into a standalone Docker-containerized service that runs on a GPU-equipped machine. It uses VibeVoice for multi-speaker audio generation and communicates with the backend via shared PostgreSQL database.

## Architecture

- **VibeVoice Client**: Multi-speaker TTS generation with GPU acceleration
- **Audio Processor**: FFmpeg-based normalization, compression, MP3 conversion
- **Episode Concatenator**: Multi-segment assembly with crossfade
- **Worker Loop**: Database polling with FOR UPDATE SKIP LOCKED
- **Segment Processor**: Complete pipeline (poll → generate → process → store → update)
- **Storage**: Local filesystem (dev) → S3 (production)

## Requirements

- Python 3.11+
- NVIDIA GPU with CUDA support
- FFmpeg
- PostgreSQL 15+
- VibeVoice models and voice samples

## Development Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Set environment variables
export DATABASE_URL="postgresql://user:pass@localhost:5432/podforger"
export MODELS_DIR="/path/to/vibevoice/models"
export VOICES_DIR="/path/to/vibevoice/voices"
export OUTPUT_DIR="/path/to/output"

# Run tests
pytest tests/ -v --cov=tts_service

# Run service
python -m worker.main
```

## Docker Deployment

```bash
# Build image
docker build -t podforger-tts:latest .

# Run with docker-compose (development)
docker-compose up -d

# Run with docker-compose (production with VPN)
docker-compose -f docker-compose.prod.yml up -d
```

## Testing

```bash
# Run all tests with coverage
pytest tests/ -v --cov=tts_service --cov-report=html

# Run unit tests only
pytest tests/unit/ -v

# Run integration tests only
pytest tests/integration/ -v
```

## Configuration

See `config/settings.py` for environment variables and configuration options.

## Documentation

- Design Document: `docs/design/DD-14-TTS-Service-Extraction.md`
- Implementation Checklist: `docs/design/DD-14-Implementation-Checklist.md`
- Database Schema: `docs/db_datamodel.md`

## License

Proprietary
