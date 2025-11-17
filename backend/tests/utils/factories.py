"""
Test data factories.

Provides builders for creating test data objects.
"""

from datetime import datetime, date, timedelta
from decimal import Decimal
from typing import Optional


class PodcastFactory:
    """Factory for creating test podcast data."""

    @staticmethod
    def build(**kwargs):
        """Build podcast dict with defaults."""
        defaults = {
            "podcast_id": 1,
            "user_id": 1,
            "title": "Test Podcast",
            "description": "Test Description",
            "language_code": "en",
            "target_duration_minutes": 15,
            "is_active": True,
            "created_date": datetime.now(),
            "updated_date": datetime.now(),
        }
        defaults.update(kwargs)
        return defaults


class EpisodeFactory:
    """Factory for creating test episode data."""

    @staticmethod
    def build(**kwargs):
        """Build episode dict with defaults."""
        defaults = {
            "episode_id": 1,
            "podcast_id": 1,
            "episode_number": 1,
            "title": "Episode 1: Test",
            "description": "Test episode description",
            "status": "pending",
            "created_date": datetime.now(),
        }
        defaults.update(kwargs)
        return defaults


class ArticleFactory:
    """Factory for creating test article data."""

    @staticmethod
    def build(**kwargs):
        """Build article dict with defaults."""
        defaults = {
            "article_id": 1,
            "source_id": 1,
            "title": "Test Article",
            "url": "https://example.com/article",
            "content": "Test article content",
            "published_date": datetime.now(),
            "fetched_date": datetime.now(),
        }
        defaults.update(kwargs)
        return defaults


class UserFactory:
    """Factory for creating test user data."""

    @staticmethod
    def build(is_superuser=False, **kwargs):
        """Build user dict with defaults."""
        defaults = {
            "id": 1,
            "email": "test@example.com",
            "first_name": "Test",
            "last_name": "User",
            "is_active": True,
            "is_verified": True,
            "is_superuser": is_superuser,
            "created_at": datetime.now(),
        }
        defaults.update(kwargs)
        return defaults


class CasterFactory:
    """Factory for creating test caster data."""

    @staticmethod
    def build(**kwargs):
        """Build caster dict with defaults."""
        defaults = {
            "caster_id": 1,
            "podcast_id": 1,
            "caster_name": "Test Host",
            "caster_bio": "Test bio",
            "role": "host",
            "voice_provider": "VibeVoice",
            "voice_filename": "voice_test.wav",
            "language_code": "en",
            "is_active": True,
        }
        defaults.update(kwargs)
        return defaults


class TopicFactory:
    """Factory for creating test topic data."""

    @staticmethod
    def build(**kwargs):
        """Build topic dict with defaults."""
        defaults = {
            "topic_id": 1,
            "podcast_id": 1,
            "topic_title": "Test Topic",
            "topic_description": "Test topic description",
            "topic_source": "llm",
            "status": "active",
            "is_used": False,
        }
        defaults.update(kwargs)
        return defaults
