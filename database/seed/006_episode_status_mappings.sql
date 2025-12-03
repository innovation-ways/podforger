-- ============================================================================
-- 005_episode_status_mappings.sql - Core Episode Status Display Mappings (F056)
-- ============================================================================
-- Purpose: Seeds episode_status_mappings table with user-friendly display values
-- Idempotent: Uses ON CONFLICT DO UPDATE - safe to run multiple times
-- Dependencies: None
-- Note: Maps episodes.status CHECK constraint values to UI display values
-- ============================================================================

INSERT INTO episode_status_mappings (db_status, display_status, description, icon, color)
VALUES
    ('pending', 'Pending', 'Episode queued for generation', 'Clock', '#6B7280'),
    ('script_generation', 'Writing Script', 'AI is generating the episode script', 'FileText', '#F59E0B'),
    ('audio_generation', 'Generating Audio', 'Converting script to audio', 'Mic', '#F59E0B'),
    ('completed', 'Completed', 'Episode generation finished successfully', 'CheckCircle', '#10B981'),
    ('failed', 'Failed', 'Episode generation encountered an error', 'AlertCircle', '#EF4444'),
    ('generating_content', 'Fetching Content', 'Gathering articles and content', 'Download', '#3B82F6'),
    ('generating_topics', 'Discovering Topics', 'AI is finding topics from articles', 'Lightbulb', '#8B5CF6'),
    ('writing_script', 'Writing Script', 'Creating episode script', 'Edit', '#F59E0B'),
    ('generating_audio', 'Generating Audio', 'Synthesizing speech', 'Volume2', '#F59E0B'),
    ('processing_audio', 'Processing Audio', 'Enhancing and normalizing audio', 'Settings', '#F59E0B'),
    ('concatenating_audio', 'Finalizing Audio', 'Assembling final episode file', 'Link', '#F59E0B')
ON CONFLICT (db_status) DO UPDATE
    SET display_status = EXCLUDED.display_status,
        description = EXCLUDED.description,
        icon = EXCLUDED.icon,
        color = EXCLUDED.color,
        updated_date = NOW();

-- ============================================================================
-- Verification Query
-- ============================================================================

SELECT
    db_status,
    display_status,
    icon,
    color
FROM episode_status_mappings
ORDER BY mapping_id;
