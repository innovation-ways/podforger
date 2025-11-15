# AI Agent Prompt: Update Episodes API Backend Pydantic Models

**Contract**: `api-contracts/v1/episodes-api.yaml`
**Task**: Add camelCase aliases to Episode Pydantic models

## Key Field Mappings
- `episode_id` → `episodeId`
- `podcast_id` → `podcastId`
- `episode_number` → `episodeNumber`
- `audio_file_path` → `audioFilePath`
- `duration_seconds` → `durationSeconds`
- `file_size_bytes` → `fileSizeBytes`
- `created_date` → `createdDate`
- `updated_at` → `updatedAt`

## Files to Update
- `backend/app/schemas/episode.py`

## Reference
- **Report**: `docs/reports/contract-extraction/episodes-backend-updates.md`
