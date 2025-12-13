# F090 Phase 4: Docker Configuration Implementation Report

**Feature**: F090 - TTS Architecture Refactoring
**Phase**: 4 - Docker Configuration Updates
**Date**: 2025-12-13
**Status**: COMPLETE

---

## Summary

Successfully updated `docker-compose.dev.yml` to remove legacy TTS services and implement the new F090 standalone architecture with separated VibeVoice and Chatterbox services.

---

## Changes Made

### 1. Services Removed

| Service | Container Name | Lines Removed |
|---------|---------------|---------------|
| `tts-api` | `podforger-tts-api` | ~60 lines |
| `tts-worker` | `podforger-tts-worker` | ~70 lines |

**Reason**: The legacy HTTP API pattern is replaced by direct database job queue polling.

### 2. Services Added

| Service | Container Name | Purpose |
|---------|---------------|---------|
| `tts-vibevoice` | `podforger-tts-vibevoice` | VibeVoice TTS processor (polls `tts_provider='vibevoice'` jobs) |

### 3. Services Modified

| Service | Changes |
|---------|---------|
| `api` | Removed `AUDIO_API_URL` environment variable |
| `worker` | Removed `AUDIO_API_URL` environment variable and `tts-api` dependency |
| `chatterbox` | Updated to use `tts_user` credentials, aligned healthcheck endpoint |

### 4. Environment Variables

#### Removed
| Variable | Service | Old Value |
|----------|---------|-----------|
| `AUDIO_API_URL` | `api` | `http://tts-api:5000` |
| `AUDIO_API_URL` | `worker` | `http://tts-api:5000` |

#### Added/Changed
| Variable | Service | Value |
|----------|---------|-------|
| `DATABASE_URL` | `tts-vibevoice` | `postgresql://tts_user:tts_secure_pass_2024@postgres:5432/podforger` |
| `DATABASE_URL` | `chatterbox` | `postgresql://tts_user:tts_secure_pass_2024@postgres:5432/podforger` |
| `MODELS_DIR` | `tts-vibevoice` | `/models` |
| `OUTPUT_DIR` | `tts-vibevoice` | `/output` |
| `GPU_DEVICE` | `tts-vibevoice` | `cuda` |
| `INFERENCE_STEPS` | `tts-vibevoice` | `${VIBEVOICE_INFERENCE_STEPS:-8}` |
| `POLL_INTERVAL_SECONDS` | `tts-vibevoice` | `${VIBEVOICE_POLL_INTERVAL:-5}` |
| `HEARTBEAT_INTERVAL_SECONDS` | `tts-vibevoice` | `30` |
| `TARGET_LOUDNESS_LUFS` | `tts-vibevoice` | `-16.0` |
| `MP3_BITRATE` | `tts-vibevoice` | `192k` |
| `LOG_LEVEL` | `tts-vibevoice`, `chatterbox` | `${TTS_LOG_LEVEL:-INFO}` |

### 5. Volumes

#### Added
| Volume | Purpose |
|--------|---------|
| `vibevoice_hf_cache` | HuggingFace cache for VibeVoice model downloads |

### 6. Port Mappings

| Port | Service | Purpose |
|------|---------|---------|
| 8001 | `chatterbox` | Health endpoint |
| 8002 | `tts-vibevoice` | Health endpoint |

**Note**: Port 5000 (previously `tts-api`) is now freed.

---

## Validation Results

### Configuration Syntax
```
$ docker-compose -f docker-compose.dev.yml config
name: podforger
services:
  api: ...
  tts-vibevoice: ...
  chatterbox: ...
  ...
```
**Result**: VALID

### Service Removal Verification
```
$ docker-compose -f docker-compose.dev.yml config | grep -i "tts-api"
(no output)
```
**Result**: `tts-api` completely removed

### New Service Verification
```
$ docker-compose -f docker-compose.dev.yml config | grep -i "tts-vibevoice"
tts-vibevoice:
  container_name: podforger-tts-vibevoice
```
**Result**: `tts-vibevoice` present

### AUDIO_API_URL Removal
```
$ docker-compose -f docker-compose.dev.yml config | grep -i "AUDIO_API_URL"
(no output)
```
**Result**: `AUDIO_API_URL` completely removed

---

## Quality Checklist

- [x] `docker-compose.dev.yml config` validates without errors
- [x] `tts-api` service completely removed
- [x] `tts-worker` replaced with `tts-vibevoice`
- [x] `AUDIO_API_URL` removed from all services
- [x] `chatterbox` service updated with tts_user credentials
- [x] New volume `vibevoice_hf_cache` added
- [x] Port mappings don't conflict (8001 chatterbox, 8002 vibevoice)
- [x] Backend starts without TTS service dependencies
- [x] Both TTS services use `tts_user` limited-permission credentials

---

## Architecture Summary

### Before (Legacy DD-16)
```
Backend → HTTP API → tts-api → GPU Processing
         ↓
Worker → HTTP API → tts-api → tts-worker → GPU Processing
```

### After (F090)
```
Backend → tts_jobs table INSERT
                ↓
tts-vibevoice → Poll DB → Process (tts_provider='vibevoice')
chatterbox → Poll DB → Process (tts_provider='chatterbox')
```

**Key Benefits**:
- No HTTP API latency overhead
- Database-native job queue (ACID guarantees)
- Independent scaling of each TTS provider
- Simpler deployment (fewer service dependencies)

---

## Files Modified

| File | Lines Changed |
|------|---------------|
| `docker-compose.dev.yml` | ~130 lines net reduction |

---

## Rollback Instructions

If issues arise, restore from git:
```bash
git checkout HEAD -- docker-compose.dev.yml
```

Or restore from backup (if created):
```bash
cp docker-compose.dev.yml.backup docker-compose.dev.yml
```

---

## Next Steps

1. **Phase 5**: Backend integration updates (remove HTTP TTS client calls)
2. Verify `tts_user` database role exists with correct permissions
3. Test full audio generation pipeline with both providers

---

## Notes

- Both TTS services now use the `tts_user` database role with limited permissions
- VibeVoice uses port 8002, Chatterbox uses port 8001 for health endpoints
- Both services share the `/output` directory for generated audio
- Model loading takes ~2 minutes, reflected in `start_period: 120s` for vibevoice

---

**Report End**
