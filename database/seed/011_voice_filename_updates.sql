-- ============================================================================
-- 011_voice_filename_updates.sql - Update casters with generated voice files
-- ============================================================================
-- Purpose: Updates voice_filename field after generating samples with Edge TTS
-- Run AFTER: generate_voice_samples.py has created the .wav files
-- Dependencies: casters_ref table populated (003_casters_reference.sql)
-- Note: Copy generated .wav files to your TTS reference voices directory first
-- ============================================================================

-- Society & Culture
UPDATE casters_ref SET voice_filename = 'society-culture_nadia_hollister.wav' WHERE caster_name = 'Dr. Nadia Hollister';
UPDATE casters_ref SET voice_filename = 'society-culture_dante_okafor.wav' WHERE caster_name = 'Dante Okafor';
UPDATE casters_ref SET voice_filename = 'society-culture_evelyn_brightwell.wav' WHERE caster_name = 'Evelyn Brightwell';
UPDATE casters_ref SET voice_filename = 'society-culture_simon_kravitz.wav' WHERE caster_name = 'Simon Kravitz';
UPDATE casters_ref SET voice_filename = 'society-culture_aaliyah_winters.wav' WHERE caster_name = 'Aaliyah Winters';

-- Health & Wellness
UPDATE casters_ref SET voice_filename = 'health-wellness_leah_thornwood.wav' WHERE caster_name = 'Dr. Leah Thornwood';
UPDATE casters_ref SET voice_filename = 'health-wellness_marcus_delgado.wav' WHERE caster_name = 'Marcus Delgado';
UPDATE casters_ref SET voice_filename = 'health-wellness_julian_vance.wav' WHERE caster_name = 'Julian Vance';
UPDATE casters_ref SET voice_filename = 'health-wellness_kwame_asante.wav' WHERE caster_name = 'Dr. Kwame Asante';
UPDATE casters_ref SET voice_filename = 'health-wellness_yuki_tanaka.wav' WHERE caster_name = 'Yuki Tanaka';

-- Science & Discovery
UPDATE casters_ref SET voice_filename = 'science-discovery_samira_hadid.wav' WHERE caster_name = 'Dr. Samira Hadid';
UPDATE casters_ref SET voice_filename = 'science-discovery_claire_fontaine.wav' WHERE caster_name = 'Dr. Claire Fontaine';
UPDATE casters_ref SET voice_filename = 'science-discovery_graham_whitfield.wav' WHERE caster_name = 'Prof. Graham Whitfield';
UPDATE casters_ref SET voice_filename = 'science-discovery_priya_venkatesh.wav' WHERE caster_name = 'Dr. Priya Venkatesh';
UPDATE casters_ref SET voice_filename = 'science-discovery_benji_nakamura.wav' WHERE caster_name = 'Benji Nakamura';

-- History & Ideas
UPDATE casters_ref SET voice_filename = 'history-ideas_edmund_carlisle.wav' WHERE caster_name = 'Prof. Edmund Carlisle';
UPDATE casters_ref SET voice_filename = 'history-ideas_valentina_rosetti.wav' WHERE caster_name = 'Valentina Rosetti';
UPDATE casters_ref SET voice_filename = 'history-ideas_rupert_ashford.wav' WHERE caster_name = 'Dr. Rupert Ashford';
UPDATE casters_ref SET voice_filename = 'history-ideas_helena_vargas.wav' WHERE caster_name = 'Dr. Helena Vargas';
UPDATE casters_ref SET voice_filename = 'history-ideas_theo_callahan.wav' WHERE caster_name = 'Theo Callahan';

-- Business & Career
UPDATE casters_ref SET voice_filename = 'business-career_victoria_langford.wav' WHERE caster_name = 'Victoria Langford';
UPDATE casters_ref SET voice_filename = 'business-career_derek_sutherland.wav' WHERE caster_name = 'Derek Sutherland';
UPDATE casters_ref SET voice_filename = 'business-career_jennifer_marlowe.wav' WHERE caster_name = 'Jennifer Marlowe';
UPDATE casters_ref SET voice_filename = 'business-career_richard_takahashi.wav' WHERE caster_name = 'Richard Takahashi';
UPDATE casters_ref SET voice_filename = 'business-career_samira_greene.wav' WHERE caster_name = 'Samira Greene';

-- Finance & Investing
UPDATE casters_ref SET voice_filename = 'finance-investing_christopher_blackwood.wav' WHERE caster_name = 'Christopher Blackwood';
UPDATE casters_ref SET voice_filename = 'finance-investing_monique_torres.wav' WHERE caster_name = 'Monique Torres';
UPDATE casters_ref SET voice_filename = 'finance-investing_robert_kimura.wav' WHERE caster_name = 'Robert Kimura';
UPDATE casters_ref SET voice_filename = 'finance-investing_patricia_ng.wav' WHERE caster_name = 'Patricia Ng';
UPDATE casters_ref SET voice_filename = 'finance-investing_andrew_calloway.wav' WHERE caster_name = 'Andrew Calloway';

-- Technology & AI
UPDATE casters_ref SET voice_filename = 'technology-ai_sophia_lindqvist.wav' WHERE caster_name = 'Dr. Sophia Lindqvist';
UPDATE casters_ref SET voice_filename = 'technology-ai_kevin_okonkwo.wav' WHERE caster_name = 'Kevin Okonkwo';
UPDATE casters_ref SET voice_filename = 'technology-ai_amanda_chu.wav' WHERE caster_name = 'Amanda Chu';
UPDATE casters_ref SET voice_filename = 'technology-ai_nathan_reeves.wav' WHERE caster_name = 'Dr. Nathan Reeves';
UPDATE casters_ref SET voice_filename = 'technology-ai_maria_solano.wav' WHERE caster_name = 'Maria Solano';

-- Lifestyle & Hobbies
UPDATE casters_ref SET voice_filename = 'lifestyle-hobbies_james_aldridge.wav' WHERE caster_name = 'James Aldridge';
UPDATE casters_ref SET voice_filename = 'lifestyle-hobbies_olivia_dumont.wav' WHERE caster_name = 'Olivia Dumont';
UPDATE casters_ref SET voice_filename = 'lifestyle-hobbies_robert_pemberton.wav' WHERE caster_name = 'Robert Pemberton';
UPDATE casters_ref SET voice_filename = 'lifestyle-hobbies_matteo_bianchi.wav' WHERE caster_name = 'Chef Matteo Bianchi';
UPDATE casters_ref SET voice_filename = 'lifestyle-hobbies_emily_hartwell.wav' WHERE caster_name = 'Emily Hartwell';

-- Parenting & Family
UPDATE casters_ref SET voice_filename = 'parenting-family_rachel_okonkwo.wav' WHERE caster_name = 'Dr. Rachel Okonkwo';
UPDATE casters_ref SET voice_filename = 'parenting-family_carlos_fuentes.wav' WHERE caster_name = 'Carlos Fuentes';
UPDATE casters_ref SET voice_filename = 'parenting-family_michelle_brennan.wav' WHERE caster_name = 'Michelle Brennan';
UPDATE casters_ref SET voice_filename = 'parenting-family_david_thornwood.wav' WHERE caster_name = 'Dr. David Thornwood';
UPDATE casters_ref SET voice_filename = 'parenting-family_amanda_fairchild.wav' WHERE caster_name = 'Amanda Fairchild';

-- Arts & Creativity
UPDATE casters_ref SET voice_filename = 'arts-creativity_isabella_marchetti.wav' WHERE caster_name = 'Prof. Isabella Marchetti';
UPDATE casters_ref SET voice_filename = 'arts-creativity_marcus_kingsley.wav' WHERE caster_name = 'Marcus Kingsley';
UPDATE casters_ref SET voice_filename = 'arts-creativity_jonathan_mercer.wav' WHERE caster_name = 'Jonathan Mercer';
UPDATE casters_ref SET voice_filename = 'arts-creativity_serena_liang.wav' WHERE caster_name = 'Dr. Serena Liang';
UPDATE casters_ref SET voice_filename = 'arts-creativity_christopher_webb.wav' WHERE caster_name = 'Christopher Webb';

-- News & Current Events
UPDATE casters_ref SET voice_filename = 'news-current-events_margaret_ashford.wav' WHERE caster_name = 'Margaret Ashford';
UPDATE casters_ref SET voice_filename = 'news-current-events_james_morales.wav' WHERE caster_name = 'James Morales';
UPDATE casters_ref SET voice_filename = 'news-current-events_amira_khalil.wav' WHERE caster_name = 'Dr. Amira Khalil';
UPDATE casters_ref SET voice_filename = 'news-current-events_michael_stern.wav' WHERE caster_name = 'Michael Stern';
UPDATE casters_ref SET voice_filename = 'news-current-events_sophie_castillo.wav' WHERE caster_name = 'Sophie Castillo';

-- ============================================================================
-- Verification Query
-- ============================================================================
SELECT
    content_area_slug,
    caster_name,
    voice_filename,
    CASE
        WHEN voice_filename LIKE '%.wav' THEN 'OK'
        ELSE 'MISSING'
    END as status
FROM casters_ref
ORDER BY content_area_slug, caster_name;
