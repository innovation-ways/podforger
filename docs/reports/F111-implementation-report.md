# F111 - TTS Parallelization Implementation Report

## Overview

F111 implements parallel TTS (Text-to-Speech) processing for PodForger, enabling concurrent audio generation for multiple episode segments. This significantly reduces total episode generation time by processing segments simultaneously rather than sequentially.

## Implementation Summary

| Component | Status | Coverage |
|-----------|--------|----------|
| Database Migration | Complete | N/A |
| EpisodeSubSegment Model | Complete | 100% |
| ParallelTTSService | Complete | 92.35% |
| SubSegmentService | Complete | 92.41% |
| Unit Tests | 53 passing | 93.42% |

## Architecture

### Key Components

1. **ParallelTTSService** (`backend/app/services/parallel_tts_service.py`)
   - Enables concurrent TTS job submission using `asyncio.gather()`
   - Supports optional concurrency limiting via semaphore
   - Parallel job polling until all reach terminal state
   - Feature flag control for gradual rollout
   - Progress callbacks for UI feedback

2. **SubSegmentService** (`backend/app/services/sub_segment_service.py`)
   - Splits news segments into sub-segments (intro, articles, transitions, outro)
   - FFmpeg-based audio concatenation preserving segment order
   - Script parsing with section markers
   - Sub-segment status tracking

3. **EpisodeSubSegment Model** (`backend/app/models/episode_sub_segment.py`)
   - Supports types: `news_intro`, `article`, `article_transition`, `news_outro`
   - Status tracking: `pending`, `audio_generating`, `audio_generated`, `failed`
   - State transition methods: `mark_as_generating()`, `mark_as_completed()`, `mark_as_failed()`
   - Relationships to EpisodeSegment, RSSArticle, and TTSJob

### Database Schema

```sql
-- New table: episode_sub_segments
CREATE TABLE episode_sub_segments (
    sub_segment_id SERIAL PRIMARY KEY,
    segment_id INTEGER REFERENCES episode_segments(segment_id) ON DELETE CASCADE,
    article_id INTEGER REFERENCES rss_articles(article_id),
    sub_segment_order INTEGER NOT NULL,
    sub_segment_type VARCHAR(30) NOT NULL,
    script_text TEXT NOT NULL,
    audio_file_path VARCHAR(512),
    audio_duration_seconds NUMERIC(10,3),
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(segment_id, sub_segment_order)
);

-- Added to tts_jobs table
ALTER TABLE tts_jobs ADD COLUMN sub_segment_id INTEGER
    REFERENCES episode_sub_segments(sub_segment_id) ON DELETE SET NULL;
```

### Configuration

Configuration stored in `podforger_config` table with module `parallel_tts`:

| Key | Default | Description |
|-----|---------|-------------|
| `enabled` | `true` | Feature flag to enable/disable parallel processing |
| `max_concurrent_jobs` | `5` | Maximum concurrent TTS job submissions (0 = unlimited) |
| `poll_interval_seconds` | `2` | Seconds between poll iterations |
| `job_timeout_seconds` | `3600` | Maximum time to wait for all jobs |

## Key Features

### Parallel Job Submission
```python
# Submit all segment TTS jobs simultaneously
job_map = await service.submit_all_jobs(segments)
```

### Concurrency Limiting
```python
# Semaphore-based limiting when max_concurrent_jobs > 0
service = ParallelTTSService(db, max_concurrent_jobs=5)
```

### Parallel Polling
```python
# Poll all jobs concurrently until completion
results = await service.poll_jobs_until_complete(job_ids, timeout_seconds=3600)
```

### Sub-Segment Processing
```python
# Split news segment into sub-segments
sub_segments = await sub_segment_service.create_sub_segments_for_news_segment(segment)

# Concatenate audio files preserving order
output_path = await sub_segment_service.concatenate_sub_segment_audio(sub_segments, output_path)
```

## Error Handling

1. **TTSJobFailedError**: Raised when any TTS job fails after max retries
2. **TTSJobTimeoutError**: Raised when polling exceeds timeout
3. **Partial Failure Detection**: Identifies failed jobs while continuing to poll others
4. **Graceful Degradation**: Feature flag allows fallback to sequential processing

## Files Modified/Created

### New Files
- `backend/app/models/episode_sub_segment.py` - Sub-segment model
- `backend/app/services/parallel_tts_service.py` - Parallel TTS service
- `backend/app/services/sub_segment_service.py` - Sub-segment service
- `backend/alembic/versions/2026_01_20_1000_f111_parallel_tts.py` - Migration
- `backend/database/seed/023_f111_parallel_tts_config.sql` - Configuration seed
- `backend/tests/unit/services/test_parallel_tts_service.py` - Unit tests
- `backend/tests/unit/services/test_sub_segment_service.py` - Unit tests
- `backend/tests/unit/models/test_episode_sub_segment.py` - Model tests
- `backend/tests/integration/services/test_parallel_tts_integration.py` - Integration tests

### Modified Files
- `backend/app/models/__init__.py` - Export EpisodeSubSegment
- `backend/app/models/tts_job.py` - Added sub_segment_id relationship
- `backend/app/models/episode.py` - Added sub_segments relationship to EpisodeSegment
- `docs/db_datamodel.md` - Updated schema documentation

## Test Results

```
53 tests passed in 3.02s

Coverage:
- app/models/episode_sub_segment.py: 100%
- app/services/parallel_tts_service.py: 92.35%
- app/services/sub_segment_service.py: 92.41%
- TOTAL: 93.42%
```

## Bug Fix

During TDD testing, discovered and fixed a bug where `job_id=0` was treated as falsy:
```python
# Before (bug)
if job_id and job_id in job_id_to_result:

# After (fix)
if job_id is not None and job_id in job_id_to_result:
```

## Performance Expectations

With parallel processing enabled:
- **N segments** processed in approximately **max(segment_duration)** time instead of **sum(segment_durations)**
- Expected improvement: 3-5x faster episode generation for typical 5-10 segment episodes
- Configurable concurrency limit prevents TTS worker overload

## Deployment Notes

1. Run migration: `alembic upgrade head`
2. Apply seed data: `psql -f database/seed/023_f111_parallel_tts_config.sql`
3. Feature flag defaults to enabled - can be disabled via config table if issues arise

## Future Enhancements

1. Per-worker concurrency configuration
2. Priority queue for urgent episodes
3. Real-time progress WebSocket notifications
4. Automatic retry with exponential backoff
