# Fish Speech 1.5 TTS Service for PodForger

Fish Speech 1.5 Text-to-Speech service for PodForger podcast generation.

## Features

- **Zero-shot voice cloning** from 10-30 second reference audio
- **Fast inference**: RTF ~0.07-0.14 on RTX 4090 (4-7x faster than Chatterbox)
- **Accelerated mode**: Optional `torch.compile` for 10x speedup (RTF ~0.07)
- **13 language support**: EN, ZH, JA, KO, FR, DE, ES, IT, PT, RU, AR, TH, VI
- **Low error rates**: 0.4% CER, 0.8% WER

## Configuration

Environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | (required) | PostgreSQL connection URL |
| `VOICES_DIR` | `/voices` | Directory containing voice WAV files |
| `OUTPUT_DIR` | `/output` | Directory for generated audio |
| `MODELS_DIR` | `/models` | Directory for pre-downloaded models |
| `DEVICE` | `cuda` | PyTorch device (`cuda` or `cpu`) |
| `COMPILE` | `false` | Enable `torch.compile` for 10x speedup |
| `TOP_P` | `0.7` | Top-p sampling parameter |
| `TEMPERATURE` | `0.7` | Temperature for sampling |
| `REPETITION_PENALTY` | `1.2` | Repetition penalty |
| `POLL_INTERVAL_SECONDS` | `5` | Job polling interval |
| `HEARTBEAT_INTERVAL_SECONDS` | `30` | Worker heartbeat interval |
| `TARGET_LOUDNESS_LUFS` | `-16.0` | Target loudness for output |

## Voice Files

Place voice reference files in the `voices/` directory:
- WAV files: 10-30 seconds of clear speech at any sample rate
- Optional TXT files: Transcription of the audio (improves quality)

Example:
```
voices/
├── en-Alice_woman.wav
├── en-Alice_woman.txt  # "Hello, my name is Alice and this is my voice sample."
├── en-Carter_man.wav
└── en-Carter_man.txt
```

## Standard vs Accelerated Mode

### Standard Mode (default)
- No compilation overhead
- RTF ~0.14 (7x faster than realtime)
- Faster startup (~30s)

### Accelerated Mode (`COMPILE=true`)
- Uses `torch.compile()` for kernel fusion
- RTF ~0.07 (14x faster than realtime) - 2x speedup!
- First inference takes 30-60s for compilation
- Longer startup (~90s total)

## Docker Usage

```bash
# Build
docker build -t podforger/fish-speech:latest -f tts_fish/Dockerfile .

# Run
docker run --gpus all \
  -e DATABASE_URL=postgresql://user:pass@host:5432/db \
  -v ./voices:/voices:ro \
  -v ./output:/output \
  -p 8004:8000 \
  podforger/fish-speech:latest
```

## API Endpoints

- `GET /api/health` - Health check with GPU status
- `GET /api/ready` - Readiness check
- `GET /api/voices` - List available voices
- `GET /api/info` - Service configuration

## Performance

| Mode | RTF | Speed vs Realtime | Speed vs Chatterbox |
|------|-----|-------------------|---------------------|
| Standard | 0.14 | 7x | 3.5x faster |
| Accelerated | 0.07 | 14x | 7x faster |

## Model

Uses `fishaudio/fish-speech-1.5` from HuggingFace Hub.
Model is downloaded automatically on first run (~2GB).

## License

Apache 2.0 (same as Fish Speech)
