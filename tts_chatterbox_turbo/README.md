# Chatterbox Turbo TTS Service

TTS service for PodForger using Chatterbox Turbo model for 6x faster inference.

## Overview

This service processes TTS jobs from the `tts_jobs` table where `tts_provider='chatterbox_turbo'`. It uses the distilled single-step Chatterbox Turbo model which is approximately 6x faster than the standard Chatterbox model.

## Key Differences from Standard Chatterbox

| Feature | Standard Chatterbox | Chatterbox Turbo |
|---------|---------------------|------------------|
| **Parameters** | 500M | 350M |
| **Decoder Steps** | 10 | 1 (distilled) |
| **Speed** | ~0.5 RTF | ~0.08 RTF (6x faster) |
| **Languages** | English | English only |
| **exaggeration param** | ✅ Supported | ❌ Not supported |
| **cfg_weight param** | ✅ Supported | ❌ Not supported |
| **Paralinguistic tags** | ❌ No | ✅ [laugh], [cough], [chuckle] |

## Configuration

Environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection URL | Required |
| `VOICES_DIR` | Directory with voice WAV files | `/voices` |
| `OUTPUT_DIR` | Output directory for generated audio | `/output` |
| `GPU_DEVICE` | PyTorch device | `cuda` |
| `POLL_INTERVAL_SECONDS` | Job polling interval | `5` |
| `HOST` | API server host | `0.0.0.0` |
| `PORT` | API server port | `8000` |

## Usage

### Docker Compose

```yaml
chatterbox-turbo:
  build:
    context: .
    dockerfile: tts_chatterbox_turbo/Dockerfile
  environment:
    - DATABASE_URL=postgresql://tts_user:password@postgres:5432/podforger
    - GPU_DEVICE=cuda
  volumes:
    - ./voices:/voices:ro
    - tts_output:/output
  runtime: nvidia
```

### Setting Provider for a Podcast

```sql
UPDATE podcasts SET tts_provider = 'chatterbox_turbo' WHERE podcast_id = ?;
```

## API Endpoints

- `GET /api/health` - Health check with GPU status
- `GET /api/ready` - Readiness check
- `GET /api/voices` - List available cached voices

## License

MIT
