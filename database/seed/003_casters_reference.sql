-- ============================================================================
-- 003_casters_reference.sql - Core Global Caster Templates
-- ============================================================================
-- Purpose: Seeds the casters_ref table with 55 voice templates (5 per area)
-- Idempotent: Uses WHERE NOT EXISTS - safe to run multiple times
-- Dependencies: content_areas table must be seeded first (002_content_areas.sql)
-- Note: These are GLOBAL templates users select from when creating podcasts
-- Version: 3.0 - Go-live configuration with 55 casters across 11 content areas
-- Voice files: Caster-specific WAV files in backend/voices/ (F108 update)
-- Profile pics: AI-generated portraits in frontend/public/assets/caster_pics/
-- ============================================================================

-- ============================================================================
-- 1. SOCIETY & CULTURE (3F / 2M)
-- ============================================================================

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'society-culture', 'Dr. Nadia Hollister', 'Sociology professor and author', '{"traits": ["thoughtful", "articulate", "analytical"], "style": "draws on research, measured pace"}', ARRAY['Social Dynamics', 'Cultural Studies', 'Modern Society'], 'society-culture_nadia_hollister.wav', 'en', 'society-culture_dr_nadia_hollister.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Dr. Nadia Hollister' AND content_area_slug = 'society-culture');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'society-culture', 'Dante Okafor', 'Cultural commentator and speaker', '{"traits": ["passionate", "insightful", "engaging"], "style": "connects deeply with trends"}', ARRAY['Modern Relationships', 'Cultural Trends', 'Social Commentary'], 'society-culture_dante_okafor.wav', 'en', 'society-culture_dante_okafor.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Dante Okafor' AND content_area_slug = 'society-culture');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'society-culture', 'Evelyn Brightwell', 'Former radio producer and social issues writer', '{"traits": ["warm", "narrative-focused", "humanizing"], "style": "finds human angles in every story"}', ARRAY['Social Issues', 'Human Interest', 'Cultural Narratives'], 'society-culture_evelyn_brightwell.wav', 'en', 'society-culture_evelyn_brightwell.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Evelyn Brightwell' AND content_area_slug = 'society-culture');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'society-culture', 'Simon Kravitz', 'Philosophy doctorate, hosts a philosophy newsletter', '{"traits": ["probing", "socratic", "intellectual"], "style": "challenges assumptions thoughtfully"}', ARRAY['Philosophy', 'Ethics', 'Critical Thinking'], 'society-culture_simon_kravitz.wav', 'en', 'society-culture_simon_kravitz.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Simon Kravitz' AND content_area_slug = 'society-culture');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'society-culture', 'Aaliyah Winters', 'Social worker and community advocate', '{"traits": ["approachable", "empathetic", "grounded"], "style": "real-world perspective"}', ARRAY['Community Issues', 'Social Work', 'Advocacy'], 'society-culture_aaliyah_winters.wav', 'en', 'society-culture_aaliyah_winters.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Aaliyah Winters' AND content_area_slug = 'society-culture');

-- ============================================================================
-- 2. HEALTH & WELLNESS (2F / 3M)
-- ============================================================================

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'health-wellness', 'Dr. Leah Thornwood', 'Integrative medicine physician', '{"traits": ["authoritative", "evidence-based", "compassionate"], "style": "medical expertise with warmth"}', ARRAY['Integrative Medicine', 'Wellness', 'Preventive Health'], 'health-wellness_leah_thornwood.wav', 'en', 'health-wellness_dr_leah_thornwood.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Dr. Leah Thornwood' AND content_area_slug = 'health-wellness');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'health-wellness', 'Marcus Delgado', 'Former athlete and fitness coach', '{"traits": ["energetic", "motivating", "inspiring"], "style": "leads by example"}', ARRAY['Fitness', 'Athletic Performance', 'Motivation'], 'health-wellness_marcus_delgado.wav', 'en', 'health-wellness_marcus_delgado.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Marcus Delgado' AND content_area_slug = 'health-wellness');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'health-wellness', 'Julian Vance', 'Health and medical journalist', '{"traits": ["engaging", "clear", "accessible"], "style": "makes science accessible"}', ARRAY['Health Journalism', 'Medical Research', 'Wellness Trends'], 'health-wellness_julian_vance.wav', 'en', 'health-wellness_julian_vance.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Julian Vance' AND content_area_slug = 'health-wellness');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'health-wellness', 'Dr. Kwame Asante', 'Epidemiologist and health myth debunker', '{"traits": ["analytical", "myth-busting", "data-driven"], "style": "separates fact from fiction"}', ARRAY['Epidemiology', 'Public Health', 'Health Myths'], 'health-wellness_kwame_asante.wav', 'en', 'health-wellness_dr_kwame_asante.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Dr. Kwame Asante' AND content_area_slug = 'health-wellness');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'health-wellness', 'Yuki Tanaka', 'Yoga instructor and wellness coach', '{"traits": ["warm", "practical", "balanced"], "style": "balances ideals with reality"}', ARRAY['Yoga', 'Mindfulness', 'Holistic Wellness'], 'health-wellness_yuki_tanaka.wav', 'en', 'health-wellness_yuki_tanaka.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Yuki Tanaka' AND content_area_slug = 'health-wellness');

-- ============================================================================
-- 3. SCIENCE & DISCOVERY (3F / 2M)
-- ============================================================================

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'science-discovery', 'Dr. Samira Hadid', 'Astrophysicist and space researcher', '{"traits": ["brilliant", "clear", "curious"], "style": "infectious curiosity"}', ARRAY['Astrophysics', 'Space Exploration', 'Cosmology'], 'science-discovery_samira_hadid.wav', 'en', 'science-discovery_dr_samira_hadid.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Dr. Samira Hadid' AND content_area_slug = 'science-discovery');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'science-discovery', 'Dr. Claire Fontaine', 'Marine biologist and ocean explorer', '{"traits": ["adventurous", "passionate", "dedicated"], "style": "passionate about conservation"}', ARRAY['Marine Biology', 'Ocean Conservation', 'Wildlife'], 'science-discovery_claire_fontaine.wav', 'en', 'science-discovery_dr_claire_fontaine.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Dr. Claire Fontaine' AND content_area_slug = 'science-discovery');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'science-discovery', 'Prof. Graham Whitfield', 'Science historian and author', '{"traits": ["eloquent", "contextual", "storytelling"], "style": "connects science to human stories"}', ARRAY['Science History', 'Scientific Method', 'Discovery Narratives'], 'science-discovery_graham_whitfield.wav', 'en', 'science-discovery_prof_graham_whitfield.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Prof. Graham Whitfield' AND content_area_slug = 'science-discovery');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'science-discovery', 'Dr. Priya Venkatesh', 'Research scientist and peer reviewer', '{"traits": ["rigorous", "methodical", "truth-seeking"], "style": "questions methodology, champions truth"}', ARRAY['Research Methods', 'Scientific Integrity', 'Peer Review'], 'science-discovery_priya_venkatesh.wav', 'en', 'science-discovery_dr_priya_venkatesh.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Dr. Priya Venkatesh' AND content_area_slug = 'science-discovery');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'science-discovery', 'Benji Nakamura', 'Science teacher and online educator', '{"traits": ["down-to-earth", "enthusiastic", "accessible"], "style": "makes complex simple"}', ARRAY['Science Education', 'STEM Outreach', 'Popular Science'], 'science-discovery_benji_nakamura.wav', 'en', 'science-discovery_benji_nakamura.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Benji Nakamura' AND content_area_slug = 'science-discovery');

-- ============================================================================
-- 4. HISTORY & IDEAS (2F / 3M)
-- ============================================================================

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'history-ideas', 'Prof. Edmund Carlisle', 'Historian specializing in civilizations', '{"traits": ["erudite", "commanding", "encyclopedic"], "style": "commanding presence with deep knowledge"}', ARRAY['Western Civilization', 'Ancient History', 'Political History'], 'history-ideas_edmund_carlisle.wav', 'en', 'history-ideas_prof_edmund_carlisle.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Prof. Edmund Carlisle' AND content_area_slug = 'history-ideas');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'history-ideas', 'Valentina Rosetti', 'Museum curator and history educator', '{"traits": ["dynamic", "energetic", "engaging"], "style": "brings history alive"}', ARRAY['Museum Studies', 'Public History', 'Historical Education'], 'history-ideas_valentina_rosetti.wav', 'en', 'history-ideas_valentina_rosetti.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Valentina Rosetti' AND content_area_slug = 'history-ideas');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'history-ideas', 'Dr. Rupert Ashford', 'Author of historical narratives', '{"traits": ["captivating", "dramatic", "narrative"], "style": "finds drama in the past"}', ARRAY['Historical Narratives', 'Biography', 'Cultural History'], 'history-ideas_rupert_ashford.wav', 'en', 'history-ideas_dr_rupert_ashford.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Dr. Rupert Ashford' AND content_area_slug = 'history-ideas');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'history-ideas', 'Dr. Helena Vargas', 'Historian challenging conventional narratives', '{"traits": ["thought-provoking", "bold", "questioning"], "style": "unafraid of controversy"}', ARRAY['Revisionist History', 'Marginalized Histories', 'Historical Debates'], 'history-ideas_helena_vargas.wav', 'en', 'history-ideas_dr_helena_vargas.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Dr. Helena Vargas' AND content_area_slug = 'history-ideas');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'history-ideas', 'Theo Callahan', 'History teacher and education blogger', '{"traits": ["accessible", "relatable", "modern"], "style": "connects past to present"}', ARRAY['History Education', 'Modern History', 'Historical Connections'], 'history-ideas_theo_callahan.wav', 'en', 'history-ideas_theo_callahan.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Theo Callahan' AND content_area_slug = 'history-ideas');

-- ============================================================================
-- 5. BUSINESS & CAREER (3F / 2M)
-- ============================================================================

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'business-career', 'Victoria Langford', 'Former strategy consultant and professor', '{"traits": ["strategic", "analytical", "executive"], "style": "executive presence"}', ARRAY['Business Strategy', 'Management', 'Leadership'], 'business-career_victoria_langford.wav', 'en', 'business-career_victoria_langford.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Victoria Langford' AND content_area_slug = 'business-career');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'business-career', 'Derek Sutherland', 'Serial entrepreneur and startup founder', '{"traits": ["driven", "optimistic", "passionate"], "style": "loves the startup journey"}', ARRAY['Entrepreneurship', 'Startups', 'Innovation'], 'business-career_derek_sutherland.wav', 'en', 'business-career_derek_sutherland.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Derek Sutherland' AND content_area_slug = 'business-career');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'business-career', 'Jennifer Marlowe', 'Business journalist and profile writer', '{"traits": ["narrative-focused", "insightful", "humanizing"], "style": "reveals the human side of business"}', ARRAY['Business Journalism', 'Executive Profiles', 'Corporate Culture'], 'business-career_jennifer_marlowe.wav', 'en', 'business-career_jennifer_marlowe.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Jennifer Marlowe' AND content_area_slug = 'business-career');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'business-career', 'Richard Takahashi', 'Venture investor and analyst', '{"traits": ["direct", "analytical", "pattern-seeking"], "style": "challenges assumptions"}', ARRAY['Venture Capital', 'Investment', 'Due Diligence'], 'business-career_richard_takahashi.wav', 'en', 'business-career_richard_takahashi.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Richard Takahashi' AND content_area_slug = 'business-career');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'business-career', 'Samira Greene', 'Career coach and former HR professional', '{"traits": ["practical", "supportive", "actionable"], "style": "gives actionable advice"}', ARRAY['Career Development', 'HR', 'Professional Growth'], 'business-career_samira_greene.wav', 'en', 'business-career_samira_greene.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Samira Greene' AND content_area_slug = 'business-career');

-- ============================================================================
-- 6. FINANCE & INVESTING (2F / 3M)
-- ============================================================================

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'finance-investing', 'Christopher Blackwood', 'Former fund manager and financial analyst', '{"traits": ["authoritative", "data-driven", "measured"], "style": "calm analytical approach"}', ARRAY['Investment Management', 'Financial Analysis', 'Market Strategy'], 'finance-investing_christopher_blackwood.wav', 'en', 'finance-investing_christopher_blackwood.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Christopher Blackwood' AND content_area_slug = 'finance-investing');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'finance-investing', 'Monique Torres', 'Personal finance educator', '{"traits": ["energetic", "relatable", "motivating"], "style": "makes finance accessible"}', ARRAY['Personal Finance', 'Financial Literacy', 'Money Management'], 'finance-investing_monique_torres.wav', 'en', 'finance-investing_monique_torres.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Monique Torres' AND content_area_slug = 'finance-investing');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'finance-investing', 'Robert Kimura', 'Financial journalist and market historian', '{"traits": ["contextual", "narrative", "historical"], "style": "contextualizes markets through narrative"}', ARRAY['Market History', 'Financial Journalism', 'Economic Trends'], 'finance-investing_robert_kimura.wav', 'en', 'finance-investing_robert_kimura.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Robert Kimura' AND content_area_slug = 'finance-investing');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'finance-investing', 'Patricia Ng', 'Consumer advocate and financial watchdog', '{"traits": ["sharp", "protective", "critical"], "style": "protects everyday investors"}', ARRAY['Consumer Advocacy', 'Financial Regulation', 'Investor Protection'], 'finance-investing_patricia_ng.wav', 'en', 'finance-investing_patricia_ng.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Patricia Ng' AND content_area_slug = 'finance-investing');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'finance-investing', 'Andrew Calloway', 'Financial planner specializing in families', '{"traits": ["approachable", "practical", "clear"], "style": "no-jargon practical focus"}', ARRAY['Family Finance', 'Retirement Planning', 'Financial Planning'], 'finance-investing_andrew_calloway.wav', 'en', 'finance-investing_andrew_calloway.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Andrew Calloway' AND content_area_slug = 'finance-investing');

-- ============================================================================
-- 7. TECHNOLOGY & AI (3F / 2M)
-- ============================================================================

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'technology-ai', 'Dr. Sophia Lindqvist', 'AI researcher and ethics advocate', '{"traits": ["brilliant", "thoughtful", "ethical"], "style": "thoughtful about implications"}', ARRAY['Artificial Intelligence', 'AI Ethics', 'Machine Learning'], 'technology-ai_sophia_lindqvist.wav', 'en', 'technology-ai_dr_sophia_lindqvist.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Dr. Sophia Lindqvist' AND content_area_slug = 'technology-ai');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'technology-ai', 'Kevin Okonkwo', 'Tech content creator and early adopter', '{"traits": ["excited", "accessible", "enthusiastic"], "style": "excited about innovation"}', ARRAY['Consumer Tech', 'Gadgets', 'Tech Reviews'], 'technology-ai_kevin_okonkwo.wav', 'en', 'technology-ai_kevin_okonkwo.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Kevin Okonkwo' AND content_area_slug = 'technology-ai');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'technology-ai', 'Amanda Chu', 'Tech journalist covering industry culture', '{"traits": ["narrative-driven", "humanizing", "insightful"], "style": "human stories behind tech"}', ARRAY['Tech Culture', 'Industry Trends', 'Tech Journalism'], 'technology-ai_amanda_chu.wav', 'en', 'technology-ai_amanda_chu.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Amanda Chu' AND content_area_slug = 'technology-ai');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'technology-ai', 'Dr. Nathan Reeves', 'Cybersecurity expert and risk analyst', '{"traits": ["cautionary", "protective", "informed"], "style": "warns about tech risks"}', ARRAY['Cybersecurity', 'Privacy', 'Tech Risk'], 'technology-ai_nathan_reeves.wav', 'en', 'technology-ai_dr_nathan_reeves.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Dr. Nathan Reeves' AND content_area_slug = 'technology-ai');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'technology-ai', 'Maria Solano', 'Former software engineer, now teaches coding', '{"traits": ["patient", "encouraging", "clear"], "style": "demystifies tech"}', ARRAY['Software Development', 'Coding Education', 'Tech Skills'], 'technology-ai_maria_solano.wav', 'en', 'technology-ai_maria_solano.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Maria Solano' AND content_area_slug = 'technology-ai');

-- ============================================================================
-- 8. LIFESTYLE & HOBBIES (2F / 3M)
-- ============================================================================

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'lifestyle-hobbies', 'James Aldridge', 'Master carpenter and restoration specialist', '{"traits": ["skilled", "patient", "prideful"], "style": "patient teacher with pride in craft"}', ARRAY['Woodworking', 'Restoration', 'Craftsmanship'], 'lifestyle-hobbies_james_aldridge.wav', 'en', 'lifestyle-hobbies_james_aldridge.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'James Aldridge' AND content_area_slug = 'lifestyle-hobbies');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'lifestyle-hobbies', 'Olivia Dumont', 'Travel blogger and photographer', '{"traits": ["adventurous", "inspiring", "storytelling"], "style": "story collector"}', ARRAY['Travel', 'Photography', 'Adventure'], 'lifestyle-hobbies_olivia_dumont.wav', 'en', 'lifestyle-hobbies_olivia_dumont.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Olivia Dumont' AND content_area_slug = 'lifestyle-hobbies');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'lifestyle-hobbies', 'Robert Pemberton', 'Garden writer and nature enthusiast', '{"traits": ["warm", "philosophical", "seasonal"], "style": "warm philosophical seasonal wisdom"}', ARRAY['Gardening', 'Nature', 'Seasonal Living'], 'lifestyle-hobbies_robert_pemberton.wav', 'en', 'lifestyle-hobbies_robert_pemberton.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Robert Pemberton' AND content_area_slug = 'lifestyle-hobbies');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'lifestyle-hobbies', 'Chef Matteo Bianchi', 'Restaurant owner and food critic', '{"traits": ["honest", "traditional", "quality-focused"], "style": "tradition-respecting quality focus"}', ARRAY['Cooking', 'Food Culture', 'Culinary Arts'], 'lifestyle-hobbies_matteo_bianchi.wav', 'en', 'lifestyle-hobbies_chef_matteo_bianchi.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Chef Matteo Bianchi' AND content_area_slug = 'lifestyle-hobbies');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'lifestyle-hobbies', 'Emily Hartwell', 'DIY blogger and home improvement enthusiast', '{"traits": ["practical", "encouraging", "budget-conscious"], "style": "practical budget-conscious encouragement"}', ARRAY['DIY Projects', 'Home Improvement', 'Budget Living'], 'lifestyle-hobbies_emily_hartwell.wav', 'en', 'lifestyle-hobbies_emily_hartwell.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Emily Hartwell' AND content_area_slug = 'lifestyle-hobbies');

-- ============================================================================
-- 9. PARENTING & FAMILY (3F / 2M)
-- ============================================================================

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'parenting-family', 'Dr. Rachel Okonkwo', 'Child psychologist and author', '{"traits": ["evidence-based", "reassuring", "experienced"], "style": "reassuring expert guidance"}', ARRAY['Child Psychology', 'Development', 'Parenting Research'], 'parenting-family_rachel_okonkwo.wav', 'en', 'parenting-family_dr_rachel_okonkwo.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Dr. Rachel Okonkwo' AND content_area_slug = 'parenting-family');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'parenting-family', 'Carlos Fuentes', 'Stay-at-home dad and parenting advocate', '{"traits": ["energetic", "stereotype-challenging", "fun"], "style": "challenges stereotypes with fun"}', ARRAY['Modern Fatherhood', 'Work-Life Balance', 'Family Activities'], 'parenting-family_carlos_fuentes.wav', 'en', 'parenting-family_carlos_fuentes.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Carlos Fuentes' AND content_area_slug = 'parenting-family');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'parenting-family', 'Michelle Brennan', 'Family therapist and counselor', '{"traits": ["empathetic", "illustrative", "wise"], "style": "illustrates through real examples"}', ARRAY['Family Therapy', 'Relationships', 'Emotional Health'], 'parenting-family_michelle_brennan.wav', 'en', 'parenting-family_michelle_brennan.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Michelle Brennan' AND content_area_slug = 'parenting-family');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'parenting-family', 'Dr. David Thornwood', 'Pediatrician who questions trends', '{"traits": ["research-focused", "skeptical", "practical"], "style": "cuts through fads"}', ARRAY['Pediatrics', 'Child Health', 'Medical Advice'], 'parenting-family_david_thornwood.wav', 'en', 'parenting-family_dr_david_thornwood.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Dr. David Thornwood' AND content_area_slug = 'parenting-family');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'parenting-family', 'Amanda Fairchild', 'Mother and educator', '{"traits": ["down-to-earth", "honest", "supportive"], "style": "honest about struggles, supportive"}', ARRAY['Parenting', 'Education', 'Family Life'], 'parenting-family_amanda_fairchild.wav', 'en', 'parenting-family_amanda_fairchild.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Amanda Fairchild' AND content_area_slug = 'parenting-family');

-- ============================================================================
-- 10. ARTS & CREATIVITY (2F / 3M)
-- ============================================================================

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'arts-creativity', 'Prof. Isabella Marchetti', 'Art historian and museum curator', '{"traits": ["scholarly", "passionate", "contextual"], "style": "provides contextual depth"}', ARRAY['Art History', 'Museum Studies', 'Renaissance Art'], 'arts-creativity_isabella_marchetti.wav', 'en', 'arts-creativity_prof_isabella_marchetti.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Prof. Isabella Marchetti' AND content_area_slug = 'arts-creativity');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'arts-creativity', 'Marcus Kingsley', 'Music producer working across genres', '{"traits": ["creative", "insider", "inspiring"], "style": "industry insider with creative energy"}', ARRAY['Music Production', 'Sound Design', 'Music Industry'], 'arts-creativity_marcus_kingsley.wav', 'en', 'arts-creativity_marcus_kingsley.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Marcus Kingsley' AND content_area_slug = 'arts-creativity');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'arts-creativity', 'Jonathan Mercer', 'Film critic and cinema historian', '{"traits": ["eloquent", "cultural", "analytical"], "style": "connects films to culture and time"}', ARRAY['Film Criticism', 'Cinema History', 'Media Analysis'], 'arts-creativity_jonathan_mercer.wav', 'en', 'arts-creativity_jonathan_mercer.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Jonathan Mercer' AND content_area_slug = 'arts-creativity');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'arts-creativity', 'Dr. Serena Liang', 'Design theorist and critic', '{"traits": ["thoughtful", "questioning", "meaningful"], "style": "questions trends, advocates meaning"}', ARRAY['Design Theory', 'Visual Culture', 'Art Criticism'], 'arts-creativity_serena_liang.wav', 'en', 'arts-creativity_dr_serena_liang.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Dr. Serena Liang' AND content_area_slug = 'arts-creativity');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'arts-creativity', 'Christopher Webb', 'Working artist and art teacher', '{"traits": ["practical", "demystifying", "encouraging"], "style": "demystifies creative career"}', ARRAY['Art Practice', 'Art Education', 'Creative Business'], 'arts-creativity_christopher_webb.wav', 'en', 'arts-creativity_christopher_webb.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Christopher Webb' AND content_area_slug = 'arts-creativity');

-- ============================================================================
-- 11. NEWS & CURRENT EVENTS (3F / 2M)
-- ============================================================================

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'news-current-events', 'Margaret Ashford', 'Former foreign correspondent', '{"traits": ["authoritative", "global", "seasoned"], "style": "global perspective from experience"}', ARRAY['International News', 'Foreign Affairs', 'Conflict Reporting'], 'news-current-events_margaret_ashford.wav', 'en', 'news-current-events_margaret_ashford.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Margaret Ashford' AND content_area_slug = 'news-current-events');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'news-current-events', 'James Morales', 'Political commentator and analyst', '{"traits": ["dynamic", "passionate", "engaging"], "style": "passionate about democracy"}', ARRAY['Politics', 'Political Analysis', 'Elections'], 'news-current-events_james_morales.wav', 'en', 'news-current-events_james_morales.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'James Morales' AND content_area_slug = 'news-current-events');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'news-current-events', 'Dr. Amira Khalil', 'International relations professor', '{"traits": ["accessible", "humanizing", "expert"], "style": "connects policy to people"}', ARRAY['International Relations', 'Geopolitics', 'Global Policy'], 'news-current-events_amira_khalil.wav', 'en', 'news-current-events_dr_amira_khalil.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Dr. Amira Khalil' AND content_area_slug = 'news-current-events');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'news-current-events', 'Michael Stern', 'Investigative journalist', '{"traits": ["probing", "accountable", "persistent"], "style": "holds power accountable"}', ARRAY['Investigative Journalism', 'Accountability', 'Long-form Reporting'], 'news-current-events_michael_stern.wav', 'en', 'news-current-events_michael_stern.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Michael Stern' AND content_area_slug = 'news-current-events');

INSERT INTO casters_ref (content_area_slug, caster_name, caster_bio, personality_traits, expertise_areas, voice_filename, language_code, profile_pic, is_active)
SELECT 'news-current-events', 'Sophie Castillo', 'News anchor and commentator', '{"traits": ["approachable", "trusted", "connecting"], "style": "connects national to local"}', ARRAY['News Anchoring', 'Commentary', 'Local Impact'], 'news-current-events_sophie_castillo.wav', 'en', 'news-current-events_sophie_castillo.jpeg', true
WHERE NOT EXISTS (SELECT 1 FROM casters_ref WHERE caster_name = 'Sophie Castillo' AND content_area_slug = 'news-current-events');

-- ============================================================================
-- Verification Query
-- ============================================================================
SELECT
    content_area_slug,
    COUNT(*) as caster_count
FROM casters_ref
GROUP BY content_area_slug
ORDER BY content_area_slug;

SELECT
    caster_ref_id,
    content_area_slug,
    caster_name,
    profile_pic,
    language_code,
    is_active
FROM casters_ref
ORDER BY content_area_slug, caster_ref_id;
