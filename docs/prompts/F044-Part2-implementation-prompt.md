# Implementation Prompt: F044-Part2 - YouTube Integration: Video Generation & Upload Service

**Feature ID**: F044-Part2
**Design Document**: `docs/design/F044-Part2-Video-Upload.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09

---

## Mission

Implement video generation (FFmpeg) and YouTube upload service with background job processing.

## Critical Requirements

✅ Database migration: Create youtube_upload_jobs table
✅ FFmpeg video generation: Combine audio + image → MP4
✅ YouTube Data API v3 upload: Resumable upload with progress tracking
✅ Background job processing: Async task queue
✅ 4 API endpoints: POST /episodes/{id}/publish-youtube, GET/DELETE /youtube/jobs/{id}, DELETE /episodes/{id}/youtube
✅ Retry logic: Exponential backoff, max 3 retries
✅ File cleanup: Delete temp videos after upload
✅ 85%+ test coverage (25+ unit, 15+ integration tests)
✅ Security: Prevent command injection, path traversal

## Key Deliverables

1. **Migration**: `backend/alembic/versions/2025_11_09_1600_f044_part2_add_youtube_upload_jobs.py`
   - CREATE TABLE youtube_upload_jobs (13 columns, 4 indexes, status CHECK constraint)

2. **Models**: `backend/app/models/youtube_upload_job.py`

3. **Services**:
   - `backend/app/services/video_generation_service.py` - FFmpeg wrapper
   - `backend/app/services/youtube_upload_service.py` - YouTube API v3 upload

4. **Background Tasks**: `backend/app/tasks/youtube_upload_task.py` - Celery/RQ worker

5. **API Endpoints** (modify existing routers):
   - backend/app/api/v1/episodes.py: POST /{id}/publish-youtube, DELETE /{id}/youtube
   - backend/app/api/v1/youtube.py: GET/DELETE /jobs/{id}

6. **Tests**:
   - test_video_generation_service.py (25+ tests)
   - test_youtube_upload_service.py (30+ tests)
   - test_youtube_upload_flow.py (15+ integration tests)

7. **Documentation**:
   - docs/db_datamodel.md: youtube_upload_jobs table
   - docs/api-design.md: 4 endpoints

## TDD Workflow

RED: Write test for FFmpeg video generation
GREEN: Implement minimal FFmpeg call
REFACTOR: Add error handling, file validation

RED: Write test for YouTube upload
GREEN: Implement basic upload with googleapiclient
REFACTOR: Add retry logic, progress tracking

RED: Write test for background job processing
GREEN: Implement Celery task
REFACTOR: Add error handling, cleanup

## Security Requirements

🔒 FFmpeg: Use subprocess.run with list (NO shell=True)
🔒 Paths: Validate all file paths (prevent traversal)
🔒 Cleanup: Delete temp video files after success/failure
🔒 YouTube API: Token refresh handled by Part 1 service

## FFmpeg Command

```python
subprocess.run([
    "/usr/bin/ffmpeg",
    "-loop", "1",
    "-i", image_path,
    "-i", audio_path,
    "-c:v", "libx264",
    "-tune", "stillimage",
    "-c:a", "aac",
    "-b:a", "192k",
    "-pix_fmt", "yuv420p",
    "-shortest",
    output_path
], check=True, capture_output=True)
```

## Background Job Flow

```
1. User: POST /episodes/{id}/publish-youtube
2. API: Create job record (status: pending), enqueue task, return 202
3. Worker: Update status to 'processing'
4. Worker: Generate video with FFmpeg
5. Worker: Update status to 'uploading', upload to YouTube
6. Worker: Update episode.youtube_video_id
7. Worker: Update job status to 'completed'
8. Worker: Delete temp video file
```

## Retry Logic

```python
@retry(max_attempts=3, backoff=exponential(base=2), on=[HTTPException])
async def upload_to_youtube(...):
    # Upload logic
```

Start by reading the design document, then begin TDD implementation.

