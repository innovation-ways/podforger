-- F085: Default TTS provider configuration
-- Idempotent: Uses ON CONFLICT to handle re-runs
-- Created: 2025-12-07
-- See: docs/design/DD-F085-Multiple-TTS-Support.md

-- Insert default TTS provider config
-- This allows the admin to configure which TTS provider new podcasts should use
INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable)
VALUES
    ('tts', 'default_provider', 'chatterbox', 'string',
     'Default TTS provider for new podcasts. Valid values: vibevoice, chatterbox, elevenlabs, openai, azure, custom',
     true)
ON CONFLICT (module, config_key) DO UPDATE SET
    description = EXCLUDED.description,
    updated_date = NOW();

-- Verify seed data
SELECT module, config_key, config_value, value_type, description
FROM podforger_config
WHERE module = 'tts';
