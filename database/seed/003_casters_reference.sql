-- ============================================================================
-- 002_casters_reference.sql - Core Global Caster Templates
-- ============================================================================
-- Purpose: Seeds the casters_ref table with default voice templates
-- Idempotent: Uses WHERE NOT EXISTS - safe to run multiple times
-- Dependencies: content_areas table must be seeded first
-- Note: These are GLOBAL templates users select from when creating podcasts
-- ============================================================================

-- Tech & AI Casters
INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, is_active)
SELECT 'tech-ai', 'Alex Sterling', 'Veteran news anchor with 15 years of experience in international reporting. Known for clear, authoritative delivery and deep understanding of technology trends.', 'Professional, authoritative, trustworthy. Clear articulation with measured pace and broadcast journalism style.', ARRAY['Technology News', 'AI Developments', 'Software Industry'], 'alex_sterling.wav', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Alex Sterling' AND content_area_slug = 'tech-ai');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, is_active)
SELECT 'tech-ai', 'Sarah Chen', 'Award-winning journalist specializing in technology and innovation. Brings complex tech stories to life with warmth and clarity.', 'Warm, approachable, engaging. Conversational yet professional with excellent storytelling.', ARRAY['Tech Innovation', 'Startups', 'Digital Transformation'], 'sarah_chen.wav', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Sarah Chen' AND content_area_slug = 'tech-ai');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, is_active)
SELECT 'tech-ai', 'Dr. William Hayes', 'Computer science professor and researcher specializing in AI. Expert at explaining technical concepts to general audiences.', 'Academic, methodical, precise. Formal style with excellent technical explanations.', ARRAY['Artificial Intelligence', 'Machine Learning', 'Computer Science'], 'william_hayes.wav', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Dr. William Hayes' AND content_area_slug = 'tech-ai');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, is_active)
SELECT 'tech-ai', 'Tyler Brooks', 'YouTuber and content creator specializing in tech reviews. Brings energy and relatability to technology coverage.', 'Young, tech-savvy, relatable. Fast-paced style with contemporary tech references.', ARRAY['Tech Reviews', 'Consumer Electronics', 'Gaming Tech'], 'tyler_brooks.wav', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Tyler Brooks' AND content_area_slug = 'tech-ai');

-- Finance & Investing Casters
INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, is_active)
SELECT 'finance-investing', 'Marcus Johnson', 'Former NPR host with expertise in financial communication. Known for making complex economic topics accessible.', 'Calm, reassuring, articulate. Deep voice with slow deliberate delivery and emphasis on key points.', ARRAY['Economics', 'Market Analysis', 'Personal Finance'], 'marcus_johnson.wav', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Marcus Johnson' AND content_area_slug = 'finance-investing');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, is_active)
SELECT 'finance-investing', 'Ryan Mitchell', 'Business journalist covering startups and innovation. Charismatic storyteller with deep market knowledge.', 'Charismatic, persuasive, dynamic. Strong delivery with emphasis on storytelling.', ARRAY['Startups', 'Venture Capital', 'Market Trends'], 'ryan_mitchell.wav', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Ryan Mitchell' AND content_area_slug = 'finance-investing');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, is_active)
SELECT 'finance-investing', 'Carlos Mendoza', 'Business analyst specializing in market trends and economics. Brings authority and insight to financial coverage.', 'Confident, assertive, knowledgeable. Strong authoritative voice with analytical depth.', ARRAY['Market Economics', 'Investment Strategy', 'Global Finance'], 'carlos_mendoza.wav', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Carlos Mendoza' AND content_area_slug = 'finance-investing');

-- Business & Entrepreneurship Casters
INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, is_active)
SELECT 'business-entrepreneurship', 'Jamie Parker', 'Former software engineer turned tech commentator. Brings insider perspective to business and technology.', 'Witty, curious, analytical. Casual conversational style with occasional humor.', ARRAY['Tech Business', 'Entrepreneurship', 'Product Strategy'], 'jamie_parker.wav', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Jamie Parker' AND content_area_slug = 'business-entrepreneurship');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, is_active)
SELECT 'business-entrepreneurship', 'Robert Newman', 'Veteran technology executive and advisor. Brings decades of experience to business discussions.', 'Experienced, wise, grounded. Mature voice with gravitas and perspective.', ARRAY['Executive Leadership', 'Corporate Strategy', 'Business Transformation'], 'robert_newman.wav', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Robert Newman' AND content_area_slug = 'business-entrepreneurship');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, is_active)
SELECT 'business-entrepreneurship', 'Patricia Wilson', 'Former CTO and technology strategist. Authoritative voice on business and technology leadership.', 'Authoritative, experienced, reliable. Strong mature voice with commanding presence.', ARRAY['Technology Leadership', 'Digital Strategy', 'Business Operations'], 'patricia_wilson.wav', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Patricia Wilson' AND content_area_slug = 'business-entrepreneurship');

-- Health & Fitness Casters
INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, is_active)
SELECT 'health-fitness', 'Emma Rodriguez', 'Health journalist known for making wellness topics accessible and engaging. Energetic and motivating.', 'Energetic, enthusiastic, friendly. Dynamic delivery with excellent rapport-building.', ARRAY['Wellness', 'Nutrition', 'Fitness Trends'], 'emma_rodriguez.wav', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Emma Rodriguez' AND content_area_slug = 'health-fitness');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, is_active)
SELECT 'health-fitness', 'Lisa Anderson', 'Investigative journalist focusing on health and wellness. Brings empathy and insight to sensitive topics.', 'Empathetic, insightful, balanced. Warm tone with excellent pacing and clarity.', ARRAY['Mental Health', 'Healthcare', 'Wellness Research'], 'lisa_anderson.wav', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Lisa Anderson' AND content_area_slug = 'health-fitness');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, is_active)
SELECT 'health-fitness', 'Sophie Clarke', 'Innovation consultant and wellness advocate. Brings energy and positivity to health discussions.', 'Bright, energetic, positive. Upbeat delivery with clear articulation.', ARRAY['Lifestyle', 'Preventive Health', 'Fitness Innovation'], 'sophie_clarke.wav', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Sophie Clarke' AND content_area_slug = 'health-fitness');

-- Home Renovations Casters
INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, is_active)
SELECT 'home-renovations', 'Jack Morrison', 'Home improvement expert and contractor. Brings practical knowledge and friendly guidance to DIY topics.', 'Laid-back, friendly, approachable. Relaxed conversational style with practical insights.', ARRAY['Home Improvement', 'DIY Projects', 'Construction'], 'jack_morrison.wav', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Jack Morrison' AND content_area_slug = 'home-renovations');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, is_active)
SELECT 'home-renovations', 'Zoe Williams', 'Creative director and design thinker. Brings aesthetic sensibility to home and design topics.', 'Creative, passionate, expressive. Animated delivery with great emotional range.', ARRAY['Interior Design', 'Home Aesthetics', 'Creative Renovations'], 'zoe_williams.wav', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Zoe Williams' AND content_area_slug = 'home-renovations');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, is_active)
SELECT 'home-renovations', 'Madison Clark', 'Social media strategist specializing in home and lifestyle content. Fresh perspective on modern living.', 'Fresh, modern, inclusive. Contemporary style with social awareness.', ARRAY['Modern Living', 'Smart Home', 'Sustainable Design'], 'madison_clark.wav', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Madison Clark' AND content_area_slug = 'home-renovations');

-- Gardening Casters
INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, is_active)
SELECT 'gardening', 'Priya Patel', 'Botanist and science communicator. Expert at explaining plant science in accessible terms.', 'Intelligent, thoughtful, articulate. Clear and concise with excellent summarization.', ARRAY['Plant Science', 'Botany', 'Sustainable Gardening'], 'priya_patel.wav', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Priya Patel' AND content_area_slug = 'gardening');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, is_active)
SELECT 'gardening', 'Oliver Bennett', 'Garden writer and former BBC correspondent. Brings wit and expertise to gardening topics.', 'Witty, urbane, well-informed. Dry humor with excellent timing and knowledge.', ARRAY['Garden Design', 'Horticulture', 'Seasonal Gardening'], 'oliver_bennett.wav', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Oliver Bennett' AND content_area_slug = 'gardening');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, is_active)
SELECT 'gardening', 'Charlotte Thompson', 'Garden journalist and podcast producer. Professional and engaging on all gardening topics.', 'Professional, articulate, engaging. Clear delivery with warm approachability.', ARRAY['Container Gardening', 'Urban Gardens', 'Plant Care'], 'charlotte_thompson.wav', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Charlotte Thompson' AND content_area_slug = 'gardening');

-- Additional versatile caster (general purpose, assigned to tech-ai)
INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, is_active)
SELECT 'tech-ai', 'Nina Foster', 'Cultural critic and media analyst. Brings sophisticated perspective to technology and culture.', 'Sophisticated, elegant, polished. Refined delivery with impeccable diction.', ARRAY['Media Analysis', 'Cultural Trends', 'Tech Culture'], 'nina_foster.wav', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Nina Foster' AND content_area_slug = 'tech-ai');

-- ============================================================================
-- Verification Query
-- ============================================================================
SELECT
    caster_ref_id,
    content_area_slug,
    caster_name,
    language_code,
    is_active
FROM casters_ref
ORDER BY content_area_slug, caster_ref_id;
