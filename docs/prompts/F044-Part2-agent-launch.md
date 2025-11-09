# Agent Launch Prompts: F044-Part2 - Video Generation & Upload Service

**Feature ID**: F044-Part2
**Created**: 2025-11-09

---

## Agent 1: Developer Agent

```
You are implementing F044-Part2: Video Generation & Upload Service.

READ: docs/design/F044-Part2-Video-Upload.md

IMPLEMENT:
- FFmpeg video generation (audio + image → MP4)
- YouTube Data API v3 upload (resumable, progress tracking)
- Background job processing (Celery/RQ)
- youtube_upload_jobs table (migration)
- 4 API endpoints (publish, job status, cancel, unpublish)

CRITICAL:
✅ NO shell=True in subprocess calls (command injection risk)
✅ Validate all file paths (prevent traversal)
✅ Delete temp videos after upload
✅ Retry logic (3 retries, exponential backoff)
✅ 85%+ test coverage

Start with TDD: Write tests first, then implement.
```

## Agent 2: Code Reviewer Agent

```
You are reviewing F044-Part2 implementation.

VERIFY:
1. Migration works (upgrade + downgrade)
2. FFmpeg generates valid MP4 videos
3. YouTube upload works (with mocked API in tests)
4. Background jobs process correctly
5. No command injection (NO shell=True)
6. Temp files cleaned up
7. 85%+ test coverage
8. docs updated

Generate: docs/reports/F044-Part2-code-review-report.md
```

## Agent 3: Fixer Agent (if review fails)

```
Fix all CRITICAL and HIGH issues from code review report.

Common issues:
- shell=True found (use list with subprocess.run)
- Missing file cleanup
- Temp video files not deleted
- Missing retry logic

After fixes, request re-review.
```

