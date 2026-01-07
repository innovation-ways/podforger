# F5-TTS Service

TTS service for PodForger using F5-TTS model for high-quality, fast voice cloning.

## Overview

This service processes TTS jobs from the `tts_jobs` table where `tts_provider='f5'`. F5-TTS is a flow-matching based TTS model that achieves ~0.15 RTF (3x faster than Chatterbox) with excellent voice cloning quality.

## Key Features

| Feature | Value |
|---------|-------|
| **RTF (Real-Time Factor)** | ~0.15 (3x faster than Chatterbox) |
| **Voice Cloning** | Zero-shot from 10-second sample |
| **Max Length** | ~30s per generation (auto-chunking for longer) |
| **Languages** | Multilingual (trained on 100K hours) |
| **Sample Rate** | 24000 Hz |
| **Architecture** | Flow Matching + Diffusion Transformer |

## Voice Files

F5-TTS uses zero-shot voice cloning, requiring:

1. **Voice WAV file**: `voices/<voice_id>.wav` (10-30 seconds of clean speech)
2. **Transcription file**: `voices/<voice_id>.txt` (optional but recommended)

### Example Structure

```
voices/
├── sarah.wav          # Voice sample
├── sarah.txt          # "Hello, this is Sarah speaking..."
├── mike.wav
└── mike.txt
```

**Note:** If no `.txt` file exists, F5-TTS will auto-transcribe, but results may be less accurate.

## Configuration

Environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection URL | Required |
| `VOICES_DIR` | Directory with voice WAV/TXT files | `/voices` |
| `OUTPUT_DIR` | Output directory for generated audio | `/output` |
| `MODELS_DIR` | Directory with pre-downloaded model files | `/models` |
| `DEVICE` | PyTorch device | `cuda` |
| `NFE_STEP` | Flow evaluation steps (16=fast, 32=quality) | `32` |
| `CFG_STRENGTH` | Classifier-free guidance strength | `2.0` |
| `SPEED` | Speech speed multiplier | `1.0` |
| `POLL_INTERVAL_SECONDS` | Job polling interval | `5` |
| `HOST` | API server host | `0.0.0.0` |
| `PORT` | API server port | `8000` |

## Usage

### Docker Compose

```yaml
f5-tts:
  build:
    context: .
    dockerfile: tts_f5/Dockerfile
  environment:
    - DATABASE_URL=postgresql://tts_user:password@postgres:5432/podforger
    - DEVICE=cuda
    - NFE_STEP=32
    - MODELS_DIR=/models
  volumes:
    - ./tts_f5/voices:/voices:ro
    - ./tts_f5/models:/models:ro
    - tts_output:/output
  runtime: nvidia
```

### Local Model Setup (Recommended)

To avoid downloading the model on every container restart, pre-download it locally:

```bash
# 1. Create models directory
mkdir -p tts_f5/models

# 2. Download the model from HuggingFace
# Option A: Using huggingface-cli
pip install huggingface_hub
huggingface-cli download SWivid/F5-TTS F5TTS_v1_Base/model_1250000.safetensors --local-dir tts_f5/models

# Option B: Direct download
wget https://huggingface.co/SWivid/F5-TTS/resolve/main/F5TTS_v1_Base/model_1250000.safetensors \
  -O tts_f5/models/model_1250000.safetensors
```

**Note:** The `tts_f5/models/` directory is in `.gitignore` - model files are managed locally, not in version control.

### Setting Provider for a Podcast

```sql
UPDATE podcasts SET tts_provider = 'f5' WHERE podcast_id = ?;
```

### Creating a Voice Reference

```bash
# 1. Record or extract 10-30 seconds of clean speech
ffmpeg -i source.mp3 -t 30 -ar 24000 voices/my_voice.wav

# 2. Create transcription file
echo "The exact transcription of what is said in the audio file." > voices/my_voice.txt
```

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /api/health` | Health check with GPU and model status |
| `GET /api/ready` | Readiness check (503 if not ready) |
| `GET /api/voices` | List available voices and their transcriptions |
| `GET /api/info` | Service configuration and capabilities |

## Performance Comparison

| Model | RTF | Speed vs Chatterbox |
|-------|-----|---------------------|
| **F5-TTS** | 0.15 | **3x faster** |
| Chatterbox | 0.5 | Baseline |
| Chatterbox Turbo | 0.08 | 6x faster |

## Troubleshooting

### Model Download

F5-TTS model weights (~2GB) can be loaded from:

1. **Local models directory** (recommended): Pre-download to `tts_f5/models/`
2. **HuggingFace cache**: Downloads on first run and caches

For production, use local models to avoid startup delays and HuggingFace dependencies.

### Voice Cloning Quality

For best results:
- Use clean audio without background noise
- Provide accurate transcription in `.txt` file
- Voice samples should be 10-30 seconds
- 24kHz sample rate recommended

### GPU Memory

F5-TTS requires ~6-8GB VRAM. If OOM errors occur:
- Reduce `NFE_STEP` to 16
- Use smaller batch sizes
- Clear CUDA cache between generations

## License

F5-TTS uses CC-BY-NC license for pre-trained weights (non-commercial).
For commercial use, train on licensed data or use alternative weights.

## References

- [F5-TTS GitHub](https://github.com/SWivid/F5-TTS)
- [F5-TTS Paper](https://arxiv.org/abs/2410.06885)
- [HuggingFace Model](https://huggingface.co/SWivid/F5-TTS)
