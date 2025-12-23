# F097 Backend Implementation Prompt

**Feature**: Episode Completion Notifications
**Workflow**: Workflow B - Fast Track
**Design Document**: `docs/design/DD-F097-Episode-Notifications.md`

---

## Overview

You are implementing the backend portion of F097: Episode Completion Notifications. This feature notifies users when their podcast episodes finish generating.

**Key Requirements**:
1. Create in-app notifications for ALL users when episodes complete
2. Send email notifications ONLY to paid subscribers with preference enabled
3. Enforce rate limiting on email notifications (configurable, default 5/day)
4. Integrate into episode completion flow in `audio_tasks.py`

---

## Prerequisites

Before starting, verify:
- [ ] Read the design document: `docs/design/DD-F097-Episode-Notifications.md`
- [ ] Read existing notification service: `backend/app/services/user_notification_service.py`
- [ ] Read existing Brevo service: `backend/app/services/brevo_email_service.py`
- [ ] Read tier service: `backend/app/services/tier_service.py`
- [ ] Read audio tasks: `backend/app/tasks/audio_tasks.py`
- [ ] Understand the `podforger_config` table structure

---

## TDD Implementation Order

Follow strict **RED-GREEN-REFACTOR** cycle. Write tests BEFORE implementation.

### Phase 1: Unit Tests First (RED)

Create test file: `backend/tests/unit/services/test_episode_notification_service.py`

```python
"""
Unit tests for EpisodeNotificationService

Test coverage requirements:
- In-app notification creation
- Email eligibility checks (tier, preference, rate limit)
- Rate limit counting
- Config retrieval
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, UTC

# Import after creating the service
# from app.services.episode_notification_service import EpisodeNotificationService


class TestEpisodeNotificationService:
    """Tests for EpisodeNotificationService"""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session"""
        return AsyncMock()

    @pytest.fixture
    def mock_notification_service(self):
        """Create mock UserNotificationService"""
        mock = AsyncMock()
        mock.create_episode_completed_notification = AsyncMock(return_value={
            "notification_id": 1,
            "notification_type": "episode_completed",
        })
        return mock

    @pytest.fixture
    def mock_brevo_service(self):
        """Create mock BrevoEmailService"""
        mock = MagicMock()
        mock.send_episode_completed_email = AsyncMock(return_value=True)
        return mock

    @pytest.fixture
    def mock_tier_service(self):
        """Create mock TierService"""
        mock = AsyncMock()
        mock.get_user_tier = AsyncMock(return_value="pro")
        return mock

    # Test 1: In-app notification always created
    @pytest.mark.asyncio
    async def test_in_app_notification_always_created(
        self, mock_db, mock_notification_service, mock_brevo_service, mock_tier_service
    ):
        """Test that in-app notification is created for all users"""
        # This test should FAIL initially (RED)
        pass  # Implement after service exists

    # Test 2: Email sent for paid user with preference enabled
    @pytest.mark.asyncio
    async def test_email_sent_for_paid_user_with_preference(
        self, mock_db, mock_notification_service, mock_brevo_service, mock_tier_service
    ):
        """Test email is sent when user is paid and has preference enabled"""
        pass

    # Test 3: No email for free user
    @pytest.mark.asyncio
    async def test_no_email_for_free_user(
        self, mock_db, mock_notification_service, mock_brevo_service, mock_tier_service
    ):
        """Test that free tier users don't receive emails"""
        mock_tier_service.get_user_tier.return_value = "free"
        # Email should NOT be sent
        pass

    # Test 4: No email when preference disabled
    @pytest.mark.asyncio
    async def test_no_email_when_preference_disabled(
        self, mock_db, mock_notification_service, mock_brevo_service, mock_tier_service
    ):
        """Test that email is not sent when user preference is disabled"""
        pass

    # Test 5: Rate limiting - under limit
    @pytest.mark.asyncio
    async def test_email_sent_under_rate_limit(
        self, mock_db, mock_notification_service, mock_brevo_service, mock_tier_service
    ):
        """Test email is sent when under daily rate limit"""
        pass

    # Test 6: Rate limiting - at limit
    @pytest.mark.asyncio
    async def test_email_blocked_at_rate_limit(
        self, mock_db, mock_notification_service, mock_brevo_service, mock_tier_service
    ):
        """Test email is blocked when at daily rate limit"""
        pass

    # Test 7: Config value retrieval
    @pytest.mark.asyncio
    async def test_get_email_daily_limit_default(self, mock_db):
        """Test default daily limit is 5 when config missing"""
        pass

    # Test 8: Graceful error handling
    @pytest.mark.asyncio
    async def test_notification_created_even_if_email_fails(
        self, mock_db, mock_notification_service, mock_brevo_service, mock_tier_service
    ):
        """Test in-app notification created even if email sending fails"""
        mock_brevo_service.send_episode_completed_email.side_effect = Exception("Brevo error")
        pass
```

Add tests to: `backend/tests/unit/services/test_brevo_email_service.py`

```python
class TestBrevoEpisodeCompletedEmail:
    """Tests for episode completed email functionality"""

    @pytest.mark.asyncio
    async def test_send_episode_completed_email_success(self):
        """Test successful email sending"""
        pass

    @pytest.mark.asyncio
    async def test_episode_completed_email_template_content(self):
        """Test email template contains correct content"""
        pass

    @pytest.mark.asyncio
    async def test_episode_completed_email_sanitizes_html(self):
        """Test that podcast/episode titles are HTML-escaped"""
        pass
```

---

### Phase 2: Seed Data

Create seed file: `database/seed/020_f097_episode_notification_config.sql`

```sql
-- F097: Episode Completion Notifications Configuration
-- Description: Configuration values for episode completion notification rate limiting
-- Idempotent: Can be run multiple times safely

INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable)
VALUES
  ('notifications', 'episode_complete_email_daily_limit', '5', 'integer',
   'Maximum number of episode completion emails a user can receive per day', true)
ON CONFLICT (module, config_key) DO UPDATE
  SET config_value = EXCLUDED.config_value,
      value_type = EXCLUDED.value_type,
      description = EXCLUDED.description,
      is_editable = EXCLUDED.is_editable;
```

Test the seed:
```bash
psql -U podforger -d podforger < database/seed/020_f097_episode_notification_config.sql
```

---

### Phase 3: Implementation (GREEN)

#### Step 1: Create EpisodeNotificationService

Create: `backend/app/services/episode_notification_service.py`

Follow the implementation in the design document Section 8.1.1. Key points:
- Constructor takes `db: AsyncSession`
- `notify_episode_completed()` is the main public method
- Private helpers for user fetching, config retrieval, rate limit counting
- Return dict with `notification_created`, `email_sent`, `email_skipped_reason`

#### Step 2: Add Email Method to BrevoEmailService

Modify: `backend/app/services/brevo_email_service.py`

Add the `send_episode_completed_email()` method and `_get_episode_completed_template()` helper.

Key points:
- HTML escape all user-provided content (podcast title, episode title, first name)
- Use existing `_send_email()` internal method
- Event type: `"episode_completed_email_sent"`
- Include "Listen Now" CTA button
- Include link to manage notification preferences

#### Step 3: Hook into Audio Tasks

Modify: `backend/app/tasks/audio_tasks.py`

In `execute_full_audio_pipeline()`, after the episode state transitions to COMPLETED:

```python
# F097: Send notifications on episode completion
try:
    from app.services.episode_notification_service import EpisodeNotificationService

    # Re-fetch episode with podcast relationship
    stmt = select(Episode).options(selectinload(Episode.podcast)).where(Episode.episode_id == episode_id)
    result = await session.execute(stmt)
    episode = result.scalar_one_or_none()

    if episode and episode.podcast:
        notification_service = EpisodeNotificationService(session)
        notification_result = await notification_service.notify_episode_completed(
            user_id=episode.podcast.user_id,
            podcast_id=episode.podcast_id,
            podcast_title=episode.podcast.title,
            episode_id=episode_id,
            episode_title=episode.title,
        )
        logger.info(
            "Episode completion notification sent",
            episode_id=episode_id,
            notification_result=notification_result,
        )
except Exception as e:
    # Don't fail the audio task if notification fails
    logger.error(
        "Failed to send episode completion notification",
        episode_id=episode_id,
        error=str(e),
    )
```

**CRITICAL**: Wrap in try/except - notification failure should NOT cause audio task to fail.

---

### Phase 4: Integration Tests

Create: `backend/tests/integration/services/test_episode_notification_integration.py`

```python
"""
Integration tests for episode notification service.

Tests against real database to verify:
- Notification creation
- Rate limit tracking
- Config retrieval
- Tier service integration
"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.episode_notification_service import EpisodeNotificationService
from app.models.user import User
from app.models.user_preference import UserPreference
from app.models.subscription import Subscription


@pytest.mark.integration
class TestEpisodeNotificationIntegration:
    """Integration tests for EpisodeNotificationService"""

    @pytest.fixture
    async def pro_user(self, db_session: AsyncSession):
        """Create a pro user for testing"""
        # Create user, preferences, and subscription
        pass

    @pytest.fixture
    async def free_user(self, db_session: AsyncSession):
        """Create a free user for testing"""
        pass

    @pytest.mark.asyncio
    async def test_full_notification_flow_pro_user(
        self, db_session: AsyncSession, pro_user
    ):
        """Test complete notification flow for pro user"""
        pass

    @pytest.mark.asyncio
    async def test_rate_limit_tracking_persists(
        self, db_session: AsyncSession, pro_user
    ):
        """Test that rate limit count is tracked in database"""
        pass
```

---

### Phase 5: Verify Tests Pass (REFACTOR)

Run all tests:
```bash
# Unit tests
pytest backend/tests/unit/services/test_episode_notification_service.py -v

# Integration tests
pytest backend/tests/integration/services/test_episode_notification_integration.py -v

# Coverage check
pytest --cov=backend/app/services/episode_notification_service --cov-report=term-missing
```

Target: 85%+ coverage

---

## Files to Create/Modify

| File | Action | Description |
|------|--------|-------------|
| `database/seed/020_f097_episode_notification_config.sql` | CREATE | Seed config for rate limit |
| `backend/app/services/episode_notification_service.py` | CREATE | New notification orchestration service |
| `backend/app/services/brevo_email_service.py` | MODIFY | Add episode completed email method |
| `backend/app/tasks/audio_tasks.py` | MODIFY | Hook notification on episode completion |
| `backend/tests/unit/services/test_episode_notification_service.py` | CREATE | Unit tests |
| `backend/tests/unit/services/test_brevo_email_service.py` | MODIFY | Add email template tests |
| `backend/tests/integration/services/test_episode_notification_integration.py` | CREATE | Integration tests |

---

## Verification Checklist

Before marking implementation complete:

- [ ] Seed file created and tested
- [ ] EpisodeNotificationService created with all methods
- [ ] Brevo email method added with HTML template
- [ ] Audio tasks hook implemented with try/except
- [ ] All unit tests written and passing
- [ ] All integration tests written and passing
- [ ] Test coverage >= 85%
- [ ] `ruff check backend/` passes
- [ ] `mypy backend/` passes (or acceptable type errors)
- [ ] Manual test: Generate episode and verify notification appears
- [ ] Manual test: Check email received (if pro user)

---

## Common Pitfalls to Avoid

1. **Don't block audio task on notification failure** - Always wrap in try/except
2. **Don't forget HTML escaping** - User content in emails must be escaped
3. **Don't hardcode rate limit** - Must read from `podforger_config`
4. **Don't forget to track emails** - Use `email_verification_events` table
5. **Don't skip tier check** - Free users must NOT receive emails

---

## Expected Output

After implementation, generate report: `docs/reports/F097-backend-implementation-report.md`

Include:
- Files created/modified
- Test coverage percentage
- Any deviations from design
- Manual testing results
- Known issues or limitations

---

**Document End**
