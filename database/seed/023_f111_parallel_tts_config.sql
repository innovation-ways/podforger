-- F111: Parallel TTS Configuration
-- Seeds configuration for parallel TTS processing feature
--
-- Author: F111 Implementation
-- Date: 2026-01-20
-- Feature: TTS Parallelization
--
-- Configuration Options:
-- - parallel_tts.enabled: Enable/disable parallel TTS processing (default: false)
-- - parallel_tts.max_concurrent_jobs: Maximum concurrent TTS jobs (0 = unlimited)
-- - parallel_tts.poll_interval_seconds: Polling interval for job completion
-- - parallel_tts.job_timeout_seconds: Maximum time for all jobs to complete
-- - parallel_tts.sub_segment_enabled: Enable sub-segment splitting for news

-- Insert parallel TTS configuration (idempotent)
INSERT INTO podforger_config (module, config_key, config_value, description, created_at, updated_at)
VALUES
    -- Feature flag to enable/disable parallel TTS processing
    (
        'parallel_tts',
        'enabled',
        'false',
        'F111: Enable parallel TTS processing for faster episode generation. Set to true to enable.',
        NOW(),
        NOW()
    ),
    -- Maximum concurrent TTS jobs (0 = no limit, uses asyncio.gather without semaphore)
    (
        'parallel_tts',
        'max_concurrent_jobs',
        '5',
        'F111: Maximum number of concurrent TTS jobs. 0 = unlimited. Default: 5 to balance load.',
        NOW(),
        NOW()
    ),
    -- Polling interval for checking job completion
    (
        'parallel_tts',
        'poll_interval_seconds',
        '2',
        'F111: Seconds between polling for TTS job completion. Lower = more responsive, higher = less DB load.',
        NOW(),
        NOW()
    ),
    -- Total timeout for all jobs in a batch
    (
        'parallel_tts',
        'job_timeout_seconds',
        '3600',
        'F111: Maximum seconds to wait for all TTS jobs to complete. Default: 1 hour.',
        NOW(),
        NOW()
    ),
    -- Enable sub-segment splitting for news segments
    (
        'parallel_tts',
        'sub_segment_enabled',
        'false',
        'F111: Enable sub-segment splitting for news segments (article-level parallelization).',
        NOW(),
        NOW()
    )
ON CONFLICT (module, config_key)
DO UPDATE SET
    config_value = EXCLUDED.config_value,
    description = EXCLUDED.description,
    updated_at = NOW();

-- Verify insertion
DO $$
DECLARE
    config_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO config_count
    FROM podforger_config
    WHERE module = 'parallel_tts';

    IF config_count < 5 THEN
        RAISE EXCEPTION 'F111 parallel TTS config insertion failed: expected 5, got %', config_count;
    END IF;

    RAISE NOTICE 'F111: Successfully seeded % parallel TTS configuration entries', config_count;
END $$;
