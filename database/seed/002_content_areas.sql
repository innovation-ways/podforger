-- ============================================================================
-- 002_content_areas.sql - Content Area Categories
-- ============================================================================
-- Purpose: Seeds the content_areas table with podcast content categories
-- Idempotent: Uses ON CONFLICT DO UPDATE - safe to run multiple times
-- Dependencies: content_areas table must exist (from migrations)
-- Note: Required before seeding casters_ref (003_casters_reference.sql)
-- Version: 2.0 - Go-live configuration based on podcast industry research
-- ============================================================================

-- Clear existing content areas for clean re-seed
DELETE FROM content_area_rss_sources;
DELETE FROM casters_ref;
DELETE FROM content_areas;

INSERT INTO content_areas (name, slug, description, icon_name, display_order, is_active)
VALUES
    ('Society & Culture', 'society-culture', 'Relationships, social trends, ethics, philosophy, and cultural commentary exploring how we live and interact', 'users', 1, true),
    ('Health & Wellness', 'health-wellness', 'Fitness, nutrition, mental health, medical insights, and longevity strategies for better living', 'heart-pulse', 2, true),
    ('Science & Discovery', 'science-discovery', 'Scientific breakthroughs, nature, space exploration, environmental science, and the wonders of discovery', 'flask', 3, true),
    ('History & Ideas', 'history-ideas', 'Historical events, philosophical discourse, great thinkers, and the ideas that shaped our world', 'landmark', 4, true),
    ('Business & Career', 'business-career', 'Entrepreneurship, leadership, career development, startups, and professional growth', 'briefcase', 5, true),
    ('Finance & Investing', 'finance-investing', 'Personal finance, investment strategies, markets, real estate, and building wealth', 'chart-line', 6, true),
    ('Technology & AI', 'technology-ai', 'Tech trends, artificial intelligence, software, gadgets, and the digital future', 'cpu', 7, true),
    ('Lifestyle & Hobbies', 'lifestyle-hobbies', 'Home improvement, gardening, cooking, travel, DIY projects, and creative pursuits', 'home', 8, true),
    ('Parenting & Family', 'parenting-family', 'Child development, family dynamics, education, and navigating family life', 'baby', 9, true),
    ('Arts & Creativity', 'arts-creativity', 'Art, design, writing, music, photography, film, and creative expression', 'palette', 10, true),
    ('News & Current Events', 'news-current-events', 'World affairs, politics, current issues, and timely analysis of today''s events', 'newspaper', 11, true)
ON CONFLICT (slug) DO UPDATE SET
    name = EXCLUDED.name,
    description = EXCLUDED.description,
    icon_name = EXCLUDED.icon_name,
    display_order = EXCLUDED.display_order,
    is_active = EXCLUDED.is_active;

-- ============================================================================
-- Verification Query
-- ============================================================================
SELECT slug, name, display_order, is_active FROM content_areas ORDER BY display_order;
