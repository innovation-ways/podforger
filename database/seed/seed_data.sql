-- PodForger Seed Data (Aligned with Alembic Migration Schema)
-- Creates a ready-to-use podcast configuration: "PodForger Tech Cast"
-- with 3 distinct casters, 3 real RSS sources, and LLM configurations

-- Clean existing data (if any)
TRUNCATE TABLE
    episode_topics,
    topics,
    classification_jobs,
    episode_segment_casters,
    episode_segments,
    episode_articles,
    episodes,
    episode_publishing_jobs,
    podcast_rss_sources,
    podcast_topics,
    casters,
    rss_article_classifications,
    rss_articles,
    rss_fetch_jobs,
    rss_sources,
    llm_usage_logs,
    prompt_templates,
    llm_configurations,
    podcasts
CASCADE;

-- Reset sequences (using correct sequence names from Alembic migrations)
ALTER SEQUENCE podcasts_podcast_id_seq RESTART WITH 1;
ALTER SEQUENCE casters_caster_id_seq RESTART WITH 1;
ALTER SEQUENCE rss_sources_rss_id_seq RESTART WITH 1;
ALTER SEQUENCE llm_configurations_llm_config_id_seq RESTART WITH 1;

-- ============================================================================
-- 1. PODCAST: PodForger Tech Cast
-- ============================================================================
INSERT INTO podcasts (
    title,
    description,
    language_code,
    target_duration_minutes,
    topic_focus,
    is_active,
    created_date
) VALUES (
    'PodForger Tech Cast',
    'Your daily digest of the latest technology news, AI breakthroughs, and software engineering trends. Join Alex, Jordan, and Sam as they explore what''s shaping the future of tech.',
    'en',
    20,  -- 20 minutes target duration
    'AI, machine learning, cloud computing, cybersecurity, web3, devops, software engineering, startups, programming',
    true,
    CURRENT_TIMESTAMP
);

-- ============================================================================
-- 2. CASTERS: Three distinct personalities
-- ============================================================================

-- Host: Alex - Enthusiastic tech evangelist
INSERT INTO casters (
    caster_name,
    caster_bio,
    role,
    voice_provider,
    voice_speed,
    voice_pitch,
    personality_traits,
    expertise_areas,
    language_code,
    is_active,
    created_date,
    voice_filename,
    podcast_id
) VALUES (
    'Alex Rivera',
    'Tech enthusiast and podcast host with a passion for making complex technology accessible. Known for asking the tough questions and diving deep into emerging trends.',
    'host',
    'elevenlabs',  -- Voice provider
    100,  -- Normal speed
    100,  -- Normal pitch
    'Enthusiastic, curious, optimistic, engaging, conversational. Warm and inviting, asks probing questions to dig deeper into topics. Uses analogies to make complex tech accessible. Often says "That''s fascinating!" and "Let me ask you this..."',
    ARRAY['AI/ML', 'cloud computing', 'developer tools', 'emerging tech trends'],
    'en',
    true,
    CURRENT_TIMESTAMP,
    'en-Carter_man.wav',
    1
);

-- Co-host: Jordan - Skeptical pragmatist
INSERT INTO casters (
    caster_name,
    caster_bio,
    role,
    voice_provider,
    voice_speed,
    voice_pitch,
    personality_traits,
    expertise_areas,
    language_code,
    is_active,
    created_date,
    voice_filename,
    podcast_id
) VALUES (
    'Jordan Chen',
    'Software architect and critical thinker who questions the hype and focuses on practical implications. Brings real-world experience to technology discussions.',
    'guest',
    'elevenlabs',
    100,
    100,
    'Analytical, skeptical, pragmatic, direct, challenging. Questions hype and buzzwords. Focuses on practical implications and real-world adoption challenges. Often asks "But does it actually work?" and "What''s the business case?"',
    ARRAY['software architecture', 'system design', 'scalability', 'enterprise tech'],
    'en',
    true,
    CURRENT_TIMESTAMP,
    'en-Frank_man.wav',
    1
);

-- Analyst: Sam - Data-driven technical expert
INSERT INTO casters (
    caster_name,
    caster_bio,
    role,
    voice_provider,
    voice_speed,
    voice_pitch,
    personality_traits,
    expertise_areas,
    language_code,
    is_active,
    created_date,
    voice_filename,
    podcast_id
) VALUES (
    'Sam Patel',
    'Technical analyst with deep expertise in algorithms and distributed systems. Breaks down complex technical concepts with precision and clarity.',
    'guest',
    'elevenlabs',
    100,
    100,
    'Precise, methodical, knowledgeable, patient, educational. Explains technical depth clearly. Uses data and benchmarks to support points. Breaks down complex systems into digestible components. Often references research papers and technical documentation.',
    ARRAY['algorithms', 'performance optimization', 'security', 'distributed systems'],
    'en',
    true,
    CURRENT_TIMESTAMP,
    'in-Samuel_man.wav',
    1
);

-- ============================================================================
-- 3. RSS SOURCES: Three authoritative tech news sources
-- ============================================================================

-- TechCrunch - Startup and tech news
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
    360,  -- Fetch every 6 hours (360 minutes)
    true,
    CURRENT_TIMESTAMP
);

-- Ars Technica - In-depth tech analysis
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
    360,  -- Fetch every 6 hours
    true,
    CURRENT_TIMESTAMP
);

-- The Verge - Consumer tech and culture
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
    360,  -- Fetch every 6 hours
    true,
    CURRENT_TIMESTAMP
);

-- ============================================================================
-- 4. LINK PODCASTS TO RSS SOURCES (via junction table)
-- ============================================================================
INSERT INTO podcast_rss_sources (podcast_id, rss_id)
VALUES
    (1, 1),  -- PodForger Tech Cast → TechCrunch
    (1, 2),  -- PodForger Tech Cast → Ars Technica
    (1, 3);  -- PodForger Tech Cast → The Verge

-- ============================================================================
-- 5. LLM CONFIGURATIONS: Multi-model setup for different tasks
-- ============================================================================

-- Gemma3:12b for script generation (creative, coherent dialogue)
INSERT INTO llm_configurations (
    config_name,
    provider_name,
    model_name,
    usage_context,
    temperature,
    max_tokens,
    top_p,
    cost_per_1k_input_tokens,
    cost_per_1k_output_tokens,
    priority,
    is_active,
    created_date
) VALUES (
    'Ollama Gemma3:12B - Script Generation',
    'ollama',
    'gemma3:12b',
    'script_generation',
    0.85,  -- Higher temperature for creativity
    4096,
    0.95,
    0.0,  -- Self-hosted, no cost
    0.0,
    1,
    true,
    CURRENT_TIMESTAMP
);

-- Gemma3:4b for article classification (fast, efficient)
INSERT INTO llm_configurations (
    config_name,
    provider_name,
    model_name,
    usage_context,
    temperature,
    max_tokens,
    top_p,
    cost_per_1k_input_tokens,
    cost_per_1k_output_tokens,
    priority,
    is_active,
    created_date
) VALUES (
    'Ollama Gemma3:4B - Classification',
    'ollama',
    'gemma3:4b',
    'classification',
    0.3,  -- Lower temperature for consistency
    1024,
    0.9,
    0.0,
    0.0,
    1,
    true,
    CURRENT_TIMESTAMP
);

-- Gemma3:12b for topic generation (balanced creativity and accuracy)
INSERT INTO llm_configurations (
    config_name,
    provider_name,
    model_name,
    usage_context,
    temperature,
    max_tokens,
    top_p,
    cost_per_1k_input_tokens,
    cost_per_1k_output_tokens,
    priority,
    is_active,
    created_date
) VALUES (
    'Ollama Gemma3:12B - Topic Generation',
    'ollama',
    'gemma3:12b',
    'topic_generation',
    0.7,
    2048,
    0.92,
    0.0,
    0.0,
    1,
    true,
    CURRENT_TIMESTAMP
);

-- Gemma3:12b for topic research (Tavily search context)
INSERT INTO llm_configurations (
    config_name,
    provider_name,
    model_name,
    usage_context,
    temperature,
    max_tokens,
    top_p,
    cost_per_1k_input_tokens,
    cost_per_1k_output_tokens,
    priority,
    is_active,
    created_date
) VALUES (
    'Ollama Gemma3:12B - Topic Research',
    'ollama',
    'gemma3:12b',
    'topic_research',
    0.5,
    2048,
    0.9,
    0.0,
    0.0,
    1,
    true,
    CURRENT_TIMESTAMP
);

-- ============================================================================
-- Verification Queries (for debugging)
-- ============================================================================

-- Uncomment to verify seed data:
SELECT 'Podcasts' as table_name, COUNT(*) as count FROM podcasts
UNION ALL SELECT 'Casters', COUNT(*) FROM casters
UNION ALL SELECT 'RSS Sources', COUNT(*) FROM rss_sources
UNION ALL SELECT 'Podcast-RSS Links', COUNT(*) FROM podcast_rss_sources
UNION ALL SELECT 'LLM Configs', COUNT(*) FROM llm_configurations;

-- ============================================================================
-- Seed Data Summary
-- ============================================================================
-- ✅ 1 Podcast: "PodForger Tech Cast"
-- ✅ 3 Casters: Alex (host), Jordan (guest), Sam (guest)
-- ✅ 3 RSS Sources: TechCrunch, Ars Technica, The Verge
-- ✅ 3 Podcast-RSS Links (junction table)
-- ✅ 4 LLM Configurations: Script, Classification, Topics, Research
-- ============================================================================
