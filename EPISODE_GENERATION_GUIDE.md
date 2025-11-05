# Episode Generation Guide

## Overview

This guide explains how to generate podcast episodes using the PodForger system with local storage configured.

## Recent Changes

### Local Storage Implementation ✅

The system has been configured to use local filesystem storage instead of AWS S3 for development:

- **Storage Location**: `/output/segments/<episode_id>/` inside Docker containers
- **Configuration**: `STORAGE_MODE=local` in settings
- **File Format**: WAV audio files with file:// URIs (e.g., `file:///output/segments/119/401.wav`)
- **Audio Metadata**: Duration extracted via FFprobe

### Files Created

1. **`/backend/app/services/local_audio_storage_service.py`**
   - Implements local filesystem storage
   - Compatible with AudioStorageService interface
   - Handles upload, download, existence checking, and duration extraction

2. **`/backend/app/services/storage_factory.py`**
   - Factory pattern for storage selection
   - Switches between local and S3 based on STORAGE_MODE config

3. **`/backend/app/core/config.py`** (Updated)
   - Added `STORAGE_MODE` setting (default: "local")
   - Added `LOCAL_STORAGE_PATH` (default: "/output")
   - Added `LOCAL_STORAGE_BASE_URL` (optional HTTP URL for serving files)

4. **`/backend/app/services/audio_generation_service.py`** (Updated)
   - Uses storage factory instead of hardcoded S3
   - Supports both local and S3 storage seamlessly

## Episode Generation Methods

### Method 1: API-Based Generation (Recommended) ✅

Use the provided `generate_episode.sh` script:

```bash
./generate_episode.sh
```

**What it does**:
- Sends POST request to `/api/v1/episodes/generate` endpoint
- Creates episode for podcast_id=1 with current date
- Returns episode_id and status
- Episode generation happens asynchronously in background worker

**Example Output**:
```json
{
    "episode_id": 119,
    "podcast_id": 1,
    "episode_number": 87,
    "status": "pending"
}
```

### Method 2: Direct API Call

Use curl directly:

```bash
curl -X POST "http://localhost:8000/api/v1/episodes/generate" \
  -H "Content-Type: application/json" \
  -d '{
    "podcast_id": 1,
    "date": "2025-10-30"
  }'
```

### Method 3: CLI Script (Requires Setup)

The original `podforger_cli.py` script requires the `scripts/` directory and additional dependencies. Currently not recommended due to mounting complexity.

## Episode Generation Pipeline

1. **Script Generation**:
   - Intro segment
   - News segment (5 articles)
   - Main transition
   - Topic segments (3 topics)
   - Quick transitions
   - Outro segment

2. **Audio Generation** (TTS):
   - Each segment is processed by VibeVoice TTS
   - Multi-speaker scripts are handled automatically
   - Audio files saved to `/output/segments/<episode_id>/`

3. **File Storage**:
   - WAV files created in local storage
   - Database updated with file URIs
   - Duration metadata extracted via FFprobe

## Monitoring Episode Generation

### Check Episode Status

```bash
# Via API
curl http://localhost:8000/api/v1/episodes/119

# Via database
docker exec podforger_postgres psql -U podforger -d podforger \
  -c "SELECT episode_id, status, episode_number FROM episodes WHERE episode_id = 119;"
```

### Check Worker Logs

```bash
# Tail worker logs
docker logs -f podforger_worker

# Search for specific episode
docker logs podforger_worker 2>&1 | grep "episode_id.*119"
```

### Check Generated Audio Files

```bash
# List audio files for episode 119
docker exec podforger_worker ls -lh /output/segments/119/

# Check from host (if output is bind-mounted)
ls -lh backend/output/segments/119/
```

## Troubleshooting

### Issue: S3 Credentials Error

**Solution**: System is now configured for local storage. No S3 credentials needed.

### Issue: CLI Script Not Found

**Solution**: Use the API-based method (`generate_episode.sh`) instead.

### Issue: Missing /output Directory

**Solution**:
```bash
# Create output directory in worker container
docker exec podforger_worker mkdir -p /output
docker exec podforger_worker chmod 777 /output
```

### Issue: Audio Generation Fails

**Check**:
1. Worker logs: `docker logs podforger_worker`
2. TTS service status: `docker ps | grep podforger-tts`
3. Database connection: Episode status should show progress
4. Voice files: Ensure caster voice files exist in TTS service

### Issue: Slow Generation

**Normal Behavior**:
- Script generation: 30-60 seconds (LLM processing)
- Audio generation: 2-5 minutes per episode (depends on TTS speed)
- Total time: 5-10 minutes for complete episode

## Configuration Reference

### Storage Mode Settings

**Local Mode** (Current):
```python
STORAGE_MODE = "local"
LOCAL_STORAGE_PATH = "/output"
LOCAL_STORAGE_BASE_URL = None  # Optional HTTP serving
```

**S3 Mode** (Production):
```python
STORAGE_MODE = "s3"
S3_EPISODE_BUCKET = "podforger-audio"
AWS_REGION = "us-east-1"
AWS_ACCESS_KEY_ID = "your-key"
AWS_SECRET_ACCESS_KEY = "your-secret"
```

### Switching to S3

1. Update `backend/app/core/config.py`:
   ```python
   STORAGE_MODE: str = "s3"
   ```

2. Set AWS credentials in environment or `.env.dev`:
   ```bash
   AWS_ACCESS_KEY_ID=your-key
   AWS_SECRET_ACCESS_KEY=your-secret
   S3_EPISODE_BUCKET=podforger-audio
   AWS_REGION=us-east-1
   ```

3. Restart worker:
   ```bash
   docker-compose restart worker
   ```

## Testing

### Verify Local Storage

```python
# Inside worker container
docker exec -it podforger_worker python

from app.services.storage_factory import create_storage_service

storage = create_storage_service()
print(f"Storage type: {type(storage).__name__}")
print(f"Base path: {storage.base_path}")
# Should output:
# Storage type: LocalAudioStorageService
# Base path: /output
```

### Test Episode Generation

1. Generate episode:
   ```bash
   ./generate_episode.sh
   ```

2. Monitor progress:
   ```bash
   docker logs -f podforger_worker
   ```

3. Verify audio files created:
   ```bash
   docker exec podforger_worker ls -lh /output/segments/<episode_id>/
   ```

4. Check database:
   ```bash
   docker exec podforger_postgres psql -U podforger -d podforger \
     -c "SELECT segment_id, segment_type, audio_file_path, audio_duration_seconds
         FROM episode_segments WHERE episode_id = <episode_id>;"
   ```

## Success Indicators

✅ Episode created with status "pending"
✅ Worker logs show "Generating X segment" messages
✅ Audio files appear in `/output/segments/<episode_id>/`
✅ Database shows file URIs (file:///output/segments/...)
✅ Audio duration extracted and stored

## Next Steps

1. **Episode Concatenation**: Implement final audio assembly
2. **Web Serving**: Configure HTTP server for /output directory if needed
3. **Production Migration**: Switch to S3 when deploying
4. **Monitoring**: Set up alerts for failed episodes
5. **Optimization**: Tune TTS parameters for quality/speed balance
