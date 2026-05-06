-- Manual migration script for tts_jobs table (DD-16)
-- Run this if alembic upgrade is not available

BEGIN;

-- Create tts_jobs table
CREATE TABLE IF NOT EXISTS tts_jobs (
    job_id SERIAL PRIMARY KEY,
    segment_id INTEGER NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    script_text TEXT NOT NULL,
    voice_files JSONB NOT NULL,
    num_speakers INTEGER NOT NULL DEFAULT 1,
    language_code VARCHAR(10) NOT NULL DEFAULT 'en',
    audio_file_path TEXT,
    audio_duration_seconds DOUBLE PRECISION,
    audio_file_size_bytes BIGINT,
    error_message TEXT,
    error_details JSONB,
    retry_count INTEGER NOT NULL DEFAULT 0,
    max_retries INTEGER NOT NULL DEFAULT 3,
    submitted_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    processing_time_seconds DOUBLE PRECISION,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_tts_jobs_segment_id
        FOREIGN KEY (segment_id)
        REFERENCES episode_segments(segment_id)
        ON DELETE CASCADE,

    CONSTRAINT tts_jobs_status_check
        CHECK (status IN ('pending', 'processing', 'completed', 'failed')),

    CONSTRAINT tts_jobs_num_speakers_check
        CHECK (num_speakers >= 1 AND num_speakers <= 4),

    CONSTRAINT tts_jobs_retry_count_check
        CHECK (retry_count >= 0),

    CONSTRAINT tts_jobs_max_retries_check
        CHECK (max_retries >= 0)
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_tts_jobs_status ON tts_jobs(status);
CREATE INDEX IF NOT EXISTS idx_tts_jobs_segment_id ON tts_jobs(segment_id);
CREATE INDEX IF NOT EXISTS idx_tts_jobs_submitted_at ON tts_jobs(submitted_at);

-- Create trigger for updated_at auto-update (if update_updated_at_column function exists)
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_proc WHERE proname = 'update_updated_at_column') THEN
        DROP TRIGGER IF EXISTS update_tts_jobs_updated_at ON tts_jobs;
        CREATE TRIGGER update_tts_jobs_updated_at
            BEFORE UPDATE ON tts_jobs
            FOR EACH ROW
            EXECUTE FUNCTION update_updated_at_column();
    END IF;
END$$;

-- Update alembic version
INSERT INTO alembic_version (version_num)
VALUES ('016_add_tts_jobs_table')
ON CONFLICT DO NOTHING;

COMMIT;

SELECT 'tts_jobs table created successfully!' AS status;
