# F044-Part2 - YouTube Integration: Video Generation & Upload Service

**Feature ID**: F044-Part2
**Version**: 1.0
**Last Updated**: 2025-11-09
**Status**: Design
**Author**: AI Technical Writer
**Reviewer**: Pending

---

## Table of Contents

1. [Overview](#1-overview)
2. [Database Changes](#2-database-changes)
3. [API Changes](#3-api-changes)
4. [Seed Data / Configuration](#4-seed-data--configuration)
5. [Test Requirements](#5-test-requirements)
6. [Security Considerations](#6-security-considerations)
7. [Performance Requirements](#7-performance-requirements)
8. [Implementation Details](#8-implementation-details)
9. [Rollback Plan](#9-rollback-plan)
10. [Acceptance Criteria](#10-acceptance-criteria)
11. [Definition of Done](#11-definition-of-done)

---

## 1. Overview

### Feature Summary

Part 2 implements the core video generation and YouTube upload functionality. This includes using FFmpeg to combine podcast audio files with static cover art images into MP4 videos, uploading these videos to YouTube via the YouTube Data API v3, and managing upload jobs asynchronously via background task queue. The system will track upload job status, handle API quota limits, implement retry logic for failures, and clean up temporary video files after upload.

**Key Capabilities**:
- Generate MP4 videos from audio + image using FFmpeg
- Upload videos to YouTube Data API v3
- Asynchronous background job processing (non-blocking)
- Job status tracking (pending, processing, completed, failed)
- Retry logic with exponential backoff
- YouTube API quota monitoring
- Temporary file cleanup
- Episode publish/unpublish from YouTube

### Feature ID
- **ID**: F044-Part2
- **Phase**: Phase 3.5 - Distribution
- **Priority**: MEDIUM
- **Effort Estimate**: Medium (2 days)

### Dependencies
- **Depends On**:
  - F044-Part1: Database & OAuth - Need youtube_channels and access tokens
  - FFmpeg installed on server
  - YouTube Data API v3 quotas configured
- **Blocks**:
  - F044-Part3: Frontend Integration - Cannot show UI without upload functionality

### Affected Modules
- [x] Backend (Python/FastAPI)
- [ ] Frontend (Next.js/React)
- [x] Database (PostgreSQL) - youtube_upload_jobs table
- [ ] TTS Service
- [x] Task Queue / Worker - Background upload processing
- [ ] Documentation Only

### Related Documents
- **Functional Requirements**: `docs/design/Future_Enhancements_Phase3_overview.md` (F044 section)
- **Part 1 Design**: `docs/design/F044-Part1-Database-OAuth.md`
- **API Design**: `docs/api-design.md` (will update)
- **Database Schema**: `docs/db_datamodel.md` (will update)

---

## 2. Database Changes

### Schema Changes Required
- [x] **YES** - Database schema will be modified (youtube_upload_jobs table)

---

### 2.1 Migration Details

#### Migration File
- **File Name**: `2025_11_09_1600_f044_part2_add_youtube_upload_jobs.py`
- **Location**: `backend/alembic/versions/`

#### Migration Description
This migration creates the `youtube_upload_jobs` table to track asynchronous YouTube video upload jobs with status, progress, error handling, and retry logic.

#### Migration SQL (upgrade)
```sql
-- Create youtube_upload_jobs table
CREATE TABLE youtube_upload_jobs (
    id SERIAL PRIMARY KEY,
    episode_id INTEGER NOT NULL REFERENCES episodes(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    video_file_path TEXT,
    youtube_video_id VARCHAR(50),
    progress INTEGER DEFAULT 0,
    error_message TEXT,
    retry_count INTEGER DEFAULT 0,
    max_retries INTEGER DEFAULT 3,
    created_at TIMESTAMP DEFAULT NOW(),
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    CONSTRAINT chk_status CHECK (status IN ('pending', 'processing', 'uploading', 'completed', 'failed', 'cancelled'))
);

-- Create indexes
CREATE INDEX idx_youtube_upload_jobs_episode_id ON youtube_upload_jobs(episode_id);
CREATE INDEX idx_youtube_upload_jobs_user_id ON youtube_upload_jobs(user_id);
CREATE INDEX idx_youtube_upload_jobs_status ON youtube_upload_jobs(status);
CREATE INDEX idx_youtube_upload_jobs_created_at ON youtube_upload_jobs(created_at);
```

#### Migration SQL (downgrade)
```sql
-- Drop indexes
DROP INDEX IF EXISTS idx_youtube_upload_jobs_created_at;
DROP INDEX IF EXISTS idx_youtube_upload_jobs_status;
DROP INDEX IF EXISTS idx_youtube_upload_jobs_user_id;
DROP INDEX IF EXISTS idx_youtube_upload_jobs_episode_id;

-- Drop youtube_upload_jobs table
DROP TABLE IF EXISTS youtube_upload_jobs;
```

#### Migration Testing Checklist
- [ ] Migration created in correct directory
- [ ] `upgrade()` function complete and tested
- [ ] `downgrade()` function complete and tested
- [ ] Migration tested: `alembic upgrade head` (no errors)
- [ ] Rollback tested: `alembic downgrade -1` (successful)
- [ ] Database state verified after migration

---

### 2.2 Schema Documentation

#### Tables Modified/Created

**Table Name**: `youtube_upload_jobs`

**Action**: [x] New Table  [ ] Modified Existing

**Schema Definition**:
```sql
CREATE TABLE youtube_upload_jobs (
    id SERIAL PRIMARY KEY,
    episode_id INTEGER NOT NULL REFERENCES episodes(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    video_file_path TEXT,
    youtube_video_id VARCHAR(50),
    progress INTEGER DEFAULT 0,
    error_message TEXT,
    retry_count INTEGER DEFAULT 0,
    max_retries INTEGER DEFAULT 3,
    created_at TIMESTAMP DEFAULT NOW(),
    started_at TIMESTAMP,
    completed_at TIMESTAMP
);
```

**Fields**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| id | SERIAL | NO | AUTO | Primary key |
| episode_id | INTEGER | NO | - | Episode being uploaded |
| user_id | INTEGER | NO | - | User who owns the episode |
| status | VARCHAR(50) | NO | 'pending' | Job status: pending, processing, uploading, completed, failed, cancelled |
| video_file_path | TEXT | YES | NULL | Temporary video file path (deleted after upload) |
| youtube_video_id | VARCHAR(50) | YES | NULL | YouTube video ID after successful upload |
| progress | INTEGER | YES | 0 | Upload progress percentage (0-100) |
| error_message | TEXT | YES | NULL | Error details if job failed |
| retry_count | INTEGER | YES | 0 | Number of retry attempts made |
| max_retries | INTEGER | YES | 3 | Maximum allowed retries |
| created_at | TIMESTAMP | NO | NOW() | When job was created |
| started_at | TIMESTAMP | YES | NULL | When job processing started |
| completed_at | TIMESTAMP | YES | NULL | When job finished (success or failure) |

**Indexes**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| idx_youtube_upload_jobs_episode_id | episode_id | BTREE | Lookup jobs by episode |
| idx_youtube_upload_jobs_user_id | user_id | BTREE | Lookup jobs by user |
| idx_youtube_upload_jobs_status | status | BTREE | Query pending/failed jobs |
| idx_youtube_upload_jobs_created_at | created_at | BTREE | Sort by creation time |

**Foreign Keys**:
| Column | References | On Delete | On Update |
|--------|------------|-----------|-----------|
| episode_id | episodes(id) | CASCADE | CASCADE |
| user_id | users(id) | CASCADE | CASCADE |

**Constraints**:
| Constraint Name | Type | Definition |
|----------------|------|------------|
| chk_status | CHECK | status IN ('pending', 'processing', 'uploading', 'completed', 'failed', 'cancelled') |

---

### 2.3 docs/db_datamodel.md Update

**Sections to Update**:
- [x] Table count in header (add 1 new table: youtube_upload_jobs)
- [x] New table section (youtube_upload_jobs)
- [x] Indexes section (add 4 new indexes)
- [x] Foreign keys section (youtube_upload_jobs → episodes, users)

**Documentation Snippet**:
```markdown
### X.X youtube_upload_jobs

Tracks asynchronous YouTube video upload jobs with status, progress, and retry logic.

**Fields:**
- id (SERIAL, PRIMARY KEY)
- episode_id (INTEGER, NOT NULL) - Episode being uploaded
- user_id (INTEGER, NOT NULL) - User who owns the episode
- status (VARCHAR(50), NOT NULL, DEFAULT 'pending') - Job status
- video_file_path (TEXT, NULLABLE) - Temporary video file (deleted after upload)
- youtube_video_id (VARCHAR(50), NULLABLE) - YouTube video ID after success
- progress (INTEGER, DEFAULT 0) - Upload progress 0-100%
- error_message (TEXT, NULLABLE) - Error details if failed
- retry_count (INTEGER, DEFAULT 0) - Retry attempts made
- max_retries (INTEGER, DEFAULT 3) - Maximum retries allowed
- created_at (TIMESTAMP, DEFAULT NOW())
- started_at (TIMESTAMP, NULLABLE) - Processing start time
- completed_at (TIMESTAMP, NULLABLE) - Job completion time

**Indexes:**
- idx_youtube_upload_jobs_episode_id (episode_id)
- idx_youtube_upload_jobs_user_id (user_id)
- idx_youtube_upload_jobs_status (status)
- idx_youtube_upload_jobs_created_at (created_at)

**Foreign Keys:**
- episode_id → episodes.id (ON DELETE CASCADE)
- user_id → users.id (ON DELETE CASCADE)

**Status Flow:**
pending → processing → uploading → completed
                   ↓
                 failed (retry if retry_count < max_retries)
                   ↓
               cancelled (manual cancellation)
```

---

## 3. API Changes

### API Changes Required
- [x] **YES** - API endpoints will be added (complete sections below)

---

### 3.1 Endpoints Added/Modified

**Endpoint 1**: Publish Episode to YouTube

| Attribute | Value |
|-----------|-------|
| **Method** | POST |
| **Backend URL** | `/api/v1/episodes/{episode_id}/publish-youtube` |
| **Frontend URL** | `/api/v1/episodes/{episode_id}/publish-youtube` |
| **Authentication** | Required |
| **Authorization** | Episode owner + YouTube channel connected |

**Request Schema**:
No request body (POST with no body).

**Response Schema (Success - 202 Accepted)**:
```json
{
  "jobId": 123,
  "status": "pending",
  "message": "Video upload job created. Processing will begin shortly."
}
```

**Response Schema (Error)**:
```json
{
  "detail": "YouTube channel not connected. Please connect your channel first."
}
```

**Status Codes**:
- `202 Accepted` - Job created, processing in background
- `400 Bad Request` - YouTube channel not connected
- `401 Unauthorized` - Not authenticated
- `403 Forbidden` - Not episode owner
- `404 Not Found` - Episode not found
- `409 Conflict` - Episode already uploaded to YouTube

**Business Logic**:
1. Verify user owns episode
2. Verify user has connected YouTube channel
3. Verify episode not already uploaded (youtube_video_id is NULL)
4. Create youtube_upload_jobs record (status: 'pending')
5. Enqueue background task
6. Return 202 Accepted with job_id
7. Background worker will:
   - Generate video (FFmpeg)
   - Upload to YouTube (API v3)
   - Update episode.youtube_video_id
   - Update job status
   - Clean up temp video file

---

**Endpoint 2**: Get Upload Job Status

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/youtube/jobs/{job_id}` |
| **Frontend URL** | `/api/v1/youtube/jobs/{job_id}` |
| **Authentication** | Required |
| **Authorization** | Job owner |

**Request Schema**:
No request body (GET request).

**Response Schema (Success - 200 OK)**:
```json
{
  "jobId": 123,
  "episodeId": 456,
  "status": "uploading",
  "progress": 75,
  "youtubeVideoId": null,
  "errorMessage": null,
  "createdAt": "2025-11-09T14:00:00Z",
  "startedAt": "2025-11-09T14:00:30Z",
  "completedAt": null
}
```

**Status Codes**:
- `200 OK` - Job status returned
- `401 Unauthorized` - Not authenticated
- `403 Forbidden` - Not job owner
- `404 Not Found` - Job not found

---

**Endpoint 3**: Cancel Upload Job

| Attribute | Value |
|-----------|-------|
| **Method** | DELETE |
| **Backend URL** | `/api/v1/youtube/jobs/{job_id}` |
| **Frontend URL** | `/api/v1/youtube/jobs/{job_id}` |
| **Authentication** | Required |
| **Authorization** | Job owner |

**Request Schema**:
No request body (DELETE request).

**Response Schema (Success - 200 OK)**:
```json
{
  "message": "Upload job cancelled successfully"
}
```

**Status Codes**:
- `200 OK` - Job cancelled
- `400 Bad Request` - Job already completed/failed
- `401 Unauthorized` - Not authenticated
- `403 Forbidden` - Not job owner
- `404 Not Found` - Job not found

---

**Endpoint 4**: Unpublish Episode from YouTube

| Attribute | Value |
|-----------|-------|
| **Method** | DELETE |
| **Backend URL** | `/api/v1/episodes/{episode_id}/youtube` |
| **Frontend URL** | `/api/v1/episodes/{episode_id}/youtube` |
| **Authentication** | Required |
| **Authorization** | Episode owner |

**Request Schema**:
No request body (DELETE request).

**Response Schema (Success - 200 OK)**:
```json
{
  "message": "Video unpublished from YouTube successfully"
}
```

**Status Codes**:
- `200 OK` - Video deleted from YouTube
- `401 Unauthorized` - Not authenticated
- `403 Forbidden` - Not episode owner
- `404 Not Found` - Episode not found or not on YouTube

---

## 4. Seed Data / Configuration

### Seed Data Required
- [ ] **NO** - No seed data required (FFmpeg configuration via environment variables)

---

### 4.2 Environment Variables

**New Environment Variables**:

| Variable Name | Required | Default | Description |
|---------------|----------|---------|-------------|
| FFMPEG_PATH | No | /usr/bin/ffmpeg | Path to FFmpeg binary |
| VIDEO_TEMP_DIR | No | /tmp/podforger/videos | Temporary directory for video files |
| YOUTUBE_UPLOAD_CHUNK_SIZE | No | 10485760 | Upload chunk size (10MB) |
| YOUTUBE_MAX_VIDEO_SIZE_MB | No | 256 | Maximum video file size in MB |

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test File**: `backend/tests/unit/services/test_video_generation_service.py` (25+ tests)

**Test Cases**:
- `test_generate_video_with_audio_and_image_creates_mp4`
- `test_generate_video_validates_audio_file_exists`
- `test_generate_video_validates_image_file_exists`
- `test_generate_video_uses_correct_ffmpeg_command`
- `test_generate_video_calculates_duration_from_audio`
- `test_generate_video_creates_temp_file_in_correct_directory`
- `test_generate_video_handles_ffmpeg_errors`
- `test_generate_video_cleans_up_on_failure`

**Test File**: `backend/tests/unit/services/test_youtube_upload_service.py` (30+ tests)

**Test Cases**:
- `test_upload_video_to_youtube_with_valid_token`
- `test_upload_video_metadata_includes_title_description_tags`
- `test_upload_video_refreshes_expired_token_automatically`
- `test_upload_video_handles_youtube_api_errors`
- `test_upload_video_respects_quota_limits`
- `test_upload_video_implements_retry_logic`
- `test_upload_video_tracks_progress`
- `test_delete_video_from_youtube_by_video_id`

---

### 5.2 Integration Tests

**Test File**: `backend/tests/integration/test_youtube_upload_flow.py` (15+ tests)

**Test Cases**:
1. `test_publish_episode_creates_job_and_enqueues_task`
2. `test_publish_episode_without_youtube_channel_returns_400`
3. `test_publish_already_uploaded_episode_returns_409`
4. `test_background_worker_generates_video_and_uploads`
5. `test_job_status_updates_throughout_lifecycle`
6. `test_job_retries_on_transient_youtube_api_errors`
7. `test_job_fails_permanently_after_max_retries`
8. `test_temp_video_file_cleaned_up_after_success`
9. `test_temp_video_file_cleaned_up_after_failure`
10. `test_episode_youtube_video_id_updated_on_success`
11. `test_unpublish_deletes_video_from_youtube`
12. `test_cancel_job_stops_processing`
13. `test_youtube_quota_exceeded_handled_gracefully`
14. `test_concurrent_uploads_processed_sequentially`
15. `test_user_deleted_cancels_pending_upload_jobs`

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: Yes (all endpoints)
- [x] **Authorization Required**: Episode owner
- [x] **Input Validation**: Episode ID, job ID validated
- [x] **Output Sanitization**: YouTube video metadata sanitized

---

### 6.1 Input Validation

**Fields to Validate**:
| Field | Validation Rules |
|-------|------------------|
| episode_id | Must exist, user must own it |
| job_id | Must exist, user must own it |
| YouTube metadata | No script injection in title/description |

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: All queries use SQLAlchemy ORM
- [x] **Command Injection Prevention**: FFmpeg parameters sanitized (no shell=True)
- [x] **Path Traversal Prevention**: Video temp dir validated
- [x] **Secrets Management**: YouTube API credentials from environment
- [x] **Rate Limiting**: YouTube API quota monitoring
- [x] **File Cleanup**: Temporary video files deleted after upload

**FFmpeg Security**:
```python
# GOOD: Use subprocess with list (no shell injection)
subprocess.run([
    ffmpeg_path,
    "-loop", "1",
    "-i", image_path,  # Validated path
    "-i", audio_path,  # Validated path
    "-c:v", "libx264",
    "-c:a", "aac",
    "-shortest",
    output_path
], check=True)

# BAD: Shell=True allows command injection
# subprocess.run(f"ffmpeg -i {image_path} -i {audio_path} output.mp4", shell=True)
```

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Video generation time | < 30 seconds | For 30-minute episode |
| YouTube upload time | < 5 minutes | For 256MB video |
| Job queue latency | < 5 seconds | Time to start processing |
| API response time (job status) | < 100ms | Database query |

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create/Modify**:
- `backend/app/models/youtube_upload_job.py` - YouTubeUploadJob model
- `backend/app/services/video_generation_service.py` - FFmpeg video generation
- `backend/app/services/youtube_upload_service.py` - YouTube API upload
- `backend/app/tasks/youtube_upload_task.py` - Background job worker
- `backend/app/api/v1/youtube.py` - Add job endpoints (modify existing)
- `backend/app/api/v1/episodes.py` - Add publish endpoint (modify existing)

**Key Services**:

#### VideoGenerationService
```python
class VideoGenerationService:
    """Generate MP4 videos from audio + image using FFmpeg"""

    async def generate_video(
        self,
        audio_path: str,
        image_path: str,
        output_path: str
    ) -> str:
        """
        Generate MP4 video from audio and static image.

        Uses FFmpeg command:
        ffmpeg -loop 1 -i cover.jpg -i episode.mp3 \\
               -c:v libx264 -tune stillimage \\
               -c:a aac -b:a 192k \\
               -pix_fmt yuv420p -shortest output.mp4

        Args:
            audio_path: Path to audio file (MP3)
            image_path: Path to cover image (JPEG/PNG)
            output_path: Path for output video (MP4)

        Returns:
            Path to generated video file

        Raises:
            FileNotFoundError: If audio or image not found
            subprocess.CalledProcessError: If FFmpeg fails
        """
        # Implementation
```

#### YouTubeUploadService
```python
class YouTubeUploadService:
    """Upload videos to YouTube Data API v3"""

    async def upload_video(
        self,
        video_path: str,
        title: str,
        description: str,
        tags: List[str],
        access_token: str,
        progress_callback: Optional[Callable] = None
    ) -> str:
        """
        Upload video to YouTube with resumable upload.

        Args:
            video_path: Path to video file
            title: Video title
            description: Video description
            tags: Video tags
            access_token: Valid YouTube access token
            progress_callback: Optional callback for upload progress

        Returns:
            YouTube video ID

        Raises:
            HTTPException: If upload fails
        """
        # Implementation using googleapiclient
```

---

## 9. Rollback Plan

### Rollback Steps

**Step 1: Revert Code**
```bash
git revert <commit-sha>
git push origin main
```

**Step 2: Rollback Database Migration**
```bash
cd backend
alembic downgrade -1
```

**Step 3: Cancel Pending Jobs**
```sql
UPDATE youtube_upload_jobs
SET status = 'cancelled', error_message = 'Feature rollback'
WHERE status IN ('pending', 'processing');
```

**Step 4: Clean Up Temp Files**
```bash
rm -rf /tmp/podforger/videos/*
```

---

## 10. Acceptance Criteria

All criteria must be met for Part 2 to be considered complete:

### Functional Criteria
- [ ] User can publish episode to YouTube (POST /episodes/{id}/publish-youtube)
- [ ] Video generated from audio + cover art using FFmpeg
- [ ] Video uploaded to YouTube successfully
- [ ] Job status tracked (pending → processing → uploading → completed)
- [ ] User can check job status (GET /youtube/jobs/{id})
- [ ] User can cancel pending job (DELETE /youtube/jobs/{id})
- [ ] User can unpublish video (DELETE /episodes/{id}/youtube)
- [ ] Temp video files cleaned up after upload
- [ ] Retry logic works (3 retries with exponential backoff)

### Technical Criteria
- [ ] youtube_upload_jobs table created
- [ ] All 4 endpoints working (publish, job status, cancel, unpublish)
- [ ] Background task queue processing jobs
- [ ] FFmpeg video generation functional
- [ ] YouTube API upload functional
- [ ] 85%+ test coverage

### Security Criteria
- [ ] FFmpeg command injection prevented
- [ ] Path traversal prevented
- [ ] YouTube API quota monitored
- [ ] Only episode owner can publish

---

## 11. Definition of Done

All items must be checked:

### Code Quality ✅
- [ ] TDD followed
- [ ] All tests pass (100%)
- [ ] Test coverage ≥ 85%
- [ ] No linting errors
- [ ] No type errors
- [ ] No security vulnerabilities

### Documentation ✅
- [ ] Design document complete
- [ ] API changes in docs/api-design.md
- [ ] DB changes in docs/db_datamodel.md
- [ ] Docstrings for all functions

### Database ✅
- [ ] Migration created and tested
- [ ] Migration rollback tested
- [ ] docs/db_datamodel.md updated

### Code Review ✅
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED

---

**Document End**
