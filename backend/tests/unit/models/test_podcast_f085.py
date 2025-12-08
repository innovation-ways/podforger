"""F085: Podcast model tests for tts_provider field.

TDD RED Phase - These tests define expected behavior for multi-provider support.
"""

from app.models.podcast import Podcast


class TestPodcastProviderField:
    """Test tts_provider field on Podcast model."""

    def test_tts_provider_has_column_defined(self):
        """Test tts_provider column exists on Podcast model."""
        # Verify the column exists
        assert hasattr(Podcast, 'tts_provider')
        # Verify the column has the right default value configured
        column = Podcast.__table__.c.tts_provider
        assert column.default.arg == "vibevoice"
        assert column.server_default.arg == "vibevoice"

    def test_tts_provider_explicit_vibevoice(self):
        """Test tts_provider can be explicitly set to vibevoice."""
        podcast = Podcast(
            user_id=1,
            title="Test Podcast",
            language_code="en",
            tts_provider="vibevoice"
        )
        assert podcast.tts_provider == "vibevoice"

    def test_tts_provider_can_be_chatterbox(self):
        """Test tts_provider can be set to chatterbox."""
        podcast = Podcast(
            user_id=1,
            title="Test Podcast",
            language_code="en",
            tts_provider="chatterbox"
        )
        assert podcast.tts_provider == "chatterbox"

    def test_tts_provider_can_be_elevenlabs(self):
        """Test tts_provider can be set to elevenlabs."""
        podcast = Podcast(
            user_id=1,
            title="Test",
            language_code="en",
            tts_provider="elevenlabs"
        )
        assert podcast.tts_provider == "elevenlabs"

    def test_tts_provider_can_be_openai(self):
        """Test tts_provider can be set to openai."""
        podcast = Podcast(
            user_id=1,
            title="Test",
            language_code="en",
            tts_provider="openai"
        )
        assert podcast.tts_provider == "openai"

    def test_tts_provider_can_be_azure(self):
        """Test tts_provider can be set to azure."""
        podcast = Podcast(
            user_id=1,
            title="Test",
            language_code="en",
            tts_provider="azure"
        )
        assert podcast.tts_provider == "azure"

    def test_tts_provider_can_be_custom(self):
        """Test tts_provider can be set to custom."""
        podcast = Podcast(
            user_id=1,
            title="Test",
            language_code="en",
            tts_provider="custom"
        )
        assert podcast.tts_provider == "custom"

    def test_tts_provider_persists_with_other_fields(self):
        """Test tts_provider works alongside other podcast fields."""
        podcast = Podcast(
            user_id=1,
            title="My Podcast",
            description="A test podcast",
            language_code="en",
            tts_provider="chatterbox",
            target_duration_minutes=20,
            is_public=True
        )
        assert podcast.tts_provider == "chatterbox"
        assert podcast.title == "My Podcast"
        assert podcast.target_duration_minutes == 20
        assert podcast.is_public is True
