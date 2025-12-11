# Chatterbox TTS POC - Multi-Speaker Podcast Generation

This POC validates Chatterbox TTS for production podcast generation with FastAPI backend and monitoring frontend.

## Overview

Features:
- **Multi-speaker support**: 2-4 speakers with voice cloning from reference audio
- **Voice pre-caching**: Embeddings loaded on startup for fast generation
- **Real-time monitoring**: Frontend with progress tracking and timing metrics
- **Configurable parameters**: Full control over generation quality and style

## Architecture

```
Text Script → Script Parser → Chatterbox TTS → Audio Segments → Concatenation → Final MP3
                                   ↑
                            Voice Cache
                         (Pre-loaded embeddings)
```

### Pipeline Components
| Component | Model | Function | Speed |
|-----------|-------|----------|-------|
| T3 | Llama 0.5B | Text → Speech tokens | ~26 tokens/sec |
| S3Gen | CFM + HiFT | Tokens → Waveform | ~3s for 10s audio |
| Voice Encoder | LSTM | Reference → Embedding | ~0.5s |

## Quick Start (Docker)

### 1. Add Voice References
Place `.wav` files in the `voices/` directory:
```
voices/
├── speaker_0.wav  # Host voice (5-15 seconds clean audio)
├── speaker_1.wav  # Guest 1 voice
├── speaker_2.wav  # Guest 2 voice (optional)
└── speaker_3.wav  # Guest 3 voice (optional)
```

### 2. Build and Run with Docker
```bash
cd chatterbox-poc

# Build the Docker image
docker-compose -f docker-compose.poc.yml build

# Start the container
docker-compose -f docker-compose.poc.yml up -d

# View logs
docker-compose -f docker-compose.poc.yml logs -f
```

### 3. Open Frontend
Navigate to `http://localhost:8000` in your browser.

### 4. Stop the Container
```bash
docker-compose -f docker-compose.poc.yml down
```

## Quick Start (Local - No Docker)

### 1. Add Voice References (same as above)

### 2. Start the API Server
```bash
cd chatterbox-poc
pip install fastapi uvicorn[standard] python-multipart soundfile
python -m api.main
# Server runs at http://localhost:8000
```

### 3. Open Frontend
Navigate to `http://localhost:8000` in your browser.

### 4. Generate Podcast
Enter a script in the format:
```
Speaker 0: Welcome to the show! Today we have a special guest.
Speaker 1: Thanks for having me, excited to be here.
Speaker 0: Let's dive into today's topic.
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check + model status |
| `GET` | `/voices` | List available cached voices |
| `POST` | `/generate` | Generate audio from script |
| `GET` | `/jobs/{id}` | Get job status and progress |
| `GET` | `/output/{id}` | Download generated audio |

### Generate Request Example
```json
{
  "script": "Speaker 0: Hello world.\nSpeaker 1: Hi there!",
  "voice_mapping": {
    "0": "speaker_0.wav",
    "1": "speaker_1.wav"
  },
  "parameters": {
    "exaggeration": 0.5,
    "cfg_weight": 0.3,
    "temperature": 0.8,
    "seed": 0,
    "min_p": 0.05,
    "top_p": 1.0,
    "repetition_penalty": 1.2
  }
}
```

## Generation Parameters

| Parameter | Range | Default | Description |
|-----------|-------|---------|-------------|
| Exaggeration | 0.25 - 2.0 | 0.5 | Voice expressiveness (0.5 = neutral) |
| CFG/Pace | 0.0 - 1.0 | 0.3 | Classifier-free guidance weight |
| Temperature | 0.05 - 5.0 | 0.8 | Sampling randomness |
| Seed | 0+ | 0 | Random seed (0 = random) |
| min_p | 0.0 - 1.0 | 0.05 | Min-p sampling threshold |
| top_p | 0.0 - 1.0 | 1.0 | Nucleus sampling (1.0 = disabled) |
| Repetition Penalty | 1.0 - 2.0 | 1.2 | Reduces repetitive output |

See [Parameter Guide](parameter_guide.md) for detailed explanations.

## Performance Benchmarks

| Metric | Value | Notes |
|--------|-------|-------|
| RTF (Real-Time Factor) | 0.91x | Faster than real-time |
| Voice Conditioning | 0.5s | Per new voice |
| T3 Inference | ~4s | For 10s audio |
| S3Gen Vocoder | ~3s | For 10s audio |
| Total (cached voice) | ~8s | For 10s audio |

### Optimizations Applied
- `soundfile` for audio loading (vs librosa: 9s → 0.004s)
- Voice conditioning caching (eliminates 10s per repeat)
- SDPA attention (output_attentions=False)
- Resampler caching

## Project Structure

```
chatterbox-poc/
├── Dockerfile.poc                 # Docker image definition
├── docker-compose.poc.yml         # Docker Compose configuration
├── api/
│   ├── main.py                    # FastAPI application
│   ├── routes/tts.py              # TTS endpoints
│   ├── services/
│   │   ├── chatterbox_service.py  # TTS wrapper + caching
│   │   └── script_parser.py       # Multi-speaker parsing
│   └── models/schemas.py          # Pydantic models
├── frontend/
│   └── index.html                 # Monitoring dashboard
├── docs/
│   ├── POC_README.md              # This file
│   ├── script_creation_guidelines.md
│   ├── technical_review.md
│   └── parameter_guide.md
├── voices/                        # Voice reference files (mount point)
├── output/                        # Generated audio (mount point)
└── src/chatterbox/                # Core TTS library
```

## Documentation

- [Script Creation Guidelines](script_creation_guidelines.md) - How to write multi-speaker scripts
- [Technical Review](technical_review.md) - Architecture and performance analysis
- [Parameter Guide](parameter_guide.md) - Generation parameter tuning

## Docker Requirements

- **NVIDIA GPU** with CUDA support
- **NVIDIA Container Toolkit** installed ([installation guide](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/install-guide.html))
- **Docker** 19.03+ with GPU support
- **~10GB disk space** for the Docker image

### Verify GPU Support
```bash
# Check NVIDIA driver
nvidia-smi

# Check Docker GPU access
docker run --rm --gpus all nvidia/cuda:12.1-base nvidia-smi
```

## Known Limitations

- Maximum ~300 characters per segment (model constraint)
- Reference audio should be 5-15 seconds, clean speech
- GPU memory: ~6GB VRAM during generation
- Cold start: ~60-120s for model loading in Docker (first run downloads weights)
