# Code Review Prompt: F044-Part2 - Video Generation & Upload Service

**Feature ID**: F044-Part2
**Design Document**: `docs/design/F044-Part2-Video-Upload.md`
**Implementation Report**: `docs/reports/F044-Part2-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-09

---

## Mission

Review video generation and YouTube upload implementation.

## Review Stages

### Stage 1: Database Changes ⚠️ CRITICAL
- Migration creates youtube_upload_jobs table (13 columns, 4 indexes)
- Status CHECK constraint: pending, processing, uploading, completed, failed, cancelled
- CASCADE delete on episode_id and user_id
- docs/db_datamodel.md updated

### Stage 2: API Alignment ⚠️ CRITICAL
- 4 endpoints exist:
  * POST /api/v1/episodes/{id}/publish-youtube
  * GET /api/v1/youtube/jobs/{id}
  * DELETE /api/v1/youtube/jobs/{id}
  * DELETE /api/v1/episodes/{id}/youtube
- docs/api-design.md updated with all endpoints

### Stage 3: TDD Compliance ⚠️ CRITICAL
- 25+ unit tests for VideoGenerationService
- 30+ unit tests for YouTubeUploadService
- 15+ integration tests for upload flow
- Coverage ≥ 85%

### Stage 4: Security ⚠️ HIGH
- FFmpeg: NO shell=True (command injection prevention)
- Path validation: Prevent directory traversal
- File cleanup: Temp videos deleted
- bandit scan clean

### Stage 5: Code Quality 📊 MEDIUM
- Linting clean (ruff, mypy)
- Docstrings present
- Background tasks properly implemented

### Stage 6: Performance 📊 MEDIUM
- Video generation < 30 seconds
- YouTube upload < 5 minutes
- Job queue latency < 5 seconds

## Critical Verification Commands

```bash
# Migration
alembic upgrade head && alembic downgrade -1 && alembic upgrade head

# Tests
pytest -v
pytest --cov=backend/app --cov-report=term-missing

# Security
bandit -r backend/app/ -ll
rg "shell=True" backend/app/  # Should return NOTHING

# FFmpeg test
python -c "from app.services.video_generation_service import VideoGenerationService; print('OK')"
```

## Pass/Fail Criteria

✅ PASS: Zero CRITICAL + Zero HIGH issues
❌ FAIL: Any CRITICAL or unresolved HIGH issues

Generate report: `docs/reports/F044-Part2-code-review-report.md`

