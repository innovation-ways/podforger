# Dia 1.6B TTS Service for PodForger

Dia 1.6B Text-to-Speech service implementing PodForger's TTS architecture.

## Features

- **Native Multi-Speaker**: Uses `[S1]` and `[S2]` tags for two-speaker dialogue
- **Voice Cloning**: Zero-shot voice cloning from 5-10 second samples
- **Non-Verbal Expressions**: Supports `(laughs)`, `(sighs)`, `(coughs)`, etc.
- **Apache 2.0 License**: Free for commercial use

## Performance

| Mode | RTF | VRAM | Notes |
|------|-----|------|-------|
| Standard | ~0.4-0.5 | ~10GB | Default mode |
| Compiled | ~0.3 | ~10GB | With torch.compile |

## Architecture

```
tts_dia/
├── src/dia_service/
│   ├── main.py              # FastAPI + Worker entry point
│   ├── config/settings.py   # Environment configuration
│   ├── core/
│   │   ├── dia_client.py    # Dia model wrapper
│   │   ├── audio_processor.py
│   │   └── script_parser.py # "Speaker N:" to [S1]/[S2] conversion
│   ├── worker/
│   │   ├── job_processor.py # Job processing logic
│   │   └── job_worker.py    # Worker lifecycle
│   └── api/health.py        # Health endpoints
├── voices/                   # Voice reference files
├── models/                   # Downloaded model cache
└── Dockerfile
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | - | PostgreSQL connection string |
| `VOICES_DIR` | `/voices` | Voice reference directory |
| `OUTPUT_DIR` | `/output` | Audio output directory |
| `MODELS_DIR` | `/models` | Model cache directory |
| `DEVICE` | `cuda` | PyTorch device |
| `USE_TORCH_COMPILE` | `false` | Enable torch.compile |
| `TEMPERATURE` | `1.8` | Sampling temperature |
| `TOP_P` | `0.90` | Nucleus sampling |
| `TOP_K` | `45` | Top-k sampling |
| `GUIDANCE_SCALE` | `3.0` | CFG scale |

## Voice Files

Place voice reference files in `/voices`:
- `speaker1.wav` - WAV file (5-10 seconds)
- `speaker1.txt` - Transcription of the audio

Example transcription file (`speaker1.txt`):
```
Hello, welcome to our podcast. Today we'll be discussing the latest in AI technology.
```

## API Endpoints

- `GET /api/health` - Health check with GPU/model status
- `GET /api/ready` - Readiness check
- `GET /api/voices` - List available voices
- `GET /api/info` - Service configuration

## Usage

### Docker Compose

```yaml
dia-tts:
  build:
    context: .
    dockerfile: tts_dia/Dockerfile
  environment:
    DATABASE_URL: postgresql://tts_user:pass@postgres:5432/podforger
  volumes:
    - ./tts_dia/voices:/voices:ro
    - ./tts_dia/models:/models:ro
    - ./output:/output
  runtime: nvidia
```

### Local Development

```bash
cd tts_dia
pip install -e .
python -m dia_service.main
```

## Speaker Tag Conversion

PodForger uses "Speaker N:" format, which is converted to Dia's native tags:

| PodForger Format | Dia Format |
|------------------|------------|
| `Speaker 1: Hello` | `[S1] Hello` |
| `Speaker 2: Hi there` | `[S2] Hi there` |

## Non-Verbal Expressions

Supported expressions (include in script):
- `(laughs)`, `(coughs)`, `(sighs)`, `(gasps)`
- `(singing)`, `(mumbles)`, `(screams)`
- `(sneezes)`, `(chuckle)`, `(whistles)`
- `(clears throat)`, `(applause)`, etc.

## License

Apache 2.0
