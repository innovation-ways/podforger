# Implementation Prompt: F043-Part2 - Weekly Newsletter Generation & Delivery

**Feature**: F043-Part2 - Weekly Newsletter Generation & Delivery
**Design Document**: `docs/design/F043-Part2-Newsletter-Generation.md`
**Developer Agent**: TDD/Backend Developer
**Estimated Effort**: 2-3 days
**Prerequisites**: F043-Part1 must be complete (email infrastructure)

---

## Your Mission

You are implementing the weekly newsletter system for PodForger. This includes automatic newsletter generation, scheduled task integration, and admin endpoints for testing/preview.

**CRITICAL**: Follow **strict TDD (Test-Driven Development)** discipline:
1. **🔴 RED**: Write failing tests FIRST
2. **🟢 GREEN**: Write minimal code to pass tests
3. **🔵 REFACTOR**: Clean up code while keeping tests green

---

## Prerequisites

Before you begin, verify:
- [ ] F043-Part1 complete (email service exists)
- [ ] Read `docs/design/F043-Part2-Newsletter-Generation.md` completely
- [ ] Read `docs/AI_DEVELOPMENT_GUIDELINE.md` for TDD workflow
- [ ] Read `CLAUDE.md` for project conventions
- [ ] Database has `email_logs` table (Part 1)
- [ ] Email service working (can send test email)

---

## Implementation Steps

### STEP 1: Newsletter Service Core (TDD Required)

#### 1.1 Write Newsletter Service Tests FIRST (🔴 RED)

Create `backend/tests/unit/services/test_newsletter_service.py`:

```python
import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, Mock, patch
from app.services.newsletter_service import NewsletterService
from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.user import User

@pytest.fixture
def newsletter_service(db_session):
    """Fixture for NewsletterService"""
    return NewsletterService(db_session)

class TestNewsletterContentGeneration:
    @pytest.mark.asyncio
    async def test_fetches_new_episodes_from_last_7_days(
        self, newsletter_service, db_session, sample_user, sample_podcast
    ):
        """Should fetch episodes created in last 7 days"""
        # Create episodes at different times
        recent_episode = Episode(
            podcast_id=sample_podcast.podcast_id,
            title="Recent Episode",
            status="completed",
            created_at=datetime.utcnow() - timedelta(days=3)
        )
        old_episode = Episode(
            podcast_id=sample_podcast.podcast_id,
            title="Old Episode",
            status="completed",
            created_at=datetime.utcnow() - timedelta(days=10)
        )
        db_session.add_all([recent_episode, old_episode])
        await db_session.commit()

        episodes = await newsletter_service.get_new_episodes_for_user(sample_user.user_id)

        assert len(episodes) == 1
        assert episodes[0].title == "Recent Episode"

    @pytest.mark.asyncio
    async def test_groups_episodes_by_podcast(
        self, newsletter_service, db_session, sample_user
    ):
        """Should group episodes by podcast"""
        # Create 2 podcasts with episodes
        podcast1 = Podcast(user_id=sample_user.user_id, title="Podcast 1")
        podcast2 = Podcast(user_id=sample_user.user_id, title="Podcast 2")
        db_session.add_all([podcast1, podcast2])
        await db_session.commit()

        episode1 = Episode(podcast_id=podcast1.podcast_id, title="Ep1", status="completed")
        episode2 = Episode(podcast_id=podcast2.podcast_id, title="Ep2", status="completed")
        db_session.add_all([episode1, episode2])
        await db_session.commit()

        grouped = await newsletter_service.group_episodes_by_podcast(
            sample_user.user_id
        )

        assert len(grouped) == 2
        assert grouped[0]['podcast_title'] in ['Podcast 1', 'Podcast 2']
        assert len(grouped[0]['episodes']) >= 1

    @pytest.mark.asyncio
    async def test_generates_newsletter_html(
        self, newsletter_service, sample_user, sample_episodes
    ):
        """Should generate HTML newsletter"""
        html, plaintext, subject = await newsletter_service.generate_newsletter(
            sample_user.user_id
        )

        assert html is not None
        assert '<html>' in html
        assert sample_user.first_name in html
        assert 'unsubscribe' in html.lower()

    @pytest.mark.asyncio
    async def test_includes_podcast_cover_images(
        self, newsletter_service, sample_user, sample_podcast_with_cover
    ):
        """Should include podcast cover images in newsletter"""
        html, _, _ = await newsletter_service.generate_newsletter(sample_user.user_id)

        assert sample_podcast_with_cover.cover_image_url in html

class TestUserEligibility:
    @pytest.mark.asyncio
    async def test_includes_users_with_email_weekly_digest_enabled(
        self, newsletter_service, db_session, sample_user
    ):
        """Should include users who enabled weekly digest"""
        sample_user.preferences.email_weekly_digest = True
        await db_session.commit()

        eligible = await newsletter_service.is_user_eligible(sample_user.user_id)
        assert eligible is True

    @pytest.mark.asyncio
    async def test_skips_users_with_email_weekly_digest_disabled(
        self, newsletter_service, db_session, sample_user
    ):
        """Should skip users who disabled weekly digest"""
        sample_user.preferences.email_weekly_digest = False
        await db_session.commit()

        eligible = await newsletter_service.is_user_eligible(sample_user.user_id)
        assert eligible is False

    @pytest.mark.asyncio
    async def test_skips_users_with_no_new_episodes(
        self, newsletter_service, sample_user
    ):
        """Should skip users with no new episodes"""
        # User has no episodes in last 7 days
        eligible = await newsletter_service.is_user_eligible(sample_user.user_id)
        assert eligible is False

# Add 20+ more test cases covering:
# - Episode filtering (completed only, 7 days only)
# - Error handling
# - Edge cases (100+ episodes, unicode titles, missing covers)
# - Performance (generation < 5s per user)
```

**Run tests** → Should FAIL (NewsletterService doesn't exist yet)

#### 1.2 Implement NewsletterService (🟢 GREEN)

Create `backend/app/services/newsletter_service.py`:

```python
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload
from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.user import User
from app.services.email_service import EmailService
from app.services.email_template_service import EmailTemplateService
from app.core.logger import get_logger

logger = get_logger(__name__)

class NewsletterService:
    """Service for generating and sending weekly newsletters"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.email_service = EmailService()
        self.template_service = EmailTemplateService()

    async def get_new_episodes_for_user(
        self, user_id: int, lookback_days: int = 7
    ) -> List[Episode]:
        """
        Fetch new episodes for user from last N days.

        Args:
            user_id: User ID
            lookback_days: Number of days to look back (default: 7)

        Returns:
            List of Episode objects
        """
        cutoff_date = datetime.utcnow() - timedelta(days=lookback_days)

        query = (
            select(Episode)
            .join(Podcast)
            .where(
                and_(
                    Podcast.user_id == user_id,
                    Episode.status == 'completed',
                    Episode.created_at >= cutoff_date
                )
            )
            .order_by(Episode.created_at.desc())
            .limit(100)  # Cap at 100 episodes per newsletter
            .options(joinedload(Episode.podcast))
        )

        result = await self.db.execute(query)
        episodes = result.scalars().unique().all()

        logger.info(f"Found {len(episodes)} new episodes for user {user_id}")
        return list(episodes)

    async def group_episodes_by_podcast(
        self, user_id: int
    ) -> List[Dict[str, Any]]:
        """
        Group episodes by podcast.

        Returns:
            List of dicts with podcast info and episodes:
            [
                {
                    "podcast_id": 1,
                    "podcast_title": "Tech Daily",
                    "podcast_cover_url": "https://...",
                    "episodes": [...]
                }
            ]
        """
        episodes = await self.get_new_episodes_for_user(user_id)

        # Group by podcast
        podcasts_dict = {}
        for episode in episodes:
            podcast_id = episode.podcast_id
            if podcast_id not in podcasts_dict:
                podcasts_dict[podcast_id] = {
                    "podcast_id": podcast_id,
                    "podcast_title": episode.podcast.title,
                    "podcast_cover_url": episode.podcast.cover_image or "",
                    "episodes": []
                }

            podcasts_dict[podcast_id]["episodes"].append({
                "episode_id": episode.episode_id,
                "title": episode.title,
                "duration_minutes": episode.duration_seconds // 60 if episode.duration_seconds else 0,
                "publish_date": episode.created_at.strftime("%b %d, %Y"),
                "audio_url": f"https://podforger.com/episodes/{episode.episode_id}"
            })

        return list(podcasts_dict.values())

    async def generate_newsletter(
        self, user_id: int
    ) -> tuple[str, str, str]:
        """
        Generate newsletter HTML, plaintext, and subject.

        Returns:
            Tuple of (html, plaintext, subject)
        """
        user = await self.db.get(User, user_id)
        podcasts = await self.group_episodes_by_podcast(user_id)

        episode_count = sum(len(p["episodes"]) for p in podcasts)

        template_variables = {
            "user_name": user.first_name or "there",
            "episode_count": episode_count,
            "podcasts": podcasts,
            "base_url": "https://podforger.com",
            "unsubscribe_url": f"https://podforger.com/unsubscribe?token={self._generate_unsubscribe_token(user_id)}"
        }

        html, plaintext, subject = await self.template_service.render_template(
            "weekly_digest", template_variables
        )

        return html, plaintext, subject

    async def is_user_eligible(self, user_id: int) -> bool:
        """
        Check if user is eligible for newsletter.

        User is eligible if:
        - email_weekly_digest preference is enabled
        - Has at least 1 new episode in last 7 days
        """
        user = await self.db.get(User, user_id)
        if not user or not user.preferences:
            return False

        if not user.preferences.email_weekly_digest:
            logger.debug(f"User {user_id} has weekly digest disabled")
            return False

        episodes = await self.get_new_episodes_for_user(user_id)
        if len(episodes) == 0:
            logger.debug(f"User {user_id} has no new episodes")
            return False

        return True

    async def send_newsletter(self, user_id: int) -> Optional[int]:
        """
        Generate and send newsletter to user.

        Returns:
            Email log ID if sent, None if skipped
        """
        if not await self.is_user_eligible(user_id):
            return None

        user = await self.db.get(User, user_id)
        html, plaintext, subject = await self.generate_newsletter(user_id)

        # Get episode count for subject
        podcasts = await self.group_episodes_by_podcast(user_id)
        episode_count = sum(len(p["episodes"]) for p in podcasts)

        email_log_id = await self.email_service.send_email(
            recipient=user.email,
            template_name="weekly_digest",
            variables={
                "user_name": user.first_name,
                "episode_count": episode_count,
                "podcasts": podcasts
            },
            user_id=user_id,
            db=self.db
        )

        logger.info(f"Newsletter sent to user {user_id}, email_log_id: {email_log_id}")
        return email_log_id

    def _generate_unsubscribe_token(self, user_id: int) -> str:
        """Generate secure unsubscribe token"""
        # Implementation in Part 3
        import secrets
        return secrets.token_urlsafe(32)
```

**Run tests** → Should PASS

---

### STEP 2: Newsletter Email Template (TDD Required)

#### 2.1 Write Template Tests FIRST (🔴 RED)

Create `backend/tests/unit/templates/test_weekly_digest_template.py`:

```python
import pytest
from app.services.email_template_service import EmailTemplateService

@pytest.fixture
def template_service():
    return EmailTemplateService()

class TestWeeklyDigestTemplate:
    @pytest.mark.asyncio
    async def test_renders_weekly_digest_template(self, template_service):
        """Should render weekly digest template"""
        html, text, subject = await template_service.render_template(
            'weekly_digest',
            {
                'user_name': 'John',
                'episode_count': 5,
                'podcasts': [
                    {
                        'podcast_title': 'Tech Daily',
                        'podcast_cover_url': 'https://example.com/cover.jpg',
                        'episodes': [
                            {
                                'title': 'AI News',
                                'duration_minutes': 15,
                                'publish_date': 'Nov 9, 2025',
                                'audio_url': 'https://podforger.com/episodes/123'
                            }
                        ]
                    }
                ]
            }
        )

        assert 'John' in html
        assert 'Tech Daily' in html
        assert 'AI News' in html
        assert subject == "Your Weekly Podcast Digest - 5 New Episodes"

    @pytest.mark.asyncio
    async def test_includes_unsubscribe_link(self, template_service):
        """Should include unsubscribe link"""
        html, text, _ = await template_service.render_template(
            'weekly_digest',
            {
                'user_name': 'John',
                'episode_count': 1,
                'podcasts': [],
                'unsubscribe_url': 'https://podforger.com/unsubscribe?token=abc123'
            }
        )

        assert 'unsubscribe' in html.lower()
        assert 'https://podforger.com/unsubscribe?token=abc123' in html
```

**Run tests** → Should FAIL

#### 2.2 Create Newsletter Template (🟢 GREEN)

Create `backend/app/templates/emails/weekly_digest/weekly_digest.html`:

```html
{% extends "base.html" %}

{% block content %}
<h1>Hello {{ user_name }}!</h1>
<p>You have <strong>{{ episode_count }}</strong> new episodes this week.</p>

{% for podcast in podcasts %}
<div style="margin: 20px 0; border-bottom: 1px solid #eee; padding-bottom: 20px;">
    <table width="100%" cellpadding="0" cellspacing="0">
        <tr>
            <td width="80" valign="top">
                <img src="{{ podcast.podcast_cover_url }}" alt="{{ podcast.podcast_title }}" width="80" height="80" style="border-radius: 8px;">
            </td>
            <td style="padding-left: 15px;">
                <h2 style="margin: 0 0 10px 0; font-size: 18px;">{{ podcast.podcast_title }}</h2>
                {% for episode in podcast.episodes %}
                <div style="margin-bottom: 15px;">
                    <h3 style="margin: 0; font-size: 16px;">{{ episode.title }}</h3>
                    <p style="margin: 5px 0; color: #666; font-size: 14px;">
                        {{ episode.duration_minutes }} min • {{ episode.publish_date }}
                    </p>
                    <a href="{{ episode.audio_url }}" style="color: #0066cc; text-decoration: none;">
                        Listen Now →
                    </a>
                </div>
                {% endfor %}
            </td>
        </tr>
    </table>
</div>
{% endfor %}
{% endblock %}
```

Create `backend/app/templates/emails/weekly_digest/weekly_digest.txt`:

```
Hello {{ user_name }}!

You have {{ episode_count }} new episodes this week.

{% for podcast in podcasts %}
{{ podcast.podcast_title }}
---
{% for episode in podcast.episodes %}
• {{ episode.title }} ({{ episode.duration_minutes }} min)
  {{ episode.audio_url }}
{% endfor %}

{% endfor %}

To unsubscribe: {{ unsubscribe_url }}
```

**Run tests** → Should PASS

---

### STEP 3: Scheduled Task Integration (TDD Required)

Follow same TDD process:
1. Write tests for scheduled task creation
2. Create scheduled task on app startup
3. Test task execution

---

### STEP 4: Admin API Endpoints (TDD Required)

Follow same TDD process:
1. Write endpoint tests FIRST
2. Implement endpoints
3. Test manually with Postman/curl

---

## Quality Gates (Must Pass Before Completion)

### Gate 1: Test Coverage
```bash
pytest --cov=backend/app/services/newsletter_service --cov-report=term-missing
```
**Requirement**: ≥ 85% coverage

### Gate 2: All Tests Pass
```bash
pytest backend/tests/ -v
```
**Requirement**: 100% pass rate

### Gate 3: Performance
```bash
# Test newsletter generation for single user
python -m pytest backend/tests/performance/test_newsletter_performance.py -v
```
**Requirement**: < 5 seconds per user (P95)

### Gate 4: Email Template Validation
Test newsletter template in:
- Gmail (web + mobile)
- Outlook (web + desktop)
- iOS Mail

**Requirement**: Renders correctly in all 3 clients

---

## Definition of Done

- [ ] NewsletterService implemented with all methods
- [ ] Newsletter template created (HTML + plaintext)
- [ ] Scheduled task integrated (runs every Monday 9 AM)
- [ ] Admin API endpoints implemented
- [ ] All tests passing (≥ 85% coverage)
- [ ] Newsletter renders in Gmail, Outlook, iOS Mail
- [ ] Performance requirements met (< 5s per user, 100 emails/min)
- [ ] No linting errors
- [ ] No type errors
- [ ] No security issues
- [ ] Documentation updated
- [ ] Code committed to git

---

**Good luck! Remember: Tests first, implementation second. Always. 🔴🟢🔵**
