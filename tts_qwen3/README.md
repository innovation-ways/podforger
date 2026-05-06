# Qwen3 TTS Service for PodForger

Multi-language TTS service using Qwen3-TTS model with instruction control and voice cloning.

## Features

- **10 Languages**: Chinese, English, German, Japanese, Korean, Spanish, French, Italian, Portuguese, Russian
- **9 Premium Speakers**: Preset voices with distinct characteristics (CustomVoice variant)
- **Instruction Control**: Natural language control for emotion, tone, and prosody
- **Voice Cloning**: Clone voices from 3-10 second audio samples (Base variant)
- **Ultra-Low Latency**: 97ms first-packet latency

## Quick Start

### Prerequisites

- NVIDIA GPU with CUDA 12.8+ support (16GB+ VRAM for 1.7B models)
- Docker with NVIDIA Container Toolkit
- PostgreSQL database

### Environment Variables

```bash
DATABASE_URL=postgresql://tts_user:password@localhost:5432/podforger
GPU_DEVICE=cuda:0
QWEN3_MODEL_VARIANT=1.7B-CustomVoice
QWEN3_DEFAULT_SPEAKER=Ryan
QWEN3_USE_FLASH_ATTENTION=true
VOICES_DIR=/voices
OUTPUT_DIR=/output
MODELS_DIR=/models
```

### Build and Run

```bash
# Build Docker image (from podforger root)
docker build -t qwen3-tts -f tts_qwen3/Dockerfile .

# Run with GPU support
docker run --gpus all \
  -v $(pwd)/tts_qwen3/voices:/voices \
  -v $(pwd)/tts_qwen3/models:/models \
  -v /path/to/output:/output \
  -e DATABASE_URL=postgresql://... \
  -p 8000:8000 \
  qwen3-tts
```

### Download Models (Optional - for Local Loading)

```bash
# Download to local models directory
pip install huggingface_hub
huggingface-cli download Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice \
  --local-dir ./models
```

## Model Variants

| Variant | Use Case | VRAM | Features |
|---------|----------|------|----------|
| **1.7B-CustomVoice** | Podcasts (recommended) | 16GB | 9 speakers, instruction control |
| **0.6B-CustomVoice** | Resource-constrained | 8GB | 9 speakers, instruction control |
| **1.7B-Base** | Custom voice cloning | 16GB | Clone from reference audio |
| **0.6B-Base** | Lightweight cloning | 8GB | Clone from reference audio |
| **1.7B-VoiceDesign** | Novel voices | 16GB | Create voices from descriptions |

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /api/health` | Health check with GPU status |
| `GET /api/ready` | Readiness check |
| `GET /api/speakers` | List available speakers |
| `GET /api/voices` | List cached voice prompts |

## Directory Structure

```
tts_qwen3/
├── Dockerfile           # Container build file
├── pyproject.toml       # Python package config
├── README.md            # This file
├── QWEN3_FEATURES.md    # Detailed feature documentation
├── models/              # Local model files (optional)
├── voices/              # Voice files for cloning
├── src/
│   └── qwen3_service/
│       ├── main.py      # Entry point
│       ├── config/      # Settings
│       ├── core/        # TTS client, audio processing
│       ├── worker/      # Job processing
│       └── api/         # Health endpoints
└── tests/               # Unit and integration tests
```

## Documentation

See [QWEN3_FEATURES.md](QWEN3_FEATURES.md) for detailed documentation on:
- Available speakers and their characteristics
- Instruction control examples
- Voice cloning setup
- Language support and quality metrics
- Performance optimization tips

## License

MIT License - See LICENSE file for details.
