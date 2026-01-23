-- ============================================================================
-- 002_content_areas.sql - Content Area Categories
-- ============================================================================
-- Purpose: Seeds the content_areas table with podcast content categories
-- Idempotent: Uses ON CONFLICT DO UPDATE - safe to run multiple times
-- Dependencies: content_areas table must exist (from migrations)
-- Note: Required before seeding casters_ref (003_casters_reference.sql)
-- Version: 3.0 - F113: Added default_cover_filename for content-area-specific default podcast covers
-- ============================================================================

-- Clear existing content areas for clean re-seed
DELETE FROM content_area_rss_sources;
DELETE FROM casters_ref;
DELETE FROM content_areas;

INSERT INTO content_areas (name, slug, description, icon_name, display_order, is_active, default_cover_filename)
VALUES
    ('Society & Culture', 'society-culture', 'Relationships, social trends, ethics, philosophy, and cultural commentary exploring how we live and interact', 'users', 1, true, 'society_culture.png'),
    ('Health & Wellness', 'health-wellness', 'Fitness, nutrition, mental health, medical insights, and longevity strategies for better living', 'heart-pulse', 2, true, 'health_wellness.png'),
    ('Science & Discovery', 'science-discovery', 'Scientific breakthroughs, nature, space exploration, environmental science, and the wonders of discovery', 'flask', 3, true, 'science_discovery.png'),
    ('History & Ideas', 'history-ideas', 'Historical events, philosophical discourse, great thinkers, and the ideas that shaped our world', 'landmark', 4, true, 'history_ideas.png'),
    ('Business & Career', 'business-career', 'Entrepreneurship, leadership, career development, startups, and professional growth', 'briefcase', 5, true, 'business_career.png'),
    ('Finance & Investing', 'finance-investing', 'Personal finance, investment strategies, markets, real estate, and building wealth', 'chart-line', 6, true, 'finance_investing.png'),
    ('Technology & AI', 'technology-ai', 'Tech trends, artificial intelligence, software, gadgets, and the digital future', 'cpu', 7, true, 'tech_ai.png'),
    ('Lifestyle & Hobbies', 'lifestyle-hobbies', 'Home improvement, gardening, cooking, travel, DIY projects, and creative pursuits', 'home', 8, true, 'lyfestyle_hobbies.png'),
    ('Parenting & Family', 'parenting-family', 'Child development, family dynamics, education, and navigating family life', 'baby', 9, true, 'parenting_family.png'),
    ('Arts & Creativity', 'arts-creativity', 'Art, design, writing, music, photography, film, and creative expression', 'palette', 10, true, 'arts_creativity.png'),
    ('News & Current Events', 'news-current-events', 'World affairs, politics, current issues, and timely analysis of today''s events', 'newspaper', 11, true, 'news_events.png')
ON CONFLICT (slug) DO UPDATE SET
    name = EXCLUDED.name,
    description = EXCLUDED.description,
    icon_name = EXCLUDED.icon_name,
    display_order = EXCLUDED.display_order,
    is_active = EXCLUDED.is_active,
    default_cover_filename = EXCLUDED.default_cover_filename;

-- ============================================================================
-- Verification Query
-- ============================================================================
SELECT slug, name, display_order, is_active, default_cover_filename FROM content_areas ORDER BY display_order;
