-- ============================================================================
-- 002_casters_reference.sql - Core Global Caster Templates
-- ============================================================================
-- Purpose: Seeds the casters_reference table with default voice templates
-- Idempotent: Uses WHERE NOT EXISTS - safe to run multiple times
-- Dependencies: None
-- Note: These are GLOBAL templates users select from when creating podcasts
-- ============================================================================

-- Professional News Anchors
INSERT INTO casters_reference (caster_name, voice_provider, voice_model, voice_filename, personality_traits, speaking_style, bio, gender, age_range, accent, language, is_active)
SELECT 'Alex Sterling', 'edge-tts', 'en-US-GuyNeural', NULL, 'Professional, authoritative, trustworthy', 'Clear articulation, measured pace, broadcast journalism style', 'Veteran news anchor with 15 years of experience in international reporting', 'male', '35-45', 'American Standard', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_reference WHERE caster_name = 'Alex Sterling');

INSERT INTO casters_reference (caster_name, voice_provider, voice_model, voice_filename, personality_traits, speaking_style, bio, gender, age_range, accent, language, is_active)
SELECT 'Sarah Chen', 'edge-tts', 'en-US-JennyNeural', NULL, 'Warm, approachable, engaging', 'Conversational yet professional, excellent story-telling', 'Award-winning journalist specializing in technology and innovation', 'female', '30-40', 'American West Coast', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_reference WHERE caster_name = 'Sarah Chen');

INSERT INTO casters_reference (caster_name, voice_provider, voice_model, voice_filename, personality_traits, speaking_style, bio, gender, age_range, accent, language, is_active)
SELECT 'Marcus Johnson', 'edge-tts', 'en-US-DavisNeural', NULL, 'Calm, reassuring, articulate', 'Deep voice, slow deliberate delivery, emphasis on key points', 'Former NPR host with expertise in science communication', 'male', '45-55', 'American Midwest', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_reference WHERE caster_name = 'Marcus Johnson');

INSERT INTO casters_reference (caster_name, voice_provider, voice_model, voice_filename, personality_traits, speaking_style, bio, gender, age_range, accent, language, is_active)
SELECT 'Emma Rodriguez', 'edge-tts', 'en-US-AriaNeural', NULL, 'Energetic, enthusiastic, friendly', 'Dynamic delivery, varied intonation, excellent rapport-building', 'Tech journalist and podcast host known for making complex topics accessible', 'female', '25-35', 'American Southwest', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_reference WHERE caster_name = 'Emma Rodriguez');

-- Conversational Hosts
INSERT INTO casters_reference (caster_name, voice_provider, voice_model, voice_filename, personality_traits, speaking_style, bio, gender, age_range, accent, language, is_active)
SELECT 'Jamie Parker', 'edge-tts', 'en-US-EricNeural', NULL, 'Witty, curious, analytical', 'Casual conversational style with occasional humor', 'Former software engineer turned tech commentator', 'male', '30-40', 'American Standard', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_reference WHERE caster_name = 'Jamie Parker');

INSERT INTO casters_reference (caster_name, voice_provider, voice_model, voice_filename, personality_traits, speaking_style, bio, gender, age_range, accent, language, is_active)
SELECT 'Priya Patel', 'edge-tts', 'en-US-MichelleNeural', NULL, 'Intelligent, thoughtful, articulate', 'Clear and concise, excellent at summarizing complex ideas', 'Data scientist and AI researcher with science communication background', 'female', '30-40', 'American Standard', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_reference WHERE caster_name = 'Priya Patel');

INSERT INTO casters_reference (caster_name, voice_provider, voice_model, voice_filename, personality_traits, speaking_style, bio, gender, age_range, accent, language, is_active)
SELECT 'Ryan Mitchell', 'edge-tts', 'en-US-RogerNeural', NULL, 'Charismatic, persuasive, dynamic', 'Strong delivery with emphasis on storytelling', 'Business journalist covering startups and innovation', 'male', '35-45', 'American East Coast', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_reference WHERE caster_name = 'Ryan Mitchell');

INSERT INTO casters_reference (caster_name, voice_provider, voice_model, voice_filename, personality_traits, speaking_style, bio, gender, age_range, accent, language, is_active)
SELECT 'Lisa Anderson', 'edge-tts', 'en-US-SaraNeural', NULL, 'Empathetic, insightful, balanced', 'Warm tone with excellent pacing and clarity', 'Investigative journalist focusing on social impact and technology ethics', 'female', '40-50', 'American Standard', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_reference WHERE caster_name = 'Lisa Anderson');

-- Specialized Voices
INSERT INTO casters_reference (caster_name, voice_provider, voice_model, voice_filename, personality_traits, speaking_style, bio, gender, age_range, accent, language, is_active)
SELECT 'Dr. William Hayes', 'edge-tts', 'en-US-AndrewNeural', NULL, 'Academic, methodical, precise', 'Formal academic style, excellent at explaining technical concepts', 'Computer science professor and researcher specializing in AI', 'male', '50-60', 'American Standard', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_reference WHERE caster_name = 'Dr. William Hayes');

INSERT INTO casters_reference (caster_name, voice_provider, voice_model, voice_filename, personality_traits, speaking_style, bio, gender, age_range, accent, language, is_active)
SELECT 'Zoe Williams', 'edge-tts', 'en-US-AshleyNeural', NULL, 'Creative, passionate, expressive', 'Animated delivery with great emotional range', 'Creative director and design thinker', 'female', '28-38', 'American Standard', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_reference WHERE caster_name = 'Zoe Williams');

INSERT INTO casters_reference (caster_name, voice_provider, voice_model, voice_filename, personality_traits, speaking_style, bio, gender, age_range, accent, language, is_active)
SELECT 'Carlos Mendoza', 'edge-tts', 'en-US-BrianNeural', NULL, 'Confident, assertive, knowledgeable', 'Strong authoritative voice with occasional Latin flair', 'Business analyst specializing in market trends and economics', 'male', '40-50', 'American Southwest', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_reference WHERE caster_name = 'Carlos Mendoza');

INSERT INTO casters_reference (caster_name, voice_provider, voice_model, voice_filename, personality_traits, speaking_style, bio, gender, age_range, accent, language, is_active)
SELECT 'Nina Foster', 'edge-tts', 'en-US-AvaNeural', NULL, 'Sophisticated, elegant, polished', 'Refined delivery with impeccable diction', 'Cultural critic and media analyst', 'female', '35-45', 'American East Coast', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_reference WHERE caster_name = 'Nina Foster');

-- British Voices
INSERT INTO casters_reference (caster_name, voice_provider, voice_model, voice_filename, personality_traits, speaking_style, bio, gender, age_range, accent, language, is_active)
SELECT 'Oliver Bennett', 'edge-tts', 'en-GB-RyanNeural', NULL, 'Witty, urbane, well-informed', 'British RP accent, dry humor, excellent timing', 'Former BBC correspondent covering technology and innovation', 'male', '35-45', 'British RP', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_reference WHERE caster_name = 'Oliver Bennett');

INSERT INTO casters_reference (caster_name, voice_provider, voice_model, voice_filename, personality_traits, speaking_style, bio, gender, age_range, accent, language, is_active)
SELECT 'Charlotte Thompson', 'edge-tts', 'en-GB-SoniaNeural', NULL, 'Professional, articulate, engaging', 'Clear British accent with warm delivery', 'Technology journalist and podcast producer', 'female', '30-40', 'British Standard', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_reference WHERE caster_name = 'Charlotte Thompson');

-- Australian Voices
INSERT INTO casters_reference (caster_name, voice_provider, voice_model, voice_filename, personality_traits, speaking_style, bio, gender, age_range, accent, language, is_active)
SELECT 'Jack Morrison', 'edge-tts', 'en-AU-WilliamNeural', NULL, 'Laid-back, friendly, approachable', 'Relaxed Australian accent with conversational style', 'Tech entrepreneur and startup advisor', 'male', '30-40', 'Australian', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_reference WHERE caster_name = 'Jack Morrison');

INSERT INTO casters_reference (caster_name, voice_provider, voice_model, voice_filename, personality_traits, speaking_style, bio, gender, age_range, accent, language, is_active)
SELECT 'Sophie Clarke', 'edge-tts', 'en-AU-NatashaNeural', NULL, 'Bright, energetic, positive', 'Upbeat Australian delivery with clear articulation', 'Innovation consultant and futurist', 'female', '28-38', 'Australian', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_reference WHERE caster_name = 'Sophie Clarke');

-- Diversity of styles and ages
INSERT INTO casters_reference (caster_name, voice_provider, voice_model, voice_filename, personality_traits, speaking_style, bio, gender, age_range, accent, language, is_active)
SELECT 'Tyler Brooks', 'edge-tts', 'en-US-JasonNeural', NULL, 'Young, tech-savvy, relatable', 'Fast-paced millennial style with tech references', 'YouTuber and content creator specializing in tech reviews', 'male', '22-28', 'American Standard', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_reference WHERE caster_name = 'Tyler Brooks');

INSERT INTO casters_reference (caster_name, voice_provider, voice_model, voice_filename, personality_traits, speaking_style, bio, gender, age_range, accent, language, is_active)
SELECT 'Madison Clark', 'edge-tts', 'en-US-JaneNeural', NULL, 'Fresh, modern, inclusive', 'Contemporary style with social awareness', 'Social media strategist and digital culture commentator', 'female', '23-30', 'American Standard', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_reference WHERE caster_name = 'Madison Clark');

INSERT INTO casters_reference (caster_name, voice_provider, voice_model, voice_filename, personality_traits, speaking_style, bio, gender, age_range, accent, language, is_active)
SELECT 'Robert Newman', 'edge-tts', 'en-US-TonyNeural', NULL, 'Experienced, wise, grounded', 'Mature voice with gravitas and perspective', 'Veteran technology executive and advisor', 'male', '55-65', 'American Standard', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_reference WHERE caster_name = 'Robert Newman');

INSERT INTO casters_reference (caster_name, voice_provider, voice_model, voice_filename, personality_traits, speaking_style, bio, gender, age_range, accent, language, is_active)
SELECT 'Patricia Wilson', 'edge-tts', 'en-US-NancyNeural', NULL, 'Authoritative, experienced, reliable', 'Strong mature voice with commanding presence', 'Former CTO and technology strategist', 'female', '50-60', 'American Standard', 'en', true
WHERE NOT EXISTS (SELECT 1 FROM casters_reference WHERE caster_name = 'Patricia Wilson');

-- ============================================================================
-- Verification Query
-- ============================================================================
SELECT
    caster_ref_id,
    caster_name,
    gender,
    age_range,
    accent,
    voice_provider,
    voice_model
FROM casters_reference
ORDER BY caster_ref_id;
