"""
Unit tests for SubSegmentService (F111).

Tests news segment splitting into sub-segments and audio concatenation.
Following TDD methodology - tests written before implementation.
"""

import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.models.episode_sub_segment import SubSegmentStatus, SubSegmentType
from app.services.sub_segment_service import (
    AudioConcatenationError,
    SubSegmentCreationError,
    SubSegmentService,
)


@pytest.fixture
def mock_db_session():
    """Create mock database session."""
    session = MagicMock()
    session.execute = AsyncMock()
    session.commit = AsyncMock()
    session.flush = AsyncMock()
    session.refresh = AsyncMock()
    session.get = AsyncMock()
    session.add = MagicMock()
    session.add_all = MagicMock()
    return session


class TestNewsSegmentSplitting:
    """Tests for splitting news segments into sub-segments."""

    @pytest.mark.asyncio
    async def test_create_sub_segments_for_news_segment(self, mock_db_session):
        """Create sub-segments from news segment with articles."""
        # Arrange
        service = SubSegmentService(mock_db_session)

        segment = MagicMock(
            segment_id=1,
            segment_type="news",
            script_text="""[INTRO]
Welcome to today's news!

[ARTICLE_1]
First story about technology.

[TRANSITION]
Next up...

[ARTICLE_2]
Second story about science.

[OUTRO]
That's all for the news.""",
        )

        articles = [
            MagicMock(article_id=101, title="Tech Story"),
            MagicMock(article_id=102, title="Science Story"),
        ]

        # Act
        sub_segments = await service.create_news_sub_segments(
            segment=segment, articles=articles
        )

        # Assert
        assert len(sub_segments) >= 4  # At least intro, 2 articles, outro
        assert mock_db_session.add_all.called or mock_db_session.add.called

    @pytest.mark.asyncio
    async def test_creates_intro_sub_segment(self, mock_db_session):
        """Creates news_intro sub-segment at the start."""
        # Arrange
        service = SubSegmentService(mock_db_session)

        segment = MagicMock(
            segment_id=1,
            segment_type="news",
            script_text="[INTRO]\nWelcome to news.\n[ARTICLE_1]\nStory content.",
        )

        # Act
        sub_segments = await service.create_news_sub_segments(
            segment=segment, articles=[MagicMock(article_id=1)]
        )

        # Assert
        intro = next(
            (s for s in sub_segments if s.sub_segment_type == SubSegmentType.NEWS_INTRO.value),
            None,
        )
        assert intro is not None
        assert intro.sub_segment_order == 0
        assert "Welcome to news" in intro.script_text

    @pytest.mark.asyncio
    async def test_creates_article_sub_segments(self, mock_db_session):
        """Creates article sub-segments with correct article_id references."""
        # Arrange
        service = SubSegmentService(mock_db_session)

        segment = MagicMock(
            segment_id=1,
            segment_type="news",
            script_text="[INTRO]\nWelcome.\n[ARTICLE_1]\nFirst article.\n[ARTICLE_2]\nSecond article.\n[OUTRO]\nGoodbye.",
        )

        articles = [
            MagicMock(article_id=101),
            MagicMock(article_id=102),
        ]

        # Act
        sub_segments = await service.create_news_sub_segments(
            segment=segment, articles=articles
        )

        # Assert
        article_subs = [
            s for s in sub_segments if s.sub_segment_type == SubSegmentType.ARTICLE.value
        ]
        assert len(article_subs) == 2
        assert article_subs[0].article_id == 101
        assert article_subs[1].article_id == 102

    @pytest.mark.asyncio
    async def test_creates_transition_sub_segments(self, mock_db_session):
        """Creates article_transition sub-segments between articles."""
        # Arrange
        service = SubSegmentService(mock_db_session)

        segment = MagicMock(
            segment_id=1,
            segment_type="news",
            script_text="[INTRO]\nWelcome.\n[ARTICLE_1]\nFirst.\n[TRANSITION]\nNow for...\n[ARTICLE_2]\nSecond.\n[OUTRO]\nBye.",
        )

        articles = [
            MagicMock(article_id=101),
            MagicMock(article_id=102),
        ]

        # Act
        sub_segments = await service.create_news_sub_segments(
            segment=segment, articles=articles
        )

        # Assert
        transitions = [
            s
            for s in sub_segments
            if s.sub_segment_type == SubSegmentType.ARTICLE_TRANSITION.value
        ]
        assert len(transitions) >= 1

    @pytest.mark.asyncio
    async def test_creates_outro_sub_segment(self, mock_db_session):
        """Creates news_outro sub-segment at the end."""
        # Arrange
        service = SubSegmentService(mock_db_session)

        segment = MagicMock(
            segment_id=1,
            segment_type="news",
            script_text="[INTRO]\nHi.\n[ARTICLE_1]\nStory.\n[OUTRO]\nThat's all!",
        )

        # Act
        sub_segments = await service.create_news_sub_segments(
            segment=segment, articles=[MagicMock(article_id=1)]
        )

        # Assert
        outro = next(
            (s for s in sub_segments if s.sub_segment_type == SubSegmentType.NEWS_OUTRO.value),
            None,
        )
        assert outro is not None
        # Outro should be last
        max_order = max(s.sub_segment_order for s in sub_segments)
        assert outro.sub_segment_order == max_order

    @pytest.mark.asyncio
    async def test_sub_segments_have_correct_order(self, mock_db_session):
        """Sub-segments are created with sequential ordering."""
        # Arrange
        service = SubSegmentService(mock_db_session)

        segment = MagicMock(
            segment_id=1,
            segment_type="news",
            script_text="[INTRO]\n1\n[ARTICLE_1]\n2\n[TRANSITION]\n3\n[ARTICLE_2]\n4\n[OUTRO]\n5",
        )

        articles = [MagicMock(article_id=i) for i in range(2)]

        # Act
        sub_segments = await service.create_news_sub_segments(
            segment=segment, articles=articles
        )

        # Assert
        orders = sorted([s.sub_segment_order for s in sub_segments])
        expected_orders = list(range(len(sub_segments)))
        assert orders == expected_orders

    @pytest.mark.asyncio
    async def test_handles_segment_without_markers(self, mock_db_session):
        """Handles news segment without explicit markers gracefully."""
        # Arrange
        service = SubSegmentService(mock_db_session)

        segment = MagicMock(
            segment_id=1,
            segment_type="news",
            script_text="Just some plain text news content without markers.",
        )

        # Act
        sub_segments = await service.create_news_sub_segments(segment=segment, articles=[])

        # Assert - should create at least one sub-segment with the content
        assert len(sub_segments) >= 1


class TestAudioConcatenation:
    """Tests for concatenating sub-segment audio files."""

    @pytest.mark.asyncio
    async def test_concatenate_sub_segment_audio(self, mock_db_session, tmp_path):
        """Concatenate audio files from completed sub-segments."""
        # Arrange
        service = SubSegmentService(mock_db_session)

        # Create test audio files
        audio_files = []
        for i in range(3):
            audio_path = tmp_path / f"sub_{i}.mp3"
            audio_path.write_bytes(b"fake audio data " + bytes([i] * 100))
            audio_files.append(str(audio_path))

        sub_segments = [
            MagicMock(
                sub_segment_id=i,
                sub_segment_order=i,
                audio_file_path=audio_files[i],
                status=SubSegmentStatus.AUDIO_GENERATED.value,
            )
            for i in range(3)
        ]

        output_path = tmp_path / "concatenated.mp3"

        # Act
        with patch("subprocess.run") as mock_subprocess:
            mock_subprocess.return_value = MagicMock(returncode=0)
            result = await service.concatenate_sub_segment_audio(
                sub_segments=sub_segments, output_path=str(output_path)
            )

        # Assert
        mock_subprocess.assert_called_once()
        # Verify FFmpeg was called with correct arguments
        call_args = mock_subprocess.call_args
        assert "ffmpeg" in call_args[0][0]

    @pytest.mark.asyncio
    async def test_concatenate_preserves_order(self, mock_db_session, tmp_path):
        """Audio files concatenated in sub_segment_order."""
        # Arrange
        service = SubSegmentService(mock_db_session)

        # Create sub-segments out of order
        sub_segments = [
            MagicMock(
                sub_segment_id=2,
                sub_segment_order=2,
                audio_file_path="/audio/2.mp3",
                status=SubSegmentStatus.AUDIO_GENERATED.value,
            ),
            MagicMock(
                sub_segment_id=0,
                sub_segment_order=0,
                audio_file_path="/audio/0.mp3",
                status=SubSegmentStatus.AUDIO_GENERATED.value,
            ),
            MagicMock(
                sub_segment_id=1,
                sub_segment_order=1,
                audio_file_path="/audio/1.mp3",
                status=SubSegmentStatus.AUDIO_GENERATED.value,
            ),
        ]

        # Track order of files by capturing what was written to concat file
        concat_content = []

        def capture_write(content):
            concat_content.append(content)

        # Mock _ensure_local_file to return the path without checking file existence
        async def mock_ensure_local_file(path):
            return path

        with patch("subprocess.run") as mock_subprocess, \
             patch("tempfile.NamedTemporaryFile") as mock_tempfile, \
             patch("pathlib.Path.mkdir") as mock_mkdir, \
             patch.object(service, "_ensure_local_file", side_effect=mock_ensure_local_file):
            # Set up mocks
            mock_subprocess.return_value = MagicMock(returncode=0)
            mock_file = MagicMock()
            mock_file.__enter__ = MagicMock(return_value=mock_file)
            mock_file.__exit__ = MagicMock(return_value=False)
            mock_file.write.side_effect = capture_write
            mock_file.name = "/tmp/concat.txt"
            mock_tempfile.return_value = mock_file
            mock_mkdir.return_value = None

            await service.concatenate_sub_segment_audio(
                sub_segments=sub_segments, output_path="/output/final.mp3"
            )

            # Verify files were written in correct order (0, 1, 2)
            concat_str = "".join(concat_content)
            assert concat_str.index("/audio/0.mp3") < concat_str.index("/audio/1.mp3")
            assert concat_str.index("/audio/1.mp3") < concat_str.index("/audio/2.mp3")

    @pytest.mark.asyncio
    async def test_concatenate_raises_on_missing_audio(self, mock_db_session):
        """Raises error if sub-segment has no audio file."""
        # Arrange
        service = SubSegmentService(mock_db_session)

        sub_segments = [
            MagicMock(
                sub_segment_id=1,
                sub_segment_order=0,
                audio_file_path="/audio/1.mp3",
                status=SubSegmentStatus.AUDIO_GENERATED.value,
            ),
            MagicMock(
                sub_segment_id=2,
                sub_segment_order=1,
                audio_file_path=None,  # Missing audio
                status=SubSegmentStatus.PENDING.value,
            ),
        ]

        # Act & Assert
        with pytest.raises(AudioConcatenationError, match="missing audio"):
            await service.concatenate_sub_segment_audio(
                sub_segments=sub_segments, output_path="/output/final.mp3"
            )

    @pytest.mark.asyncio
    async def test_concatenate_raises_on_ffmpeg_error(self, mock_db_session):
        """Raises error on FFmpeg failure."""
        # Arrange
        service = SubSegmentService(mock_db_session)

        sub_segments = [
            MagicMock(
                sub_segment_id=1,
                sub_segment_order=0,
                audio_file_path="/audio/1.mp3",
                status=SubSegmentStatus.AUDIO_GENERATED.value,
            ),
        ]

        with patch("subprocess.run") as mock_subprocess:
            mock_subprocess.side_effect = Exception("FFmpeg crashed")

            # Act & Assert
            with pytest.raises(AudioConcatenationError):
                await service.concatenate_sub_segment_audio(
                    sub_segments=sub_segments, output_path="/output/final.mp3"
                )


class TestSubSegmentRetrieval:
    """Tests for retrieving sub-segments from database."""

    @pytest.mark.asyncio
    async def test_get_sub_segments_for_segment(self, mock_db_session):
        """Retrieve all sub-segments for a segment, ordered by sub_segment_order."""
        # Arrange
        service = SubSegmentService(mock_db_session)

        expected_sub_segments = [
            MagicMock(sub_segment_id=1, sub_segment_order=0),
            MagicMock(sub_segment_id=2, sub_segment_order=1),
        ]

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = expected_sub_segments
        mock_db_session.execute.return_value = mock_result

        # Act
        sub_segments = await service.get_sub_segments(segment_id=1)

        # Assert
        assert len(sub_segments) == 2
        mock_db_session.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_pending_sub_segments(self, mock_db_session):
        """Retrieve only pending sub-segments."""
        # Arrange
        service = SubSegmentService(mock_db_session)

        expected = [MagicMock(status=SubSegmentStatus.PENDING.value)]
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = expected
        mock_db_session.execute.return_value = mock_result

        # Act
        sub_segments = await service.get_pending_sub_segments(segment_id=1)

        # Assert
        assert len(sub_segments) == 1
        assert sub_segments[0].status == SubSegmentStatus.PENDING.value


class TestSubSegmentStatusUpdate:
    """Tests for updating sub-segment status."""

    @pytest.mark.asyncio
    async def test_update_sub_segment_status(self, mock_db_session):
        """Update sub-segment status and audio metadata."""
        # Arrange
        service = SubSegmentService(mock_db_session)

        # Create a mock that properly handles mark_as_completed
        sub_segment = MagicMock(sub_segment_id=1)
        sub_segment.status = SubSegmentStatus.PENDING.value
        sub_segment.audio_file_path = None
        sub_segment.audio_duration_seconds = None
        sub_segment.error_message = None

        def mock_mark_completed(path, duration):
            sub_segment.status = SubSegmentStatus.AUDIO_GENERATED.value
            sub_segment.audio_file_path = path
            sub_segment.audio_duration_seconds = duration
            sub_segment.error_message = None

        sub_segment.mark_as_completed = mock_mark_completed
        mock_db_session.get.return_value = sub_segment

        # Act
        await service.mark_as_completed(
            sub_segment_id=1,
            audio_file_path="/audio/1.mp3",
            audio_duration_seconds=30.5,
        )

        # Assert
        assert sub_segment.status == SubSegmentStatus.AUDIO_GENERATED.value
        assert sub_segment.audio_file_path == "/audio/1.mp3"
        assert sub_segment.audio_duration_seconds == 30.5
        mock_db_session.commit.assert_called()

    @pytest.mark.asyncio
    async def test_mark_sub_segment_as_failed(self, mock_db_session):
        """Mark sub-segment as failed with error message."""
        # Arrange
        service = SubSegmentService(mock_db_session)

        # Create a mock that properly handles mark_as_failed
        sub_segment = MagicMock(sub_segment_id=1)
        sub_segment.status = SubSegmentStatus.AUDIO_GENERATING.value
        sub_segment.error_message = None

        def mock_mark_failed(error_msg):
            sub_segment.status = SubSegmentStatus.FAILED.value
            sub_segment.error_message = error_msg

        sub_segment.mark_as_failed = mock_mark_failed
        mock_db_session.get.return_value = sub_segment

        # Act
        await service.mark_as_failed(
            sub_segment_id=1, error_message="TTS failed: voice error"
        )

        # Assert
        assert sub_segment.status == SubSegmentStatus.FAILED.value
        assert sub_segment.error_message == "TTS failed: voice error"


class TestScriptParsing:
    """Tests for parsing news segment scripts into sub-segment scripts."""

    def test_parse_script_with_markers(self):
        """Parse script with explicit section markers."""
        service = SubSegmentService(MagicMock())

        script = """[INTRO]
Welcome to today's news roundup!

[ARTICLE_1]
First story about technology innovations.

[TRANSITION]
Moving on to our next story...

[ARTICLE_2]
Second story about climate change.

[OUTRO]
That wraps up today's news segment."""

        sections = service.parse_news_script(script)

        assert "intro" in sections
        assert "articles" in sections
        assert "transitions" in sections
        assert "outro" in sections
        assert len(sections["articles"]) == 2
        assert len(sections["transitions"]) == 1
        assert "technology innovations" in sections["articles"][0]
        assert "climate change" in sections["articles"][1]

    def test_parse_script_extracts_intro_content(self):
        """Intro section content is extracted correctly."""
        service = SubSegmentService(MagicMock())

        script = "[INTRO]\nHello world!\n[ARTICLE_1]\nStory content."

        sections = service.parse_news_script(script)

        assert sections["intro"].strip() == "Hello world!"

    def test_parse_script_extracts_outro_content(self):
        """Outro section content is extracted correctly."""
        service = SubSegmentService(MagicMock())

        script = "[INTRO]\nHi.\n[ARTICLE_1]\nStory.\n[OUTRO]\nGoodbye!"

        sections = service.parse_news_script(script)

        assert sections["outro"].strip() == "Goodbye!"


class TestEdgeCases:
    """Tests for edge cases and error handling."""

    @pytest.mark.asyncio
    async def test_handles_empty_articles_list(self, mock_db_session):
        """Handles news segment with no articles."""
        service = SubSegmentService(mock_db_session)

        segment = MagicMock(
            segment_id=1,
            segment_type="news",
            script_text="[INTRO]\nNews intro.\n[OUTRO]\nNews outro.",
        )

        sub_segments = await service.create_news_sub_segments(segment=segment, articles=[])

        # Should still create intro and outro
        assert len(sub_segments) >= 2

    @pytest.mark.asyncio
    async def test_rejects_non_news_segment(self, mock_db_session):
        """Raises error for non-news segment types."""
        service = SubSegmentService(mock_db_session)

        segment = MagicMock(
            segment_id=1,
            segment_type="intro",  # Not a news segment
            script_text="Welcome to the show!",
        )

        with pytest.raises(SubSegmentCreationError, match="news segment"):
            await service.create_news_sub_segments(segment=segment, articles=[])

    @pytest.mark.asyncio
    async def test_handles_segment_with_single_article(self, mock_db_session):
        """Handles news segment with single article (no transitions needed)."""
        service = SubSegmentService(mock_db_session)

        segment = MagicMock(
            segment_id=1,
            segment_type="news",
            script_text="[INTRO]\nNews.\n[ARTICLE_1]\nOnly article.\n[OUTRO]\nBye.",
        )

        sub_segments = await service.create_news_sub_segments(
            segment=segment, articles=[MagicMock(article_id=1)]
        )

        article_subs = [
            s for s in sub_segments if s.sub_segment_type == SubSegmentType.ARTICLE.value
        ]
        assert len(article_subs) == 1
