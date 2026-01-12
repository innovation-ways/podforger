-- ============================================================================
-- 009_content_area_rss_sources.sql - Content Area to RSS Source Mappings
-- ============================================================================
-- Purpose: Maps RSS sources to their respective content areas
-- Idempotent: Deletes and re-inserts all mappings - safe to run multiple times
-- Dependencies:
--   - content_areas table with data (002_content_areas.sql)
--   - rss_sources table with data (008_rss_sources.sql)
-- Note: Uses category field from rss_sources to match content_area slugs
-- Version: 2.0 - Go-live configuration mapping 55 feeds to 11 content areas
-- ============================================================================

-- Clear existing mappings (already done in 008, but safe to repeat)
DELETE FROM content_area_rss_sources;

-- ============================================================================
-- Create mappings based on category field in rss_sources
-- The category field in rss_sources matches the slug field in content_areas
-- ============================================================================
INSERT INTO content_area_rss_sources (content_area_id, rss_source_id, created_at)
SELECT
    ca.content_area_id,
    rs.rss_id,
    CURRENT_TIMESTAMP
FROM content_areas ca
INNER JOIN rss_sources rs ON rs.category = ca.slug
WHERE ca.is_active = true
  AND rs.is_active = true;

-- ============================================================================
-- Verification Query - Shows mapping counts per content area
-- ============================================================================
SELECT
    ca.name as content_area,
    ca.slug,
    COUNT(cars.rss_source_id) as rss_feed_count
FROM content_areas ca
LEFT JOIN content_area_rss_sources cars ON ca.content_area_id = cars.content_area_id
GROUP BY ca.content_area_id, ca.name, ca.slug
ORDER BY ca.display_order;

-- ============================================================================
-- Detailed verification - Shows all mappings
-- ============================================================================
SELECT
    ca.name as content_area,
    rs.rss_name,
    rs.feed_url
FROM content_area_rss_sources cars
INNER JOIN content_areas ca ON ca.content_area_id = cars.content_area_id
INNER JOIN rss_sources rs ON rs.rss_id = cars.rss_source_id
ORDER BY ca.display_order, rs.rss_name;
