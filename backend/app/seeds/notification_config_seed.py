"""
Notification Config Seed File.

Seeds the podforger_config table with notification-related configuration.

This seed file is IDEMPOTENT - safe to run multiple times.
"""

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def seed_notification_config(db_session: AsyncSession) -> None:
    """
    Seed podforger_config table with notification configuration.

    Uses ON CONFLICT DO UPDATE for idempotence - can safely run multiple times.

    Args:
        db_session: SQLAlchemy async session
    """

    # F097: Episode Completion Notifications Configuration
    await db_session.execute(
        text("""
            INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable)
            VALUES
              ('notifications', 'episode_complete_email_daily_limit', '5', 'integer',
               'Maximum number of episode completion emails a user can receive per day', true)
            ON CONFLICT (module, config_key) DO UPDATE
              SET config_value = EXCLUDED.config_value,
                  value_type = EXCLUDED.value_type,
                  description = EXCLUDED.description,
                  is_editable = EXCLUDED.is_editable
        """)
    )

    await db_session.commit()
