-- ============================================================================
-- 101_demo_podcast.sql - Demo Podcast with Casters and RSS Sources (OPTIONAL)
-- ============================================================================
-- Purpose: Creates a complete demo podcast setup for development/testing
-- Idempotent: Uses ON CONFLICT and WHERE NOT EXISTS - safe to run multiple times
-- Dependencies: 100_demo_user.sql (demo user must exist)
--
-- Creates:
--   - 1 Podcast: "PodForger Tech Cast"
--   - 3 Casters: Alex (host), Jordan (guest), Sam (guest)
--   - 3 RSS Sources: TechCrunch, Ars Technica, The Verge
--   - Podcast-RSS linkages
-- ============================================================================

-- Get demo user ID for FK reference
DO $$
DECLARE
    v_user_id INTEGER;
    v_podcast_id INTEGER;
    v_rss_id_1 INTEGER;
    v_rss_id_2 INTEGER;
    v_rss_id_3 INTEGER;
BEGIN
    -- Find demo user
    SELECT user_id INTO v_user_id FROM users WHERE email = 'demo@podforger.local';

    IF v_user_id IS NULL THEN
        RAISE NOTICE 'Demo user not found. Run 100_demo_user.sql first.';
        RETURN;
    END IF;

    -- ========================================================================
    -- 1. CREATE PODCAST
    -- ========================================================================
    INSERT INTO podcasts (
        user_id,
        title,
        description,
        language_code,
        target_duration_minutes,
        topic_focus,
        is_active,
        is_public,
        created_date
    ) VALUES (
        v_user_id,
        'PodForger Tech Cast',
        'Your daily digest of the latest technology news, AI breakthroughs, and software engineering trends. Join Alex, Jordan, and Sam as they explore what''s shaping the future of tech.',
        'en',
        20,
        'AI, machine learning, cloud computing, cybersecurity, web3, devops, software engineering, startups, programming',
        true,
        true,
        CURRENT_TIMESTAMP
    )
    ON CONFLICT DO NOTHING
    RETURNING podcast_id INTO v_podcast_id;

    -- If podcast already existed, get its ID
    IF v_podcast_id IS NULL THEN
        SELECT podcast_id INTO v_podcast_id
        FROM podcasts
        WHERE title = 'PodForger Tech Cast' AND user_id = v_user_id;
    END IF;

    IF v_podcast_id IS NULL THEN
        RAISE NOTICE 'Could not create or find podcast.';
        RETURN;
    END IF;

    -- ========================================================================
    -- 2. CREATE CASTERS
    -- ========================================================================

    -- Host: Alex Rivera - Enthusiastic tech evangelist
    INSERT INTO casters (
        podcast_id,
        caster_name,
        caster_bio,
        role,
        voice_provider,
        voice_filename,
        voice_speed,
        voice_pitch,
        personality_traits,
        expertise_areas,
        language_code,
        is_active,
        created_date
    ) VALUES (
        v_podcast_id,
        'Alex Rivera',
        'Tech enthusiast and podcast host with a passion for making complex technology accessible. Known for asking the tough questions and diving deep into emerging trends.',
        'host',
        'edge-tts',
        'en-US-GuyNeural.wav',
        100,
        100,
        'Enthusiastic, curious, optimistic, engaging, conversational. Warm and inviting, asks probing questions to dig deeper into topics. Uses analogies to make complex tech accessible. Often says "That''s fascinating!" and "Let me ask you this..."',
        ARRAY['AI/ML', 'cloud computing', 'developer tools', 'emerging tech trends'],
        'en',
        true,
        CURRENT_TIMESTAMP
    )
    ON CONFLICT DO NOTHING;

    -- Guest: Jordan Chen - Skeptical pragmatist
    INSERT INTO casters (
        podcast_id,
        caster_name,
        caster_bio,
        role,
        voice_provider,
        voice_filename,
        voice_speed,
        voice_pitch,
        personality_traits,
        expertise_areas,
        language_code,
        is_active,
        created_date
    ) VALUES (
        v_podcast_id,
        'Jordan Chen',
        'Software architect and critical thinker who questions the hype and focuses on practical implications. Brings real-world experience to technology discussions.',
        'guest',
        'edge-tts',
        'en-US-DavisNeural.wav',
        100,
        100,
        'Analytical, skeptical, pragmatic, direct, challenging. Questions hype and buzzwords. Focuses on practical implications and real-world adoption challenges. Often asks "But does it actually work?" and "What''s the business case?"',
        ARRAY['software architecture', 'system design', 'scalability', 'enterprise tech'],
        'en',
        true,
        CURRENT_TIMESTAMP
    )
    ON CONFLICT DO NOTHING;

    -- Guest: Sam Patel - Data-driven technical expert
    INSERT INTO casters (
        podcast_id,
        caster_name,
        caster_bio,
        role,
        voice_provider,
        voice_filename,
        voice_speed,
        voice_pitch,
        personality_traits,
        expertise_areas,
        language_code,
        is_active,
        created_date
    ) VALUES (
        v_podcast_id,
        'Sam Patel',
        'Technical analyst with deep expertise in algorithms and distributed systems. Breaks down complex technical concepts with precision and clarity.',
        'guest',
        'edge-tts',
        'en-US-AriaNeural.wav',
        100,
        100,
        'Precise, methodical, knowledgeable, patient, educational. Explains technical depth clearly. Uses data and benchmarks to support points. Breaks down complex systems into digestible components. Often references research papers and technical documentation.',
        ARRAY['algorithms', 'performance optimization', 'security', 'distributed systems'],
        'en',
        true,
        CURRENT_TIMESTAMP
    )
    ON CONFLICT DO NOTHING;

    -- ========================================================================
    -- 3. CREATE RSS SOURCES
    -- ========================================================================

    -- TechCrunch
    INSERT INTO rss_sources (
        rss_name,
        feed_url,
        rss_areas,
        fetch_interval_minutes,
        is_active,
        created_date
    ) VALUES (
        'TechCrunch',
        'https://techcrunch.com/feed/',
        ARRAY['startup', 'tech news', 'venture capital', 'AI'],
        360,
        true,
        CURRENT_TIMESTAMP
    )
    ON CONFLICT DO NOTHING
    RETURNING rss_id INTO v_rss_id_1;

    IF v_rss_id_1 IS NULL THEN
        SELECT rss_id INTO v_rss_id_1 FROM rss_sources WHERE rss_name = 'TechCrunch';
    END IF;

    -- Ars Technica
    INSERT INTO rss_sources (
        rss_name,
        feed_url,
        rss_areas,
        fetch_interval_minutes,
        is_active,
        created_date
    ) VALUES (
        'Ars Technica',
        'https://feeds.arstechnica.com/arstechnica/index',
        ARRAY['tech analysis', 'science', 'security', 'policy'],
        360,
        true,
        CURRENT_TIMESTAMP
    )
    ON CONFLICT DO NOTHING
    RETURNING rss_id INTO v_rss_id_2;

    IF v_rss_id_2 IS NULL THEN
        SELECT rss_id INTO v_rss_id_2 FROM rss_sources WHERE rss_name = 'Ars Technica';
    END IF;

    -- The Verge
    INSERT INTO rss_sources (
        rss_name,
        feed_url,
        rss_areas,
        fetch_interval_minutes,
        is_active,
        created_date
    ) VALUES (
        'The Verge',
        'https://www.theverge.com/rss/index.xml',
        ARRAY['consumer tech', 'culture', 'gadgets', 'software'],
        360,
        true,
        CURRENT_TIMESTAMP
    )
    ON CONFLICT DO NOTHING
    RETURNING rss_id INTO v_rss_id_3;

    IF v_rss_id_3 IS NULL THEN
        SELECT rss_id INTO v_rss_id_3 FROM rss_sources WHERE rss_name = 'The Verge';
    END IF;

    -- ========================================================================
    -- 4. LINK PODCAST TO RSS SOURCES
    -- ========================================================================
    INSERT INTO podcast_rss_sources (podcast_id, rss_id)
    VALUES (v_podcast_id, v_rss_id_1)
    ON CONFLICT DO NOTHING;

    INSERT INTO podcast_rss_sources (podcast_id, rss_id)
    VALUES (v_podcast_id, v_rss_id_2)
    ON CONFLICT DO NOTHING;

    INSERT INTO podcast_rss_sources (podcast_id, rss_id)
    VALUES (v_podcast_id, v_rss_id_3)
    ON CONFLICT DO NOTHING;

    RAISE NOTICE 'Demo podcast setup complete: podcast_id=%', v_podcast_id;

END $$;

-- ============================================================================
-- Verification Queries
-- ============================================================================

-- Podcasts
SELECT 'Podcasts' as entity, podcast_id, title, user_id
FROM podcasts
WHERE title = 'PodForger Tech Cast';

-- Casters
SELECT 'Casters' as entity, caster_id, caster_name, role
FROM casters
WHERE caster_name IN ('Alex Rivera', 'Jordan Chen', 'Sam Patel');

-- RSS Sources
SELECT 'RSS Sources' as entity, rss_id, rss_name
FROM rss_sources
WHERE rss_name IN ('TechCrunch', 'Ars Technica', 'The Verge');

-- Podcast-RSS Links
SELECT 'Links' as entity, prs.podcast_rss_id, p.title as podcast, rs.rss_name
FROM podcast_rss_sources prs
JOIN podcasts p ON prs.podcast_id = p.podcast_id
JOIN rss_sources rs ON prs.rss_id = rs.rss_id
WHERE p.title = 'PodForger Tech Cast';
