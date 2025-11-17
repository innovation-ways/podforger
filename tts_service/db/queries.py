"""
Database query definitions for TTS service.

Contains all SQL queries used by the TTS service, organized by functionality.
"""

# Segment polling query with FOR UPDATE SKIP LOCKED
POLL_PENDING_SEGMENT = """
SELECT
    es.segment_id,
    es.episode_id,
    e.podcast_id,
    e.episode_number,
    es.segment_type,
    es.script_text,
    es.segment_order,
    es.participating_casters,
    es.status,
    es.created_date
FROM episode_segments es
JOIN episodes e ON es.episode_id = e.episode_id
WHERE es.status = 'pending'
ORDER BY es.created_date ASC
LIMIT 1
FOR UPDATE SKIP LOCKED
"""

# Update segment status to 'generating'
UPDATE_SEGMENT_STATUS_GENERATING = """
UPDATE episode_segments
SET
    status = 'generating'
WHERE segment_id = $1
"""

# Update segment progress (no-op since progress columns don't exist yet)
# Note: Accepts 3 arguments (segment_id, stage, percent) but does nothing
UPDATE_SEGMENT_PROGRESS = """
SELECT 1 WHERE $1::int IS NOT NULL AND $2::text IS NOT NULL AND $3::int IS NOT NULL
"""

# Update segment to completed
UPDATE_SEGMENT_COMPLETED = """
UPDATE episode_segments
SET
    status = 'completed',
    audio_file_path = $2,
    audio_duration_seconds = $3
WHERE segment_id = $1
"""

# Increment retry and reset to pending (no retry_count column yet)
INCREMENT_SEGMENT_RETRY = """
UPDATE episode_segments
SET
    status = 'pending',
    error_message = $2
WHERE segment_id = $1
"""

# Mark segment as failed after max retries
MARK_SEGMENT_FAILED = """
UPDATE episode_segments
SET
    status = 'failed',
    error_message = $2
WHERE segment_id = $1
"""

# Get all segments for episode
GET_EPISODE_SEGMENTS = """
SELECT
    es.segment_id,
    es.segment_type,
    es.segment_order,
    es.status,
    es.audio_file_path,
    es.audio_duration_seconds,
    e.podcast_id
FROM episode_segments es
JOIN episodes e ON es.episode_id = e.episode_id
WHERE es.episode_id = $1
ORDER BY es.segment_order ASC
"""

# Check if all episode segments are completed
CHECK_EPISODE_COMPLETION = """
SELECT
    COUNT(*) as total_segments,
    SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed_segments
FROM episode_segments
WHERE episode_id = $1
"""

# Update episode with final audio
UPDATE_EPISODE_COMPLETED = """
UPDATE episodes
SET
    status = 'completed',
    audio_file_path = $2,
    audio_duration_seconds = $3,
    completed_date = NOW()
WHERE episode_id = $1
"""

# Get caster information
GET_CASTERS_FOR_SEGMENT = """
SELECT
    c.caster_id,
    c.caster_name,
    c.voice_filename,
    c.voice_provider
FROM casters c
WHERE c.caster_id = ANY($1::int[])
ORDER BY c.caster_id
"""

# Get episode information
GET_EPISODE_INFO = """
SELECT
    e.episode_id,
    e.podcast_id,
    e.title,
    e.status,
    p.title as podcast_title
FROM episodes e
JOIN podcasts p ON e.podcast_id = p.podcast_id
WHERE e.episode_id = $1
"""

# Get episode metadata for filename generation
GET_EPISODE_METADATA = """
SELECT
    e.podcast_id,
    e.episode_number,
    p.title as podcast_title
FROM episodes e
INNER JOIN podcasts p ON p.podcast_id = e.podcast_id
WHERE e.episode_id = $1
"""
