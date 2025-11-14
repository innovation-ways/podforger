# AI Agent Prompt: Update Audio API Pydantic Models

**Contract**: `api-contracts/v1/audio-api.yaml`
**Target File**: `backend/app/schemas/audio.py`
**Task**: Add camelCase aliases to 8 Pydantic models
**Reference**: `docs/reports/contract-extraction/audio-backend-updates.md`

---

## Objective

Update Audio API Pydantic models to support camelCase field names while maintaining internal snake_case for database compatibility.

---

## Models to Update (8 total)

### File: backend/app/schemas/audio.py

1. **AudioFileMetadata** - Audio file information
   - `file_path` → `filePath`
   - `file_size` → `fileSize`
   - `created_date` → `createdDate`

2. **AudioProcessingJob** - Audio processing job tracking
   - `job_id` → `jobId`
   - `episode_id` → `episodeId`
   - `segment_id` → `segmentId`
   - `job_type` → `jobType`
   - `created_at` → `createdAt`
   - `started_at` → `startedAt`
   - `completed_at` → `completedAt`

3. **AudioProcessingStatus** - Processing status response
   - `job_id` → `jobId`
   - `is_complete` → `isComplete`
   - `error_message` → `errorMessage`

4. **AudioConcatenationRequest** - Concatenate audio files
   - `file_paths` → `filePaths`
   - `output_path` → `outputPath`

5. **AudioNormalizationRequest** - Normalize audio levels
   - `input_path` → `inputPath`
   - `output_path` → `outputPath`
   - `target_loudness` → `targetLoudness`

6. **AudioTrimRequest** - Trim audio file
   - `input_path` → `inputPath`
   - `output_path` → `outputPath`
   - `start_time` → `startTime`
   - `end_time` → `endTime`

7. **AudioFormatConversionRequest** - Convert audio format
   - `input_path` → `inputPath`
   - `output_path` → `outputPath`
   - `output_format` → `outputFormat`

8. **AudioOperationResponse** - Generic operation response
   - `output_path` → `outputPath`
   - `file_size` → `fileSize`

---

## Implementation Pattern

```python
from pydantic import BaseModel, Field, ConfigDict

class AudioFileMetadata(BaseModel):
    """Audio file metadata."""

    file_path: str = Field(..., alias="filePath")
    file_size: int = Field(..., alias="fileSize")
    duration: float
    format: str
    sample_rate: int = Field(..., alias="sampleRate")
    channels: int
    bitrate: int
    created_date: str = Field(..., alias="createdDate")

    model_config = ConfigDict(populate_by_name=True)
```

---

## Testing

```python
# Test camelCase acceptance
data = {
    "filePath": "/audio/episode.mp3",
    "fileSize": 5242880,
    "duration": 1800.0,
    "format": "mp3",
    "sampleRate": 44100,
    "channels": 2,
    "bitrate": 128000,
    "createdDate": "2025-11-14T10:00:00Z"
}
metadata = AudioFileMetadata(**data)
assert metadata.file_path == "/audio/episode.mp3"
```

---

## Summary

| File | Models | Fields with Aliases |
|------|--------|-------------------|
| audio.py | 8 | ~25 |

**Reference**: See `docs/reports/contract-extraction/audio-backend-updates.md` for complete field list and validation rules.
