-- F093: Episode Segment Enhancement - Research Configuration
-- Description: Minimum relevance score for displaying topic search results
-- Idempotent: Can be run multiple times safely

INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable)
VALUES (
    'research',
    'research_min_relevance',
    '75',
    'integer',
    'Minimum relevance score (0-100) for topic search results to be displayed as references. Results below this threshold are filtered out.',
    true
)
ON CONFLICT (module, config_key) DO UPDATE
SET
    config_value = EXCLUDED.config_value,
    value_type = EXCLUDED.value_type,
    description = EXCLUDED.description,
    updated_date = CURRENT_TIMESTAMP;
