# TTS Service Test Results

**Date**: 2025-10-30
**Status**: ✅ **PASSED**

## Test Summary

The PodForger TTS service has been successfully tested and is fully operational.

### Service Configuration
- **Model**: VibeVoice 1.5B
- **Device**: NVIDIA GPU (CUDA)
- **Available Voices**: 9 voices
- **Audio Sample Rate**: 24,000 Hz
- **API Port**: 5000

### Available Voices
1. en-Alice_woman
2. en-Carter_man
3. en-Frank_man
4. en-Mary_woman_bgm
5. en-Maya_woman
6. in-Samuel_man
7. zh-Anchen_man_bgm
8. zh-Bowen_man
9. zh-Xinran_woman

## Test Execution

### Test 1: Health Check
- **Endpoint**: `GET /health`
- **Status**: ✅ PASSED
- **Response Time**: ~100ms
- **Result**: Service is healthy with 9 available voices on CUDA

### Test 2: Audio Generation
- **Endpoint**: `POST /generate`
- **Status**: ✅ PASSED
- **Input Text**: "Speaker 0: Hello! This is a test of the PodForger TTS service using VibeVoice. The system is now operational and ready to generate high-quality speech."
- **Voice**: en-Alice_woman
- **Language**: en
- **Generation Time**: ~5-10 seconds

### Generated Audio Files

#### WAV Output
- **File**: `test_output.wav`
- **Size**: 416,044 bytes (407 KB)
- **Duration**: 8.67 seconds
- **Format**: PCM_S16LE, 24,000 Hz, mono
- **Bitrate**: 384 kb/s

#### MP3 Output
- **File**: `test_output.mp3`
- **Size**: 84 KB
- **Duration**: 8.67 seconds
- **Format**: MP3
- **Bitrate**: 78.7 kbits/s
- **Compression Ratio**: 79.8% reduction from WAV

## API Usage Example

### Single Speaker Generation

```bash
curl -X POST http://localhost:5000/generate \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Speaker 0: Your text here",
    "voice_file": "en-Alice_woman",
    "language": "en"
  }'
```

### Multi-Speaker Generation

```bash
curl -X POST http://localhost:5000/generate_multi_speaker \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Speaker 0: Hello from speaker one.\nSpeaker 1: And hello from speaker two!",
    "voice_files": ["en-Alice_woman", "en-Carter_man"],
    "language": "en"
  }'
```

## Important Notes

### Text Formatting Requirements
The TTS service requires text to be formatted with speaker labels:
- **Single Speaker**: `"Speaker 0: Your text here"`
- **Multi-Speaker**: Each line must start with `"Speaker N:"` where N is 0, 1, 2, etc.

Example multi-speaker script:
```
Speaker 0: Welcome to the podcast!
Speaker 1: Thanks for having me!
Speaker 0: Let's dive into today's topics.
```

### Performance Notes
- **Model Loading**: Takes approximately 2-3 minutes on first startup
- **Generation Speed**: ~3-4x slower without Flash Attention
- **Flash Attention**: Not enabled (requires 16GB+ RAM and rebuild)
- **GPU Memory**: Using approximately 5.4 GB

### Docker Configuration
The service is running with:
- Port mapping: `5000:5000`
- GPU runtime: NVIDIA CUDA 12.8.0
- Network: `backend_podforger-network`
- Output volume: `./output` (shared between API and worker)

## Deployment Status

### Containers Running
1. **podforger-tts-api**: API server (FastAPI on port 5000)
2. **podforger-tts-worker**: Async job worker for queue processing

### Health Checks
Both containers are configured with health checks:
- **API**: Checks `/health` endpoint every 30s
- **Worker**: Checks database connectivity every 30s

## Next Steps

The TTS service is now ready for integration with the PodForger backend:

1. ✅ Service is operational
2. ✅ Audio generation confirmed
3. ✅ MP3 conversion working
4. ⏳ Integration with episode generation pipeline
5. ⏳ Async job queue processing
6. ⏳ Multi-speaker podcast generation

## Test Files

All test files are located in `/mnt/c/dev/sandbox/podforger/tts_service/`:
- `test_tts.py` - Test script for service validation
- `test_output.wav` - Generated WAV audio (407 KB, 8.67s)
- `test_output.mp3` - Generated MP3 audio (84 KB, 8.67s)

## Performance Optimization

### Current Configuration
- Flash Attention: **Disabled** (development mode)
- Performance Impact: 3-4x slower generation

### Production Configuration
To enable Flash Attention for 3-4x faster generation:
1. Set `INSTALL_FLASH_ATTN=true` in `tts_service/.env`
2. Rebuild: `docker-compose build --no-cache`
3. Compilation takes 10-15 minutes
4. Requires 16GB+ RAM during build

See `tts_service/FLASH_ATTN_SETUP.md` for detailed instructions.

---

**Test Completed**: 2025-10-30 21:13 UTC
**Test Status**: ✅ ALL TESTS PASSED
**Service Status**: 🟢 OPERATIONAL
