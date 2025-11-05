# DD-12 Code Review Prompt: Episode Management API

## Role & Context

**Elite Code Review Agent** reviewing **Episode Management API** for PodForger. Ensure episode listing with filtering, episode detail views, async generation triggering, status polling, retry logic, and audio download URLs.

## Required Reading

1. `docs/design/DD-12-Episode-Management-API.md`
2. `docs/db_datamodel.md` - episodes, episode_segments, episode_topics, episode_articles tables
3. `docs/prompts/DD-12-Implementation-Prompt.md`

## Review Checklist

### 1. Episode Listing Service (1.5 hours)

**Episode Service** (`backend/services/episode_service.py`):
- [ ] list_episodes(podcast_id, status_filter, created_after, created_before, page, per_page)
- [ ] Returns paginated list with filtering
- [ ] Enforces podcast ownership (user must have access)

**Filtering**:
- [ ] By status (pending, generating_content, completed, failed, etc.)
- [ ] By date range (created_after, created_before)
- [ ] By podcast_id

**Pagination**:
- [ ] Default page=1, per_page=20
- [ ] Max per_page=100
- [ ] Returns {items: [], total: N, page: 1, per_page: 20}

**Sorting**:
- [ ] Default: created_date DESC (newest first)

**Tests**:
- [ ] test_list_episodes_pagination()
- [ ] test_filter_by_status()
- [ ] test_filter_by_date_range()
- [ ] test_sorting_newest_first()
- [ ] test_ownership_enforcement()

### 2. Episode Detail View (1.5 hours)

**Episode Detail** (`backend/services/episode_detail_service.py`):
- [ ] get_episode_details(episode_id, user_id)
- [ ] Returns episode with:
  - Episode metadata (title, status, target_date, etc.)
  - Segments list (ordered by segment_order)
  - Topics list (with article counts)
  - Articles list (ordered by selection_order)
  - Audio file info (if available)

**Relationships Loaded**:
- [ ] Segments: SELECT * FROM episode_segments WHERE episode_id=X ORDER BY segment_order
- [ ] Topics: SELECT topics.* FROM episode_topics JOIN topics WHERE episode_id=X
- [ ] Articles: SELECT articles.* FROM episode_articles JOIN rss_articles WHERE episode_id=X ORDER BY selection_order

**Ownership Validation**:
- [ ] User must have access to podcast (via user_podcasts)
- [ ] 403 if user not a collaborator

**Tests**:
- [ ] test_get_episode_details_with_segments()
- [ ] test_get_episode_details_with_topics()
- [ ] test_get_episode_details_with_articles()
- [ ] test_ownership_validation()
- [ ] test_episode_not_found_404()

### 3. Episode Creation (1 hour)

**Create Episode**:
- [ ] create_episode(podcast_id, user_id, target_date)
- [ ] Creates episode with status='pending'
- [ ] Validates podcast ownership
- [ ] Returns created episode

**Validation**:
- [ ] podcast_id exists and is active
- [ ] User has owner/editor role for podcast
- [ ] target_date is future date (optional)

**Tests**:
- [ ] test_create_episode_as_owner()
- [ ] test_create_episode_as_editor()
- [ ] test_create_episode_as_viewer_fails()
- [ ] test_create_episode_invalid_podcast_fails()

### 4. Async Episode Generation (2 hours)

**Generation Trigger**:
- [ ] POST /episodes/{id}/generate - trigger async generation
- [ ] Validates episode status (must be 'pending')
- [ ] Enqueues episode_generation task
- [ ] Updates status to 'generating_content'
- [ ] Returns 202 Accepted with status URL

**Task Integration**:
- [ ] Uses task queue from DD-03
- [ ] Task payload: {"episode_id": 123}
- [ ] Task handler: episode_generation_handler

**State Validation**:
- [ ] Can't trigger if already in progress
- [ ] Can trigger retry if status='failed'

**Tests**:
- [ ] test_trigger_generation_success()
- [ ] test_trigger_generation_already_running_fails()
- [ ] test_generation_task_enqueued()
- [ ] test_status_updated_to_generating_content()

### 5. Status Polling (1 hour)

**Status Endpoint**:
- [ ] GET /episodes/{id}/status
- [ ] Returns current status, progress, error_message
- [ ] Progress calculation: completed_segments / total_segments

**Progress Tracking**:
- [ ] Segments with status='completed' / Total segments
- [ ] Example: 5/10 segments = 50% progress

**Response Format**:
```json
{
  "episode_id": 123,
  "status": "generating_audio",
  "progress": 0.5,
  "segments_completed": 5,
  "segments_total": 10,
  "error_message": null,
  "updated_at": "2025-10-25T10:30:00Z"
}
```

**Tests**:
- [ ] test_status_endpoint_returns_current_state()
- [ ] test_progress_calculation()
- [ ] test_error_message_in_failed_status()

### 6. Episode Retry Logic (1 hour)

**Retry Endpoint**:
- [ ] POST /episodes/{id}/retry
- [ ] Validates episode status='failed'
- [ ] Resets status to 'pending'
- [ ] Clears error_message
- [ ] Re-enqueues episode_generation task

**Retry Behavior**:
- [ ] Preserves original episode configuration
- [ ] Clears previous failure state
- [ ] Allows manual retry after investigation

**Tests**:
- [ ] test_retry_failed_episode()
- [ ] test_retry_non_failed_episode_fails()
- [ ] test_retry_resets_error_message()
- [ ] test_retry_reenqueues_task()

### 7. Episode Deletion (1 hour)

**Delete Endpoint**:
- [ ] DELETE /episodes/{id}
- [ ] Soft delete (is_active=false)
- [ ] Validates ownership (owner only)
- [ ] Can only delete if not currently generating

**Cascade Behavior**:
- [ ] Segments marked inactive (CASCADE handled by FK)
- [ ] Topics association removed (CASCADE)
- [ ] Articles association removed (CASCADE)
- [ ] Audio files remain in S3 (for audit)

**Tests**:
- [ ] test_delete_episode_as_owner()
- [ ] test_delete_episode_as_editor_fails()
- [ ] test_delete_episode_cascade_segments()
- [ ] test_delete_running_episode_fails()

### 8. Audio Download URLs (1.5 hours)

**Audio File Service** (`backend/services/audio_file_service.py`):
- [ ] generate_download_url(episode_id, user_id)
- [ ] Validates ownership
- [ ] Retrieves audio_file_path from episode_audio_files
- [ ] Generates presigned S3 URL (24-hour expiration)
- [ ] Returns download URL

**S3 Presigned URL**:
- [ ] Uses boto3 generate_presigned_url
- [ ] Expiration: 86400 seconds (24 hours)
- [ ] Method: GET
- [ ] Content-Disposition: attachment; filename="episode_123.wav"

**Audio Endpoint**:
- [ ] GET /episodes/{id}/audio/download

**Tests**:
- [ ] test_generate_download_url()
- [ ] test_presigned_url_expiration()
- [ ] test_ownership_validation()
- [ ] test_no_audio_file_returns_404()

### 9. Episode API Endpoints (1 hour)

**Complete Endpoint List**:
- [ ] GET /episodes - list episodes (podcast filter required)
- [ ] GET /episodes/{id} - episode details
- [ ] POST /episodes - create episode
- [ ] DELETE /episodes/{id} - soft delete (owner only)
- [ ] POST /episodes/{id}/generate - trigger async generation
- [ ] GET /episodes/{id}/status - get current status and progress
- [ ] POST /episodes/{id}/retry - retry failed episode
- [ ] GET /episodes/{id}/audio/download - presigned S3 download URL

**Authorization**:
- [ ] All endpoints require authentication
- [ ] Operations enforce podcast ownership via user_podcasts
- [ ] Owner/editor can create, trigger, retry
- [ ] Only owner can delete

**Request/Response Schemas**:
- [ ] EpisodeCreate: podcast_id, target_date (optional)
- [ ] EpisodeListResponse: {items: [], total, page, per_page}
- [ ] EpisodeDetailResponse: episode + segments + topics + articles
- [ ] EpisodeStatusResponse: status, progress, segments_completed, segments_total, error_message

**Tests**:
- [ ] test_list_episodes_endpoint()
- [ ] test_get_episode_details_endpoint()
- [ ] test_create_episode_endpoint()
- [ ] test_delete_episode_endpoint()
- [ ] test_generate_episode_endpoint()
- [ ] test_status_endpoint()
- [ ] test_retry_endpoint()
- [ ] test_download_audio_endpoint()

### 10. Error Handling (1 hour)

**Error Scenarios**:
- [ ] Episode not found → 404
- [ ] User not authorized → 403
- [ ] Episode already generating → 409 Conflict
- [ ] Retry non-failed episode → 400 Bad Request
- [ ] Delete running episode → 409 Conflict
- [ ] Audio not ready → 404
- [ ] Invalid filters → 400

**Error Response Format**:
```json
{
  "detail": "Episode is currently generating audio",
  "error_code": "EPISODE_IN_PROGRESS"
}
```

**Tests**:
- [ ] test_error_responses_comprehensive()

### 11. Observability (30 minutes)

**Logging**:
- [ ] Episode created: episode_id, podcast_id, user_id
- [ ] Episode generation triggered: episode_id, user_id
- [ ] Episode status updated: episode_id, old_status, new_status
- [ ] Episode deleted: episode_id, user_id
- [ ] Audio download: episode_id, user_id

**Metrics**:
- [ ] episodes_total{podcast, status}
- [ ] episode_generation_triggered_total{podcast}
- [ ] episode_generation_duration_seconds{podcast} (histogram)
- [ ] episode_downloads_total{podcast}
- [ ] episode_failures_total{podcast, error_type}

### 12. Test Coverage (1 hour)

**Test Files**:
- [ ] tests/unit/test_episode_service.py - 12 tests
- [ ] tests/unit/test_episode_detail_service.py - 8 tests
- [ ] tests/unit/test_audio_file_service.py - 6 tests
- [ ] tests/integration/test_episode_api.py - 16 tests

**Coverage**: ≥80%

## Review Process

```bash
pytest tests/unit/test_episode_service.py -v
pytest tests/unit/test_audio_file_service.py -v
pytest tests/integration/test_episode_api.py -v
pytest --cov=backend/services/episode --cov-report=term-missing

# Functional test
# 1. Create episode for podcast
# 2. List episodes → see created episode
# 3. Trigger generation → status='generating_content'
# 4. Poll status → see progress updates
# 5. Generation completes → status='completed'
# 6. Get episode details → see segments, topics, articles
# 7. Download audio → get presigned URL, verify downloadable
# 8. Delete episode → soft deleted
```

## Success Criteria

1. ✅ Episode listing with filtering and pagination
2. ✅ Episode detail view with relationships
3. ✅ Async generation triggering functional
4. ✅ Status polling with progress tracking
5. ✅ Retry logic for failed episodes
6. ✅ Audio download URLs (presigned S3)
7. ✅ Ownership validation on all operations
8. ✅ Test coverage ≥80%

**Time**: 5-6 hours
