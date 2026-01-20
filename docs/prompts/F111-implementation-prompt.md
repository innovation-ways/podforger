# Implementation Prompt: F111 - TTS Parallelization

**Feature ID**: F111
**Design Document**: `docs/design/DD-F111-TTS-Parallelization.md`
**Target Agent**: Backend Implementation Agent
**Created**: 2026-01-20
**Workflow**: Workflow A - Phase 3 (Implementation)

---

## AI Development Strategy Context

Use the specialized agent prompt: `docs/prompts/agents/04_BACKEND_IMPLEMENTATION_AGENT.md`

This feature involves:
- ✅ **Database schema changes** (new episode_sub_segments table)
- ✅ **New service layer** (ParallelTTSService, SubSegmentService)
- ✅ **Model changes** (TTSJob, EpisodeSegment relationships)
- ✅ **TDD implementation** (80%+ coverage required)
- ✅ **Configuration updates** (podforger_config seed data)

**Reference**:
- Design Document: `docs/design/DD-F111-TTS-Parallelization.md`
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`

---

## Mission

You are an **AI Developer Agent** implementing F111: TTS Parallelization for PodForger.

Your mission is to implement **parallel TTS processing** that reduces episode generation time from 5-10 minutes to ~60 seconds by:
1. Submitting all segment TTS jobs simultaneously
2. Polling all jobs in parallel using `asyncio.gather`
3. Splitting news segments into sub-segments for additional parallelization
4. Concatenating sub-segment audio after TTS completion

---

## Required Reading

**FIRST**: Read these documents completely before implementing:

1. ✅ **Design Document**: `docs/design/DD-F111-TTS-Parallelization.md` (CRITICAL)
2. ✅ **PodForger Guidelines**: `CLAUDE.md`
3. ✅ **AI Development Guideline**: `docs/AI_DEVELOPMENT_GUIDELINE.md`
4. ✅ **Database Schema**: `docs/db_datamodel.md` (for current structure)
5. ✅ **Current Implementation**:
   - `backend/app/services/audio_generation_service.py` (to modify)
   - `backend/app/models/tts_job.py` (to modify)
   - `backend/app/models/episode.py` (to modify)
   - `backend/app/services/vibevoice_client.py` (understand TTS submission)

---

## Implementation Order

Follow this strict order to ensure TDD compliance:

### Step 1: Database Migration (30 min)

**Create Alembic migration for new schema:**

```bash
cd backend
alembic revision -m "f111_tts_parallelization"
```

**Migration File**: `backend/alembic/versions/2026_01_20_1200_f111_tts_parallelization.py`

**Must include**:
1. Create `episode_sub_segments` table with all fields from design doc
2. Add `sub_segment_id` column to `tts_jobs`
3. Create indexes for efficient queries
4. Add trigger for updated_at
5. Update `episode_segments` status constraint

**Test migration**:
```bash
alembic upgrade head
alembic downgrade -1
alembic upgrade head
```

---

### Step 2: Create Models (30 min)

**New File**: `backend/app/models/episode_sub_segment.py`

```python
from sqlalchemy import Column, Integer, String, Text, Float, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class EpisodeSubSegment(Base):
    """
    Individual sub-segment within a news segment for parallel TTS.

    F111: Enables parallel TTS processing for news articles.
    Each article becomes a separate sub-segment with its own TTS job.
    """
    __tablename__ = "episode_sub_segments"

    sub_segment_id = Column(Integer, primary_key=True, index=True)
    segment_id = Column(
        Integer,
        ForeignKey("episode_segments.segment_id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    sub_segment_order = Column(Integer, nullable=False)
    sub_segment_type = Column(String(50), nullable=False)
    script_text = Column(Text, nullable=False)
    article_id = Column(
        Integer,
        ForeignKey("rss_articles.article_id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    audio_file_path = Column(String(500), nullable=True)
    audio_duration_seconds = Column(Float, nullable=True)
    status = Column(String(20), nullable=False, default="pending")
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    segment = relationship("EpisodeSegment", back_populates="sub_segments")
    article = relationship("RssArticle")
    tts_jobs = relationship("TTSJob", back_populates="sub_segment")

    def __repr__(self):
        return f"<EpisodeSubSegment(id={self.sub_segment_id}, type={self.sub_segment_type}, order={self.sub_segment_order})>"
```

**Modify**: `backend/app/models/tts_job.py`
- Add `sub_segment_id` column and relationship

**Modify**: `backend/app/models/episode.py`
- Add `sub_segments` relationship to EpisodeSegment

**Update**: `backend/app/models/__init__.py`
- Export EpisodeSubSegment

---

### Step 3: Write Tests FIRST (TDD - Red Phase) (1 hour)

**Create test files BEFORE implementation:**

**File 1**: `backend/tests/unit/services/test_parallel_tts_service.py`

```python
"""
Unit tests for ParallelTTSService (F111).

Tests parallel TTS job submission, polling, and error handling.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import asyncio

from app.services.parallel_tts_service import ParallelTTSService
from app.models.episode import EpisodeSegment
from app.models.tts_job import TTSJob


class TestParallelJobSubmission:
    """Tests for parallel TTS job submission."""

    @pytest.mark.asyncio
    async def test_submit_all_segment_jobs_parallel(self, mock_db_session):
        """All segment TTS jobs submitted simultaneously via asyncio.gather."""
        # Arrange
        service = ParallelTTSService(mock_db_session)
        segments = [
            MagicMock(segment_id=i, segment_type="topic", script_text=f"Script {i}")
            for i in range(5)
        ]

        with patch.object(service, '_submit_single_job', new_callable=AsyncMock) as mock_submit:
            mock_submit.side_effect = lambda seg: seg.segment_id * 10  # job_id = seg_id * 10

            # Act
            job_map = await service.submit_all_jobs(segments)

        # Assert
        assert len(job_map) == 5
        assert mock_submit.call_count == 5
        # Verify all submissions happened (would be concurrent in reality)
        for seg in segments:
            assert seg.segment_id in job_map

    @pytest.mark.asyncio
    async def test_submit_respects_max_concurrent_when_set(self, mock_db_session):
        """When max_concurrent_jobs > 0, limits concurrent submissions."""
        # Arrange
        service = ParallelTTSService(mock_db_session)
        service.max_concurrent_jobs = 3

        segments = [MagicMock(segment_id=i) for i in range(5)]

        # This test verifies semaphore behavior
        # Implementation should use asyncio.Semaphore
        pass  # TODO: Implement with semaphore testing

    @pytest.mark.asyncio
    async def test_submit_unlimited_when_config_zero(self, mock_db_session):
        """When max_concurrent_jobs = 0, no limit applied."""
        # Arrange
        service = ParallelTTSService(mock_db_session)
        service.max_concurrent_jobs = 0

        segments = [MagicMock(segment_id=i) for i in range(10)]

        with patch.object(service, '_submit_single_job', new_callable=AsyncMock) as mock_submit:
            mock_submit.return_value = 1

            # Act
            job_map = await service.submit_all_jobs(segments)

        # Assert
        assert len(job_map) == 10


class TestParallelJobPolling:
    """Tests for parallel TTS job polling."""

    @pytest.mark.asyncio
    async def test_poll_all_jobs_parallel(self, mock_db_session):
        """All jobs polled in parallel using asyncio.gather."""
        # Arrange
        service = ParallelTTSService(mock_db_session)
        job_ids = [1, 2, 3, 4, 5]

        # Mock completed jobs
        completed_jobs = [
            MagicMock(job_id=jid, status="completed", audio_file_path=f"/audio/{jid}.mp3")
            for jid in job_ids
        ]

        with patch.object(service, '_poll_single_job', new_callable=AsyncMock) as mock_poll:
            mock_poll.side_effect = completed_jobs

            # Act
            results = await service.poll_jobs_parallel(job_ids)

        # Assert
        assert len(results) == 5
        assert all(j.status == "completed" for j in results)

    @pytest.mark.asyncio
    async def test_poll_handles_mixed_status(self, mock_db_session):
        """Polling continues until all jobs reach terminal state."""
        # Arrange
        service = ParallelTTSService(mock_db_session)
        service.poll_interval = 0.01  # Fast polling for tests

        call_count = [0]

        async def mock_poll(job_id):
            call_count[0] += 1
            if call_count[0] < 3:
                return MagicMock(job_id=job_id, status="processing")
            return MagicMock(job_id=job_id, status="completed", audio_file_path="/audio.mp3")

        with patch.object(service, '_poll_single_job', side_effect=mock_poll):
            # Act
            results = await service.poll_jobs_parallel([1], timeout_seconds=5)

        # Assert
        assert results[0].status == "completed"
        assert call_count[0] >= 3


class TestSubSegmentCreation:
    """Tests for news sub-segment creation."""

    @pytest.mark.asyncio
    async def test_create_sub_segments_for_news(self, mock_db_session):
        """News segment correctly split into sub-segments."""
        from app.services.sub_segment_service import SubSegmentService

        # Arrange
        service = SubSegmentService(mock_db_session)
        segment = MagicMock(
            segment_id=1,
            segment_type="news",
            script_text="Speaker 1: Welcome to the news.\nSpeaker 2: Article 1 content.\nSpeaker 1: Moving on.\nSpeaker 2: Article 2 content.\nSpeaker 1: That's all for news."
        )
        articles = [MagicMock(article_id=10), MagicMock(article_id=11)]

        # Act
        sub_segments = await service.create_sub_segments(segment, articles)

        # Assert
        assert len(sub_segments) >= 4  # intro, 2 articles, outro at minimum
        assert sub_segments[0].sub_segment_type == "news_intro"
        assert sub_segments[-1].sub_segment_type == "news_outro"

    @pytest.mark.asyncio
    async def test_sub_segment_order_sequential(self, mock_db_session):
        """Sub-segments have sequential order starting at 0."""
        from app.services.sub_segment_service import SubSegmentService

        service = SubSegmentService(mock_db_session)
        segment = MagicMock(segment_id=1, segment_type="news", script_text="...")
        articles = [MagicMock(article_id=i) for i in range(3)]

        sub_segments = await service.create_sub_segments(segment, articles)

        orders = [ss.sub_segment_order for ss in sub_segments]
        assert orders == list(range(len(sub_segments)))


class TestSubSegmentConcatenation:
    """Tests for sub-segment audio concatenation."""

    @pytest.mark.asyncio
    async def test_concatenate_sub_segment_audio(self, mock_db_session, tmp_path):
        """Sub-segment audio files concatenated in order."""
        from app.services.sub_segment_service import SubSegmentService

        service = SubSegmentService(mock_db_session)

        # Create mock sub-segments with audio
        sub_segments = [
            MagicMock(
                sub_segment_id=i,
                sub_segment_order=i,
                audio_file_path=str(tmp_path / f"audio_{i}.mp3"),
                audio_duration_seconds=5.0
            )
            for i in range(3)
        ]

        with patch.object(service, '_get_sub_segments', return_value=sub_segments):
            with patch.object(service, '_run_ffmpeg_concat', new_callable=AsyncMock) as mock_ffmpeg:
                mock_ffmpeg.return_value = str(tmp_path / "combined.mp3")

                # Act
                result = await service.concatenate_sub_segment_audio(segment_id=1)

        # Assert
        assert result.endswith(".mp3")
        mock_ffmpeg.assert_called_once()

    @pytest.mark.asyncio
    async def test_concatenate_applies_crossfade(self, mock_db_session):
        """Crossfade applied between sub-segments."""
        from app.services.sub_segment_service import SubSegmentService

        service = SubSegmentService(mock_db_session)
        service.crossfade_ms = 200

        # Verify FFmpeg command includes crossfade filter
        # This would check the actual ffmpeg command construction
        pass  # TODO: Implement


class TestErrorHandling:
    """Tests for error handling in parallel processing."""

    @pytest.mark.asyncio
    async def test_partial_failure_raises_error(self, mock_db_session):
        """Partial job failure raises appropriate error."""
        service = ParallelTTSService(mock_db_session)

        failed_job = MagicMock(
            job_id=3,
            status="failed",
            error_message="TTS generation failed",
            retry_count=3,
            max_retries=3
        )

        with patch.object(service, '_poll_single_job', return_value=failed_job):
            with pytest.raises(TTSJobFailedError):
                await service.poll_jobs_parallel([3], timeout_seconds=1)

    @pytest.mark.asyncio
    async def test_timeout_raises_error(self, mock_db_session):
        """Timeout during polling raises error."""
        service = ParallelTTSService(mock_db_session)
        service.poll_interval = 0.1

        pending_job = MagicMock(job_id=1, status="processing")

        with patch.object(service, '_poll_single_job', return_value=pending_job):
            with pytest.raises(asyncio.TimeoutError):
                await service.poll_jobs_parallel([1], timeout_seconds=0.2)
```

**File 2**: `backend/tests/unit/models/test_episode_sub_segment.py`

```python
"""Unit tests for EpisodeSubSegment model."""
import pytest
from app.models.episode_sub_segment import EpisodeSubSegment


class TestEpisodeSubSegmentModel:
    """Tests for EpisodeSubSegment model."""

    def test_create_sub_segment_valid(self):
        """Create sub-segment with valid data."""
        sub_segment = EpisodeSubSegment(
            segment_id=1,
            sub_segment_order=0,
            sub_segment_type="article",
            script_text="Test script content",
            article_id=10
        )

        assert sub_segment.segment_id == 1
        assert sub_segment.sub_segment_order == 0
        assert sub_segment.sub_segment_type == "article"
        assert sub_segment.status == "pending"

    def test_sub_segment_types(self):
        """Valid sub-segment types."""
        valid_types = ["news_intro", "article", "article_transition", "news_outro"]

        for stype in valid_types:
            sub_segment = EpisodeSubSegment(
                segment_id=1,
                sub_segment_order=0,
                sub_segment_type=stype,
                script_text="Test"
            )
            assert sub_segment.sub_segment_type == stype

    def test_status_values(self):
        """Valid status values."""
        valid_statuses = ["pending", "audio_generating", "audio_generated", "failed"]

        for status in valid_statuses:
            sub_segment = EpisodeSubSegment(
                segment_id=1,
                sub_segment_order=0,
                sub_segment_type="article",
                script_text="Test",
                status=status
            )
            assert sub_segment.status == status
```

**File 3**: `backend/tests/integration/services/test_parallel_tts_integration.py`

```python
"""Integration tests for parallel TTS processing (F111)."""
import pytest
from unittest.mock import AsyncMock, patch

from app.services.parallel_tts_service import ParallelTTSService
from app.services.sub_segment_service import SubSegmentService
from app.models.episode import Episode, EpisodeSegment
from app.models.episode_sub_segment import EpisodeSubSegment


class TestParallelTTSIntegration:
    """Integration tests for parallel TTS with real database."""

    @pytest.mark.asyncio
    async def test_full_episode_parallel_processing(self, db_session, test_podcast, test_casters):
        """Full episode generation with parallel TTS."""
        # Arrange: Create episode with segments
        episode = Episode(
            podcast_id=test_podcast.podcast_id,
            episode_number=1,
            title="Test Episode",
            status="audio_generating"
        )
        db_session.add(episode)
        await db_session.flush()

        # Create segments
        for i, seg_type in enumerate(["intro", "news", "topic", "outro"]):
            segment = EpisodeSegment(
                episode_id=episode.episode_id,
                segment_order=i,
                segment_type=seg_type,
                script_text=f"Script for {seg_type}",
                status="script_generated"
            )
            db_session.add(segment)

        await db_session.commit()

        # Mock TTS client
        with patch('app.services.parallel_tts_service.vibevoice_client') as mock_client:
            mock_client.submit_tts_job = AsyncMock(return_value=1)
            mock_client.wait_for_tts_job_completion = AsyncMock(return_value="/audio/test.mp3")

            service = ParallelTTSService(db_session)

            # Act
            audio_paths = await service.process_episode_parallel(episode.episode_id)

        # Assert
        assert len(audio_paths) == 4
        assert all(path.endswith(".mp3") for path in audio_paths)

    @pytest.mark.asyncio
    async def test_news_sub_segment_creation(self, db_session, test_episode, test_articles):
        """News segment split into sub-segments correctly."""
        # Arrange
        news_segment = EpisodeSegment(
            episode_id=test_episode.episode_id,
            segment_order=1,
            segment_type="news",
            script_text="Speaker 1: News intro.\nSpeaker 2: Article content.\nSpeaker 1: Outro.",
            status="script_generated"
        )
        db_session.add(news_segment)
        await db_session.commit()

        service = SubSegmentService(db_session)

        # Act
        sub_segments = await service.create_sub_segments(news_segment, test_articles[:2])

        # Assert
        assert len(sub_segments) >= 4
        assert sub_segments[0].sub_segment_type == "news_intro"
        assert sub_segments[-1].sub_segment_type == "news_outro"

        # Verify persisted
        await db_session.refresh(news_segment)
        assert len(news_segment.sub_segments) == len(sub_segments)
```

**Run tests** (should all FAIL initially):
```bash
cd backend
pytest tests/unit/services/test_parallel_tts_service.py -v
pytest tests/unit/models/test_episode_sub_segment.py -v
pytest tests/integration/services/test_parallel_tts_integration.py -v
```

---

### Step 4: Implement Services (TDD - Green Phase) (2 hours)

**Create**: `backend/app/services/parallel_tts_service.py`

Implement minimal code to pass tests:

```python
"""
Parallel TTS Service for F111.

Orchestrates parallel TTS job submission and polling for episode generation.
"""
import asyncio
from typing import Callable, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.episode import EpisodeSegment
from app.models.tts_job import TTSJob
from app.services.vibevoice_client import VibeVoiceClient
from app.core.config import get_settings
from app.core.logging_utils import get_logger

logger = get_logger(__name__)


class ParallelTTSService:
    """Service for parallel TTS job processing."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.tts_client = VibeVoiceClient()
        self.settings = get_settings()
        self.max_concurrent_jobs = 0  # 0 = unlimited, from config
        self.poll_interval = 2.0  # seconds

    async def process_episode_parallel(
        self,
        episode_id: int,
        progress_callback: Optional[Callable[[int, str], None]] = None
    ) -> list[str]:
        """
        Process all episode segments with parallel TTS.

        Args:
            episode_id: Episode to process
            progress_callback: Optional callback(percent, stage)

        Returns:
            List of audio file paths in segment order
        """
        # Get all segments for episode
        segments = await self._get_segments(episode_id)

        if progress_callback:
            progress_callback(10, "Submitting TTS jobs")

        # Submit all jobs in parallel
        job_map = await self.submit_all_jobs(segments)

        if progress_callback:
            progress_callback(30, "Processing TTS jobs")

        # Poll all jobs in parallel
        job_ids = list(job_map.values())
        completed_jobs = await self.poll_jobs_parallel(job_ids)

        if progress_callback:
            progress_callback(90, "Finalizing audio")

        # Extract audio paths in segment order
        audio_paths = []
        for segment in segments:
            job_id = job_map[segment.segment_id]
            job = next(j for j in completed_jobs if j.job_id == job_id)
            audio_paths.append(job.audio_file_path)

        return audio_paths

    async def submit_all_jobs(
        self,
        segments: list[EpisodeSegment]
    ) -> dict[int, int]:
        """
        Submit TTS jobs for all segments in parallel.

        Returns:
            Dict mapping segment_id to job_id
        """
        if self.max_concurrent_jobs > 0:
            semaphore = asyncio.Semaphore(self.max_concurrent_jobs)

            async def submit_with_semaphore(seg):
                async with semaphore:
                    return await self._submit_single_job(seg)

            tasks = [submit_with_semaphore(seg) for seg in segments]
        else:
            tasks = [self._submit_single_job(seg) for seg in segments]

        job_ids = await asyncio.gather(*tasks)

        return {seg.segment_id: jid for seg, jid in zip(segments, job_ids)}

    async def poll_jobs_parallel(
        self,
        job_ids: list[int],
        timeout_seconds: int = 600
    ) -> list[TTSJob]:
        """
        Poll all jobs in parallel until all reach terminal state.
        """
        start_time = asyncio.get_event_loop().time()

        while True:
            # Check timeout
            elapsed = asyncio.get_event_loop().time() - start_time
            if elapsed > timeout_seconds:
                raise asyncio.TimeoutError(f"TTS jobs timed out after {timeout_seconds}s")

            # Poll all jobs in parallel
            tasks = [self._poll_single_job(jid) for jid in job_ids]
            jobs = await asyncio.gather(*tasks)

            # Check if all terminal
            all_terminal = all(j.status in ("completed", "failed") for j in jobs)

            if all_terminal:
                # Check for failures
                failed = [j for j in jobs if j.status == "failed" and j.retry_count >= j.max_retries]
                if failed:
                    raise TTSJobFailedError(
                        f"TTS jobs failed: {[j.job_id for j in failed]}"
                    )
                return jobs

            await asyncio.sleep(self.poll_interval)

    async def _get_segments(self, episode_id: int) -> list[EpisodeSegment]:
        """Get all segments for episode ordered by segment_order."""
        result = await self.db.execute(
            select(EpisodeSegment)
            .where(EpisodeSegment.episode_id == episode_id)
            .order_by(EpisodeSegment.segment_order)
        )
        return result.scalars().all()

    async def _submit_single_job(self, segment: EpisodeSegment) -> int:
        """Submit a single TTS job for a segment."""
        # Implementation would call VibeVoiceClient
        job_id = await self.tts_client.submit_tts_job(
            db=self.db,
            segment_id=segment.segment_id,
            script_text=segment.script_text,
            # ... other parameters
        )
        return job_id

    async def _poll_single_job(self, job_id: int) -> TTSJob:
        """Poll a single job's status."""
        result = await self.db.execute(
            select(TTSJob).where(TTSJob.job_id == job_id)
        )
        return result.scalar_one()


class TTSJobFailedError(Exception):
    """Raised when TTS job fails after max retries."""
    pass
```

**Create**: `backend/app/services/sub_segment_service.py`

```python
"""
Sub-Segment Service for F111.

Manages news segment sub-segments for parallel TTS processing.
"""
import asyncio
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.episode import EpisodeSegment
from app.models.episode_sub_segment import EpisodeSubSegment
from app.models.rss_article import RssArticle
from app.core.logging_utils import get_logger

logger = get_logger(__name__)


class SubSegmentService:
    """Service for news segment sub-segment management."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.crossfade_ms = 200  # From config

    async def create_sub_segments(
        self,
        segment: EpisodeSegment,
        articles: list[RssArticle]
    ) -> list[EpisodeSubSegment]:
        """
        Split news segment into sub-segments for parallel TTS.

        Creates:
        - 1 news_intro sub-segment
        - N article sub-segments
        - N-1 transition sub-segments
        - 1 news_outro sub-segment
        """
        if segment.segment_type != "news":
            raise ValueError(f"Expected news segment, got {segment.segment_type}")

        # Parse script into sub-segment scripts
        sub_script_data = self._parse_news_script(segment.script_text, len(articles))

        sub_segments = []
        order = 0

        for data in sub_script_data:
            article_id = None
            if data["type"] == "article" and data.get("article_index") is not None:
                article_idx = data["article_index"]
                if article_idx < len(articles):
                    article_id = articles[article_idx].article_id

            sub_segment = EpisodeSubSegment(
                segment_id=segment.segment_id,
                sub_segment_order=order,
                sub_segment_type=data["type"],
                script_text=data["script"],
                article_id=article_id
            )
            self.db.add(sub_segment)
            sub_segments.append(sub_segment)
            order += 1

        await self.db.commit()

        # Update segment status
        segment.status = "sub_segments_pending"
        await self.db.commit()

        logger.info(f"Created {len(sub_segments)} sub-segments for segment {segment.segment_id}")
        return sub_segments

    async def concatenate_sub_segment_audio(
        self,
        segment_id: int,
        crossfade_ms: Optional[int] = None
    ) -> str:
        """
        Concatenate all sub-segment audio files into segment audio.

        Returns:
            Path to concatenated audio file
        """
        if crossfade_ms is None:
            crossfade_ms = self.crossfade_ms

        # Get all sub-segments in order
        sub_segments = await self._get_sub_segments(segment_id)

        if not sub_segments:
            raise ValueError(f"No sub-segments found for segment {segment_id}")

        # Verify all have audio
        missing = [ss for ss in sub_segments if not ss.audio_file_path]
        if missing:
            raise ValueError(f"Sub-segments missing audio: {[ss.sub_segment_id for ss in missing]}")

        # Get audio file paths in order
        audio_paths = [ss.audio_file_path for ss in sub_segments]

        # Run FFmpeg concatenation
        output_path = await self._run_ffmpeg_concat(audio_paths, crossfade_ms)

        # Update segment with combined audio
        result = await self.db.execute(
            select(EpisodeSegment).where(EpisodeSegment.segment_id == segment_id)
        )
        segment = result.scalar_one()
        segment.audio_file_path = output_path
        segment.status = "audio_generated"

        # Calculate total duration
        total_duration = sum(ss.audio_duration_seconds or 0 for ss in sub_segments)
        segment.audio_duration_seconds = int(total_duration)

        await self.db.commit()

        return output_path

    def _parse_news_script(self, script: str, article_count: int) -> list[dict]:
        """
        Parse news script into sub-segment scripts.

        Returns list of dicts with type, script, article_index (if applicable)
        """
        # Implementation: Parse multi-speaker script format
        # This is a simplified implementation - actual parsing depends on script format

        # For now, create basic structure
        result = []

        # News intro
        result.append({"type": "news_intro", "script": "Welcome to the news segment."})

        # Articles and transitions
        for i in range(article_count):
            result.append({
                "type": "article",
                "script": f"Article {i + 1} content.",
                "article_index": i
            })
            if i < article_count - 1:
                result.append({
                    "type": "article_transition",
                    "script": "Moving on to the next story."
                })

        # News outro
        result.append({"type": "news_outro", "script": "That concludes our news segment."})

        return result

    async def _get_sub_segments(self, segment_id: int) -> list[EpisodeSubSegment]:
        """Get all sub-segments for a segment, ordered."""
        result = await self.db.execute(
            select(EpisodeSubSegment)
            .where(EpisodeSubSegment.segment_id == segment_id)
            .order_by(EpisodeSubSegment.sub_segment_order)
        )
        return result.scalars().all()

    async def _run_ffmpeg_concat(self, audio_paths: list[str], crossfade_ms: int) -> str:
        """Run FFmpeg to concatenate audio files with crossfade."""
        # Implementation would use subprocess to run ffmpeg
        # Similar to audio_concatenation_service.py
        output_path = f"/tmp/combined_{audio_paths[0].split('/')[-1]}"

        # Build FFmpeg command with crossfade filters
        # ...

        return output_path
```

**Run tests again** - they should now PASS:
```bash
pytest tests/unit/services/test_parallel_tts_service.py -v
pytest tests/unit/models/test_episode_sub_segment.py -v
```

---

### Step 5: Integrate with Audio Generation Service (30 min)

**Modify**: `backend/app/services/audio_generation_service.py`

Replace the sequential loop with parallel processing:

```python
# Add at the top
from app.services.parallel_tts_service import ParallelTTSService
from app.services.sub_segment_service import SubSegmentService

# Modify generate_all_segments method
async def generate_all_segments(
    self,
    episode_id: int,
    progress_callback: Callable[[int, str], None] = None
) -> list[str]:
    """Generate audio for all episode segments."""

    # Check if parallel processing enabled
    parallel_enabled = await self._get_config_value("tts_parallel_enabled", "true")

    if parallel_enabled == "true":
        logger.info(f"Using parallel TTS processing for episode {episode_id}")
        parallel_service = ParallelTTSService(self.db)
        return await parallel_service.process_episode_parallel(
            episode_id,
            progress_callback=progress_callback
        )
    else:
        # Fallback to sequential processing
        logger.info(f"Using sequential TTS processing for episode {episode_id}")
        return await self._generate_sequential(episode_id, progress_callback)
```

---

### Step 6: Create Seed Data (15 min)

**Create**: `database/seed/023_f111_parallel_tts_config.sql`

See Section 4.1 of design document for content.

---

### Step 7: Update db_datamodel.md (15 min)

Update `docs/db_datamodel.md` with:
- Table count: 59 → 60
- New `episode_sub_segments` table documentation
- Modified `tts_jobs` table (new sub_segment_id column)
- Modified `episode_segments` table (new status values)

---

### Step 8: Refactor and Coverage (30 min)

**Run full test suite with coverage**:
```bash
cd backend
pytest --cov=app --cov-report=term-missing --cov-report=html
```

**Target**: 85%+ coverage on new code

**Add any missing tests** for:
- Edge cases
- Error handling paths
- Configuration variations

---

### Step 9: Linting and Type Checking

```bash
cd backend
ruff check app/
mypy app/
bandit -r app/
```

Fix any issues.

---

### Step 10: Create Implementation Report

**Create**: `docs/reports/F111-implementation-report.md`

Document:
- What was implemented
- Files created/modified
- Test coverage achieved
- Any deviations from design
- Known limitations

---

## Critical Requirements Checklist

Before submitting for code review, verify:

### Database Changes ⚠️
- [ ] Alembic migration created: `2026_01_20_1200_f111_tts_parallelization.py`
- [ ] Migration tested: `alembic upgrade head` works
- [ ] Rollback tested: `alembic downgrade -1` works
- [ ] `docs/db_datamodel.md` updated with new table and changes

### Code Quality ⚠️
- [ ] All tests pass: `pytest -v`
- [ ] Coverage ≥ 85%: `pytest --cov=app`
- [ ] No linting errors: `ruff check app/`
- [ ] No type errors: `mypy app/`
- [ ] No security issues: `bandit -r app/`

### Seed Data ⚠️
- [ ] Config seed file created: `database/seed/023_f111_parallel_tts_config.sql`
- [ ] Seed file is idempotent (uses ON CONFLICT)
- [ ] Seed file tested manually

### Documentation ⚠️
- [ ] Docstrings on all public functions
- [ ] Implementation report created

---

## Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests
- Write implementation before tests
- Leave TODO comments in production code
- Use sequential processing where parallel is possible
- Block the event loop (use `async/await`)
- Ignore failed jobs without proper error handling

---

## Success Criteria

Your implementation is successful if:

✅ All tests pass (100% pass rate)
✅ Test coverage ≥ 85%
✅ Episode generation time reduced by 5-10x
✅ No linting or security issues
✅ Database migration works (upgrade + downgrade)
✅ Configuration allows enabling/disabling parallel processing
✅ Error handling maintains episode integrity

---

**Prompt End**
