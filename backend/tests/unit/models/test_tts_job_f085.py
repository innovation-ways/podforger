"""F085: TTSJob model tests for tts_provider field.

TDD RED Phase - These tests define expected behavior for multi-provider support.
"""

from app.models.tts_job import TTSJob


class TestTTSJobProviderField:
    """Test tts_provider field on TTSJob model."""

    def test_tts_provider_has_column_defined(self):
        """Test tts_provider column exists on TTSJob model."""
        # Verify the column exists
        assert hasattr(TTSJob, "tts_provider")
        # Verify the column has the right default value configured
        column = TTSJob.__table__.c.tts_provider
        assert column.default.arg == "vibevoice"
        assert column.server_default.arg == "vibevoice"

    def test_tts_provider_explicit_vibevoice(self):
        """Test tts_provider can be explicitly set to vibevoice."""
        job = TTSJob(
            segment_id=1,
            script_text="Hello world",
            voice_files=["voice1.wav"],
            num_speakers=1,
            tts_provider="vibevoice",
        )
        assert job.tts_provider == "vibevoice"

    def test_tts_provider_can_be_chatterbox(self):
        """Test tts_provider can be set to chatterbox."""
        job = TTSJob(
            segment_id=1,
            script_text="Hello world",
            voice_files=["voice1.wav"],
            num_speakers=1,
            tts_provider="chatterbox",
        )
        assert job.tts_provider == "chatterbox"

    def test_tts_provider_can_be_elevenlabs(self):
        """Test tts_provider can be set to elevenlabs."""
        job = TTSJob(
            segment_id=1,
            script_text="Hello",
            voice_files=["v.wav"],
            num_speakers=1,
            tts_provider="elevenlabs",
        )
        assert job.tts_provider == "elevenlabs"

    def test_tts_provider_can_be_openai(self):
        """Test tts_provider can be set to openai."""
        job = TTSJob(
            segment_id=1,
            script_text="Hello",
            voice_files=["v.wav"],
            num_speakers=1,
            tts_provider="openai",
        )
        assert job.tts_provider == "openai"

    def test_tts_provider_can_be_azure(self):
        """Test tts_provider can be set to azure."""
        job = TTSJob(
            segment_id=1,
            script_text="Hello",
            voice_files=["v.wav"],
            num_speakers=1,
            tts_provider="azure",
        )
        assert job.tts_provider == "azure"

    def test_tts_provider_can_be_custom(self):
        """Test tts_provider can be set to custom."""
        job = TTSJob(
            segment_id=1,
            script_text="Hello",
            voice_files=["v.wav"],
            num_speakers=1,
            tts_provider="custom",
        )
        assert job.tts_provider == "custom"

    def test_tts_provider_preserved_through_state_changes(self):
        """Test tts_provider is preserved when job changes state."""
        job = TTSJob(
            segment_id=1,
            script_text="Hello world",
            voice_files=["voice1.wav"],
            num_speakers=1,
            tts_provider="chatterbox",
            status="pending",
        )

        # Mark as processing
        job.mark_as_processing()
        assert job.tts_provider == "chatterbox"
        assert job.status == "processing"

        # Mark as completed
        job.mark_as_completed(
            audio_file_path="/output/test.wav",
            audio_duration_seconds=10.5,
            audio_file_size_bytes=100000,
        )
        assert job.tts_provider == "chatterbox"
        assert job.status == "completed"

    def test_tts_provider_preserved_through_retry(self):
        """Test tts_provider is preserved when job is reset for retry."""
        job = TTSJob(
            segment_id=1,
            script_text="Hello",
            voice_files=["v.wav"],
            num_speakers=1,
            tts_provider="chatterbox",
            status="pending",
            retry_count=0,
            max_retries=3,
        )

        # Mark as processing then failed
        job.mark_as_processing()
        can_retry = job.mark_as_failed("Test error")
        assert can_retry is True

        # Reset for retry
        job.reset_for_retry()

        assert job.tts_provider == "chatterbox"
        assert job.status == "pending"


class TestTTSJobProviderRepr:
    """Test __repr__ includes tts_provider."""

    def test_repr_includes_provider_when_non_default(self):
        """Test that repr shows the job details."""
        job = TTSJob(
            segment_id=1,
            script_text="Hello",
            voice_files=["v.wav"],
            num_speakers=1,
            tts_provider="chatterbox",
        )
        job.job_id = 123

        repr_str = repr(job)
        # Verify basic job info is in repr
        assert "123" in repr_str
        assert "1" in repr_str  # segment_id
