-- F097: Episode Completion Notifications Configuration
-- Description: Configuration values for episode completion notification rate limiting
-- Idempotent: Can be run multiple times safely

-- Rate limit for episode completion emails per user per day
INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable)
VALUES
  ('notifications', 'episode_complete_email_daily_limit', '5', 'integer',
   'Maximum number of episode completion emails a user can receive per day', true)
ON CONFLICT (module, config_key) DO UPDATE
  SET config_value = EXCLUDED.config_value,
      value_type = EXCLUDED.value_type,
      description = EXCLUDED.description,
      is_editable = EXCLUDED.is_editable;
