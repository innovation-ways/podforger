"""
Unit tests for BaseJobProcessor.

Tests abstract processor, job polling, and status updates.
"""

import json
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock

import pytest

from tts_common.models.job import TTSJob
from tts_common.worker.base_processor import BaseJobProcessor


class ConcreteProcessor(BaseJobProcessor):
    """Concrete implementation for testing."""

    PROVIDER_NAME = "test_provider"

    async def process_job(self, job: TTSJob) -> None:
        """Dummy implementation."""
        pass


class TestProviderName:
    """Tests for PROVIDER_NAME attribute."""

    def test_provider_name_required(self) -> None:
        """Test subclass must define PROVIDER_NAME."""
        # A subclass without PROVIDER_NAME should have empty string or raise
        class BadProcessor(BaseJobProcessor):
            async def process_job(self, job: TTSJob) -> None:
                pass

        # Should inherit empty PROVIDER_NAME from base
        assert BadProcessor.PROVIDER_NAME == ""

    def test_provider_name_set(self) -> None:
        """Test provider name is accessible."""
        processor = ConcreteProcessor(AsyncMock(), Path("/output"))
        assert processor.PROVIDER_NAME == "test_provider"


class TestProcessorInit:
    """Tests for processor initialization."""

    def test_processor_init(self, mock_db: AsyncMock) -> None:
        """Test processor stores db and output_dir."""
        processor = ConcreteProcessor(mock_db, Path("/output"))
        assert processor.db is mock_db
        assert processor.output_dir == Path("/output")

    def test_processor_default_poll_interval(self, mock_db: AsyncMock) -> None:
        """Test default poll interval is 5.0."""
        processor = ConcreteProcessor(mock_db, Path("/output"))
        assert processor.poll_interval == 5.0

    def test_processor_custom_poll_interval(self, mock_db: AsyncMock) -> None:
        """Test custom poll interval is stored."""
        processor = ConcreteProcessor(mock_db, Path("/output"), poll_interval=10.0)
        assert processor.poll_interval == 10.0


class TestMarkCompleted:
    """Tests for mark_completed method."""

    @pytest.mark.asyncio
    async def test_mark_completed(self, mock_db: AsyncMock) -> None:
        """Test mark_completed builds correct SQL."""
        processor = ConcreteProcessor(mock_db, Path("/output"))
        await processor.mark_completed(
            job_id=1,
            audio_file_path="/output/job_1.wav",
            audio_duration_seconds=10.5,
            audio_file_size_bytes=1024,
            processing_time_seconds=5.2,
        )
        mock_db.execute.assert_called_once()
        call_args = mock_db.execute.call_args[0]
        assert "UPDATE tts_jobs" in call_args[0]
        assert "completed" in call_args[0]

    @pytest.mark.asyncio
    async def test_mark_completed_sets_all_fields(self, mock_db: AsyncMock) -> None:
        """Test mark_completed sets all required fields."""
        processor = ConcreteProcessor(mock_db, Path("/output"))
        await processor.mark_completed(
            job_id=42,
            audio_file_path="/output/test.mp3",
            audio_duration_seconds=60.0,
            audio_file_size_bytes=2048,
            processing_time_seconds=30.0,
        )
        call_args = mock_db.execute.call_args[0]
        sql = call_args[0]
        # Check all required columns are in SQL
        assert "audio_file_path" in sql
        assert "audio_duration_seconds" in sql
        assert "audio_file_size_bytes" in sql
        assert "processing_time_seconds" in sql
        assert "completed_at" in sql


class TestMarkFailed:
    """Tests for mark_failed method."""

    @pytest.mark.asyncio
    async def test_mark_failed_with_retry(self, mock_db: AsyncMock) -> None:
        """Test mark_failed with retry resets to pending."""
        processor = ConcreteProcessor(mock_db, Path("/output"))
        await processor.mark_failed(
            job_id=1,
            error_message="Test error",
            error_details={"type": "TestError"},
            retry=True,
        )
        call_args = mock_db.execute.call_args[0]
        sql = call_args[0]
        assert "pending" in sql  # Reset to pending for retry
        assert "retry_count" in sql

    @pytest.mark.asyncio
    async def test_mark_failed_permanent(self, mock_db: AsyncMock) -> None:
        """Test mark_failed without retry sets failed status."""
        processor = ConcreteProcessor(mock_db, Path("/output"))
        await processor.mark_failed(
            job_id=1,
            error_message="Test error",
            error_details={"type": "TestError"},
            retry=False,
        )
        call_args = mock_db.execute.call_args[0]
        sql = call_args[0]
        assert "failed" in sql  # Permanent failure

    @pytest.mark.asyncio
    async def test_mark_failed_stores_error_message(self, mock_db: AsyncMock) -> None:
        """Test mark_failed stores error message."""
        processor = ConcreteProcessor(mock_db, Path("/output"))
        await processor.mark_failed(
            job_id=1,
            error_message="Something went wrong",
            error_details={"traceback": "..."},
            retry=False,
        )
        call_args = mock_db.execute.call_args[0]
        sql = call_args[0]
        assert "error_message" in sql
        assert "error_details" in sql


class TestPollForJob:
    """Tests for poll_for_job method."""

    @pytest.mark.asyncio
    async def test_poll_for_job_returns_none_when_no_jobs(self, mock_db: AsyncMock) -> None:
        """Test poll_for_job returns None when no jobs available."""
        mock_db.fetchrow = AsyncMock(return_value=None)

        # Create async context manager for transaction
        class MockTransaction:
            async def __aenter__(self):
                return None
            async def __aexit__(self, *args):
                pass

        mock_db.transaction = lambda: MockTransaction()

        processor = ConcreteProcessor(mock_db, Path("/output"))
        job = await processor.poll_for_job()
        assert job is None

    @pytest.mark.asyncio
    async def test_poll_for_job_returns_job(
        self, mock_db: AsyncMock, sample_job_row: dict[str, Any]
    ) -> None:
        """Test poll_for_job returns TTSJob when job found."""
        mock_db.fetchrow = AsyncMock(return_value=sample_job_row)
        mock_db.execute = AsyncMock()

        class MockTransaction:
            async def __aenter__(self):
                return None
            async def __aexit__(self, *args):
                pass

        mock_db.transaction = lambda: MockTransaction()

        processor = ConcreteProcessor(mock_db, Path("/output"))
        job = await processor.poll_for_job()

        assert job is not None
        assert job.job_id == 1
        assert job.segment_id == 100

    @pytest.mark.asyncio
    async def test_poll_for_job_uses_skip_locked(self, mock_db: AsyncMock) -> None:
        """Test poll_for_job SQL uses FOR UPDATE SKIP LOCKED."""
        mock_db.fetchrow = AsyncMock(return_value=None)

        class MockTransaction:
            async def __aenter__(self):
                return None
            async def __aexit__(self, *args):
                pass

        mock_db.transaction = lambda: MockTransaction()

        processor = ConcreteProcessor(mock_db, Path("/output"))
        await processor.poll_for_job()

        call_args = mock_db.fetchrow.call_args[0]
        sql = call_args[0]
        assert "FOR UPDATE SKIP LOCKED" in sql

    @pytest.mark.asyncio
    async def test_poll_for_job_filters_by_provider(self, mock_db: AsyncMock) -> None:
        """Test poll_for_job filters by provider name."""
        mock_db.fetchrow = AsyncMock(return_value=None)

        class MockTransaction:
            async def __aenter__(self):
                return None
            async def __aexit__(self, *args):
                pass

        mock_db.transaction = lambda: MockTransaction()

        processor = ConcreteProcessor(mock_db, Path("/output"))
        await processor.poll_for_job()

        call_args = mock_db.fetchrow.call_args[0]
        sql = call_args[0]
        assert "tts_provider" in sql

        # Check provider name is passed as parameter
        assert mock_db.fetchrow.call_args[0][1] == "test_provider"
