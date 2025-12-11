-- Create restricted database user for TTS service
-- This user has minimal permissions for production security
--
-- Usage:
--   psql -h localhost -U postgres -d podforger -f create_tts_db_user.sql
--
-- Environment variables required:
--   TTS_DB_PASSWORD - Password for tts_service_user

-- Create user if not exists
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_user WHERE usename = 'tts_service_user') THEN
        CREATE USER tts_service_user WITH PASSWORD :'TTS_DB_PASSWORD';
    END IF;
END
$$;

-- Grant CONNECT privilege on database
GRANT CONNECT ON DATABASE podforger TO tts_service_user;

-- Grant USAGE on schema
GRANT USAGE ON SCHEMA public TO tts_service_user;

-- Grant SELECT, INSERT, UPDATE on episode_segments table
-- NO DELETE permission for safety
GRANT SELECT, INSERT, UPDATE ON episode_segments TO tts_service_user;

-- Grant SELECT on episodes table (read-only for status updates)
GRANT SELECT, UPDATE ON episodes TO tts_service_user;

-- Grant SELECT on casters table (read-only for voice file paths)
GRANT SELECT ON casters TO tts_service_user;

-- Grant SELECT on podcasts table (read-only for podcast metadata)
GRANT SELECT ON podcasts TO tts_service_user;

-- Grant USAGE on sequences (for auto-increment IDs)
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO tts_service_user;

-- Revoke all other permissions
REVOKE ALL ON SCHEMA public FROM tts_service_user;
GRANT USAGE ON SCHEMA public TO tts_service_user;

-- Set default privileges for future tables
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO tts_service_user;

-- Logging
\echo 'TTS service database user created successfully'
\echo 'User: tts_service_user'
\echo 'Permissions: SELECT/INSERT/UPDATE on episode_segments, SELECT on episodes/casters/podcasts'
\echo 'NOTE: No DELETE or DROP permissions granted'
