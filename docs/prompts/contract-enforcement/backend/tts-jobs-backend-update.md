# AI Agent Prompt: Update TTS Jobs API Backend Pydantic Models

**Contract**: `api-contracts/v1/tts-jobs-api.yaml`

## Key Field Mappings
- `job_id` → `jobId`
- `episode_id` → `episodeId`
- `job_status` → `jobStatus`
- `input_text` → `inputText`
- `output_file_path` → `outputFilePath`
- `error_message` → `errorMessage`
- `created_date` → `createdDate`
- `completed_at` → `completedAt`

## Files to Update
- `backend/app/schemas/tts_job.py`

## Reference
- **Report**: `docs/reports/contract-extraction/tts-jobs-backend-updates.md`
