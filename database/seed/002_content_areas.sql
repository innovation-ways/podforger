-- ============================================================================
-- 001a_content_areas.sql - Content Area Categories
-- ============================================================================
-- Purpose: Seeds the content_areas table with podcast content categories
-- Idempotent: Uses ON CONFLICT DO NOTHING - safe to run multiple times
-- Dependencies: content_areas table must exist (from migrations)
-- Note: Required before seeding casters_ref (002_casters_reference.sql)
-- ============================================================================

INSERT INTO content_areas (name, slug, description, icon_name, display_order, is_active)
VALUES
    ('Tech & AI', 'tech-ai', 'Technology news, artificial intelligence, and software development', 'tech', 1, true),
    ('Gardening', 'gardening', 'Gardening tips, plant care, and landscaping', 'gardening', 2, true),
    ('Home Renovations', 'home-renovations', 'DIY home improvement, renovation projects, and interior design', 'home', 3, true),
    ('Finance & Investing', 'finance-investing', 'Personal finance, stock market, and investment strategies', 'finance', 4, true),
    ('Health & Fitness', 'health-fitness', 'Wellness, exercise, nutrition, and mental health', 'health', 5, true),
    ('Business & Entrepreneurship', 'business-entrepreneurship', 'Startups, business strategies, and entrepreneurial insights', 'business', 6, true)
ON CONFLICT (slug) DO NOTHING;

-- ============================================================================
-- Verification Query
-- ============================================================================
SELECT slug, name, display_order, is_active FROM content_areas ORDER BY display_order;
