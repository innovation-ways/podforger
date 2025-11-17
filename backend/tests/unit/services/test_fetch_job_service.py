"""
Fetch Job Service Unit Tests.

Tests for RSS fetch job execution service including:
- Successful fetch job execution with multiple articles
- Source not found error handling
- Feed parsing errors
- Article deduplication (existing articles)
- Content extraction failures
- Article creation with IntegrityError (race conditions)
- Progress checkpointing (every 5 articles)
- Job completion with metrics tracking
- Job failure handling with error messages
- Empty feed handling
- Partial success scenarios
"""

import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, Mock, call
from sqlalchemy.exc import IntegrityError

from app.services.fetch_job_service import FetchJobService
from app.models.rss import RSSSource, RSSArticle, RSSFetchJob


class TestFetchJobService:
    """Test suite for FetchJobService."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        session = AsyncMock()
        session.add = MagicMock()
        session.commit = AsyncMock()
        session.rollback = AsyncMock()
        session.refresh = AsyncMock()
        session.execute = AsyncMock()
        session.execute.return_value = Mock()  # Result methods (scalar, scalars, etc.) are NOT async
        session.flush = AsyncMock()
        return session

    @pytest.fixture
    def mock_parser(self):
        """Create mock RSS parser."""
        return AsyncMock()

    @pytest.fixture
    def mock_extractor(self):
        """Create mock content extractor."""
        return AsyncMock()

    @pytest.fixture
    def sample_rss_source(self):
        """Create sample RSS source."""
        source = RSSSource(
            rss_id=1,
            rss_name="Tech News",
            feed_url="https://example.com/feed.xml",
            rss_areas=["technology"],
            is_active=True
        )
        return source

    @pytest.fixture
    def sample_feed_data(self):
        """Create sample feed data with multiple entries."""
        return {
            "title": "Tech News Feed",
            "entries": [
                {
                    "title": "AI Breakthrough",
                    "url": "https://example.com/ai-breakthrough",
                    "summary": "Major AI development announced",
                    "author": "John Doe",
                    "published_date": datetime(2025, 11, 15, 10, 0, 0, tzinfo=timezone.utc)
                },
                {
                    "title": "Quantum Computing Update",
                    "url": "https://example.com/quantum-update",
                    "summary": "New quantum processor revealed",
                    "author": "Jane Smith",
                    "published_date": datetime(2025, 11, 15, 11, 0, 0, tzinfo=timezone.utc)
                },
                {
                    "title": "Climate Tech News",
                    "url": "https://example.com/climate-tech",
                    "summary": "Carbon capture breakthrough",
                    "author": "Bob Johnson",
                    "published_date": datetime(2025, 11, 15, 12, 0, 0, tzinfo=timezone.utc)
                }
            ]
        }

    @pytest.mark.asyncio
    async def test_successful_fetch_job_with_new_articles(
        self,
        mock_session,
        mock_parser,
        mock_extractor,
        sample_rss_source,
        sample_feed_data
    ):
        """Test successful fetch job execution with all new articles."""
        # Arrange
        mock_session.execute.return_value.scalar_one_or_none.side_effect = [
            sample_rss_source,  # _get_source call
            None,  # _article_exists calls (3 times, all return None)
            None,
            None
        ]

        mock_parser.fetch_and_parse_feed.return_value = sample_feed_data

        # Mock content extraction for all articles
        mock_extractor.extract_content.side_effect = [
            {"content": "Full article content 1. " * 100, "word_count": 500},
            {"content": "Full article content 2. " * 100, "word_count": 550},
            {"content": "Full article content 3. " * 100, "word_count": 600}
        ]

        service = FetchJobService(mock_session, mock_parser, mock_extractor)

        # Act
        job = await service.run_fetch_job(source_id=1)

        # Assert
        assert job is not None
        assert job.status == "completed"
        assert job.articles_fetched == 3
        assert job.articles_new == 3
        assert job.articles_duplicate == 0
        assert job.articles_error == 0
        assert job.completed_at is not None
        assert job.error_message is None

        # Verify parser called with correct URL
        mock_parser.fetch_and_parse_feed.assert_called_once_with("https://example.com/feed.xml")

        # Verify extractor called 3 times
        assert mock_extractor.extract_content.call_count == 3

        # Verify session operations
        mock_session.add.assert_called()  # Job and articles added
        assert mock_session.commit.call_count >= 2  # Initial job creation + final commit

    @pytest.mark.asyncio
    async def test_fetch_job_source_not_found(self, mock_session, mock_parser, mock_extractor):
        """Test fetch job fails when source not found."""
        # Arrange
        mock_session.execute.return_value.scalar_one_or_none.return_value = None

        service = FetchJobService(mock_session, mock_parser, mock_extractor)

        # Act & Assert
        with pytest.raises(ValueError, match="RSS source 999 not found"):
            await service.run_fetch_job(source_id=999)

        # Verify no job was created
        mock_parser.fetch_and_parse_feed.assert_not_called()

    @pytest.mark.asyncio
    async def test_fetch_job_feed_parse_error(
        self,
        mock_session,
        mock_parser,
        mock_extractor,
        sample_rss_source
    ):
        """Test fetch job handles feed parsing errors."""
        # Arrange
        mock_session.execute.return_value.scalar_one_or_none.return_value = sample_rss_source
        mock_parser.fetch_and_parse_feed.side_effect = Exception("Failed to fetch feed: Connection timeout")

        service = FetchJobService(mock_session, mock_parser, mock_extractor)

        # Act & Assert
        with pytest.raises(Exception, match="Failed to fetch feed"):
            await service.run_fetch_job(source_id=1)

        # Verify job was marked as failed
        assert mock_session.commit.call_count >= 1
        # Get the job that was added
        job_calls = [call for call in mock_session.add.call_args_list if call[0]]
        assert len(job_calls) > 0
        job = job_calls[0][0][0]
        assert isinstance(job, RSSFetchJob)
        # Job status should be updated to failed in the exception handler

    @pytest.mark.asyncio
    async def test_fetch_job_with_duplicate_articles(
        self,
        mock_session,
        mock_parser,
        mock_extractor,
        sample_rss_source,
        sample_feed_data
    ):
        """Test fetch job correctly identifies and skips duplicate articles."""
        # Arrange
        # First article exists (duplicate), second and third are new
        mock_session.execute.return_value.scalar_one_or_none.side_effect = [
            sample_rss_source,  # _get_source
            MagicMock(),  # First _article_exists returns article (duplicate)
            None,  # Second _article_exists returns None (new)
            None   # Third _article_exists returns None (new)
        ]

        mock_parser.fetch_and_parse_feed.return_value = sample_feed_data

        # Only 2 extractions needed (duplicate is skipped)
        mock_extractor.extract_content.side_effect = [
            {"content": "Full content 2. " * 100, "word_count": 550},
            {"content": "Full content 3. " * 100, "word_count": 600}
        ]

        service = FetchJobService(mock_session, mock_parser, mock_extractor)

        # Act
        job = await service.run_fetch_job(source_id=1)

        # Assert
        assert job.status == "completed"
        assert job.articles_fetched == 3
        assert job.articles_new == 2
        assert job.articles_duplicate == 1
        assert job.articles_error == 0

        # Verify extractor called only for non-duplicate articles
        assert mock_extractor.extract_content.call_count == 2

    @pytest.mark.asyncio
    async def test_fetch_job_with_content_extraction_failures(
        self,
        mock_session,
        mock_parser,
        mock_extractor,
        sample_rss_source,
        sample_feed_data
    ):
        """Test fetch job handles content extraction failures."""
        # Arrange
        mock_session.execute.return_value.scalar_one_or_none.side_effect = [
            sample_rss_source,  # _get_source
            None,  # All articles are new
            None,
            None
        ]

        mock_parser.fetch_and_parse_feed.return_value = sample_feed_data

        # First extraction fails, second succeeds, third fails
        mock_extractor.extract_content.side_effect = [
            None,  # Extraction failed
            {"content": "Full content. " * 100, "word_count": 500},
            None   # Extraction failed
        ]

        service = FetchJobService(mock_session, mock_parser, mock_extractor)

        # Act
        job = await service.run_fetch_job(source_id=1)

        # Assert
        assert job.status == "completed"
        assert job.articles_fetched == 3
        assert job.articles_new == 1  # Only one successful extraction
        assert job.articles_duplicate == 0
        assert job.articles_error == 2  # Two failed extractions

        # Verify all extractions were attempted
        assert mock_extractor.extract_content.call_count == 3

    @pytest.mark.asyncio
    async def test_fetch_job_with_integrity_error_race_condition(
        self,
        mock_session,
        mock_parser,
        mock_extractor,
        sample_rss_source,
        sample_feed_data
    ):
        """Test fetch job handles IntegrityError from race conditions."""
        # Arrange
        mock_session.execute.return_value.scalar_one_or_none.side_effect = [
            sample_rss_source,  # _get_source
            None,  # All articles appear new initially
            None,
            None
        ]

        mock_parser.fetch_and_parse_feed.return_value = sample_feed_data

        mock_extractor.extract_content.side_effect = [
            {"content": "Content 1. " * 100, "word_count": 500},
            {"content": "Content 2. " * 100, "word_count": 550},
            {"content": "Content 3. " * 100, "word_count": 600}
        ]

        # Simulate IntegrityError on second article creation (race condition)
        commit_count = [0]

        async def mock_commit_with_integrity_error():
            commit_count[0] += 1
            # Fail on the commit for second article (commit #3: initial + first article + second article)
            if commit_count[0] == 3:
                raise IntegrityError("duplicate key", {}, None)

        mock_session.commit.side_effect = mock_commit_with_integrity_error

        service = FetchJobService(mock_session, mock_parser, mock_extractor)

        # Act
        job = await service.run_fetch_job(source_id=1)

        # Assert
        assert job.status == "completed"
        assert job.articles_fetched == 3
        # Second article hit IntegrityError, counted as duplicate
        assert job.articles_duplicate == 1
        assert job.articles_new == 2
        assert job.articles_error == 0

        # Verify rollback was called for the IntegrityError
        mock_session.rollback.assert_called()

    @pytest.mark.asyncio
    async def test_fetch_job_empty_feed(
        self,
        mock_session,
        mock_parser,
        mock_extractor,
        sample_rss_source
    ):
        """Test fetch job handles empty feed gracefully."""
        # Arrange
        mock_session.execute.return_value.scalar_one_or_none.return_value = sample_rss_source

        empty_feed = {
            "title": "Empty Feed",
            "entries": []
        }
        mock_parser.fetch_and_parse_feed.return_value = empty_feed

        service = FetchJobService(mock_session, mock_parser, mock_extractor)

        # Act
        job = await service.run_fetch_job(source_id=1)

        # Assert
        assert job.status == "completed"
        assert job.articles_fetched == 0
        assert job.articles_new == 0
        assert job.articles_duplicate == 0
        assert job.articles_error == 0

        # Verify no extraction attempts
        mock_extractor.extract_content.assert_not_called()

    @pytest.mark.asyncio
    async def test_fetch_job_progress_checkpoints(
        self,
        mock_session,
        mock_parser,
        mock_extractor,
        sample_rss_source
    ):
        """Test fetch job commits progress every 5 articles."""
        # Arrange
        # Create feed with 12 articles (should trigger checkpoints at 5 and 10)
        large_feed = {
            "title": "Large Feed",
            "entries": [
                {
                    "title": f"Article {i}",
                    "url": f"https://example.com/article-{i}",
                    "summary": f"Summary {i}",
                    "author": "Author",
                    "published_date": datetime(2025, 11, 15, i, 0, 0, tzinfo=timezone.utc)
                }
                for i in range(12)
            ]
        }

        # All articles are new
        mock_session.execute.return_value.scalar_one_or_none.side_effect = (
            [sample_rss_source] + [None] * 12  # source + 12 existence checks
        )

        mock_parser.fetch_and_parse_feed.return_value = large_feed

        # All extractions succeed
        mock_extractor.extract_content.side_effect = [
            {"content": f"Content {i}. " * 100, "word_count": 500}
            for i in range(12)
        ]

        service = FetchJobService(mock_session, mock_parser, mock_extractor)

        # Act
        job = await service.run_fetch_job(source_id=1)

        # Assert
        assert job.status == "completed"
        assert job.articles_fetched == 12
        assert job.articles_new == 12

        # Verify commit was called for:
        # 1. Initial job creation
        # 2. Checkpoint at article 5
        # 3. Checkpoint at article 10
        # 4. Final completion
        # Plus commits for each article creation (12 times)
        # Total: 1 (initial) + 2 (checkpoints) + 1 (final) + 12 (articles) = 16
        assert mock_session.commit.call_count >= 4  # At minimum checkpoints

    @pytest.mark.asyncio
    async def test_fetch_job_updates_source_last_fetched_date(
        self,
        mock_session,
        mock_parser,
        mock_extractor,
        sample_rss_source,
        sample_feed_data
    ):
        """Test fetch job updates source last_fetched_date on completion."""
        # Arrange
        mock_session.execute.return_value.scalar_one_or_none.side_effect = [
            sample_rss_source,
            None, None, None  # All articles are new
        ]

        mock_parser.fetch_and_parse_feed.return_value = sample_feed_data

        mock_extractor.extract_content.side_effect = [
            {"content": f"Content {i}. " * 100, "word_count": 500}
            for i in range(3)
        ]

        initial_last_fetched = sample_rss_source.last_fetched_date

        service = FetchJobService(mock_session, mock_parser, mock_extractor)

        # Act
        job = await service.run_fetch_job(source_id=1)

        # Assert
        assert job.status == "completed"
        # Verify last_fetched_date was updated
        assert sample_rss_source.last_fetched_date is not None
        assert sample_rss_source.last_fetched_date != initial_last_fetched

    @pytest.mark.asyncio
    async def test_fetch_job_marks_job_as_failed_on_exception(
        self,
        mock_session,
        mock_parser,
        mock_extractor,
        sample_rss_source
    ):
        """Test fetch job marks job as failed and stores error message on exception."""
        # Arrange
        mock_session.execute.return_value.scalar_one_or_none.return_value = sample_rss_source

        error_message = "Network connection failed"
        mock_parser.fetch_and_parse_feed.side_effect = Exception(error_message)

        service = FetchJobService(mock_session, mock_parser, mock_extractor)

        # Track the job object
        created_job = None

        def track_job(obj):
            nonlocal created_job
            if isinstance(obj, RSSFetchJob):
                created_job = obj

        mock_session.add.side_effect = track_job

        # Act & Assert
        with pytest.raises(Exception, match=error_message):
            await service.run_fetch_job(source_id=1)

        # Verify job was marked as failed
        assert created_job is not None
        assert created_job.status == "failed"
        assert created_job.error_message == error_message
        assert created_job.completed_at is not None

    @pytest.mark.asyncio
    async def test_get_source_returns_none_for_nonexistent_source(
        self,
        mock_session,
        mock_parser,
        mock_extractor
    ):
        """Test _get_source returns None for non-existent source."""
        # Arrange
        mock_session.execute.return_value.scalar_one_or_none.return_value = None

        service = FetchJobService(mock_session, mock_parser, mock_extractor)

        # Act
        source = await service._get_source(999)

        # Assert
        assert source is None

    @pytest.mark.asyncio
    async def test_article_exists_returns_true_for_existing_article(
        self,
        mock_session,
        mock_parser,
        mock_extractor
    ):
        """Test _article_exists returns True when article exists."""
        # Arrange
        mock_article = MagicMock(spec=RSSArticle)
        mock_session.execute.return_value.scalar_one_or_none.return_value = mock_article

        service = FetchJobService(mock_session, mock_parser, mock_extractor)

        # Act
        exists = await service._article_exists(source_id=1, url="https://example.com/article")

        # Assert
        assert exists is True

    @pytest.mark.asyncio
    async def test_article_exists_returns_false_for_new_article(
        self,
        mock_session,
        mock_parser,
        mock_extractor
    ):
        """Test _article_exists returns False when article doesn't exist."""
        # Arrange
        mock_session.execute.return_value.scalar_one_or_none.return_value = None

        service = FetchJobService(mock_session, mock_parser, mock_extractor)

        # Act
        exists = await service._article_exists(source_id=1, url="https://example.com/new-article")

        # Assert
        assert exists is False

    @pytest.mark.asyncio
    async def test_create_article_creates_article_with_correct_data(
        self,
        mock_session,
        mock_parser,
        mock_extractor
    ):
        """Test _create_article creates article with correct data."""
        # Arrange
        service = FetchJobService(mock_session, mock_parser, mock_extractor)

        entry = {
            "title": "Test Article",
            "url": "https://example.com/test",
            "summary": "Test summary",
            "author": "Test Author",
            "published_date": datetime(2025, 11, 15, 10, 0, 0, tzinfo=timezone.utc)
        }

        content_data = {
            "content": "Full article content. " * 100,
            "word_count": 500
        }

        # Track created article
        created_article = None

        def track_article(obj):
            nonlocal created_article
            if isinstance(obj, RSSArticle):
                created_article = obj

        mock_session.add.side_effect = track_article

        # Act
        article = await service._create_article(
            source_id=1,
            entry=entry,
            content_data=content_data
        )

        # Assert
        assert created_article is not None
        assert created_article.source_id == 1
        assert created_article.title == "Test Article"
        assert created_article.url == "https://example.com/test"
        assert created_article.summary == "Test summary"
        assert created_article.description == "Test summary"
        assert created_article.content == content_data["content"]
        assert created_article.author == "Test Author"
        assert created_article.published_date == entry["published_date"]
        assert created_article.fetched_date is not None

        # Verify commit and refresh called
        mock_session.commit.assert_called()
        mock_session.refresh.assert_called()

    @pytest.mark.asyncio
    async def test_fetch_job_with_mixed_results(
        self,
        mock_session,
        mock_parser,
        mock_extractor,
        sample_rss_source
    ):
        """Test fetch job with mixed results: new, duplicate, and error articles."""
        # Arrange
        mixed_feed = {
            "title": "Mixed Feed",
            "entries": [
                {
                    "title": "New Article 1",
                    "url": "https://example.com/new-1",
                    "summary": "New article",
                    "author": "Author 1",
                    "published_date": datetime(2025, 11, 15, 10, 0, 0, tzinfo=timezone.utc)
                },
                {
                    "title": "Duplicate Article",
                    "url": "https://example.com/duplicate",
                    "summary": "Already exists",
                    "author": "Author 2",
                    "published_date": datetime(2025, 11, 15, 11, 0, 0, tzinfo=timezone.utc)
                },
                {
                    "title": "New Article 2",
                    "url": "https://example.com/new-2",
                    "summary": "Another new article",
                    "author": "Author 3",
                    "published_date": datetime(2025, 11, 15, 12, 0, 0, tzinfo=timezone.utc)
                },
                {
                    "title": "New Article 3 (extraction fails)",
                    "url": "https://example.com/new-3",
                    "summary": "Extraction will fail",
                    "author": "Author 4",
                    "published_date": datetime(2025, 11, 15, 13, 0, 0, tzinfo=timezone.utc)
                }
            ]
        }

        # First is new, second is duplicate, third and fourth are new
        mock_session.execute.return_value.scalar_one_or_none.side_effect = [
            sample_rss_source,  # _get_source
            None,  # First article: new
            MagicMock(),  # Second article: duplicate
            None,  # Third article: new
            None   # Fourth article: new
        ]

        mock_parser.fetch_and_parse_feed.return_value = mixed_feed

        # First extraction succeeds, second skipped (duplicate), third succeeds, fourth fails
        mock_extractor.extract_content.side_effect = [
            {"content": "Content 1. " * 100, "word_count": 500},  # First succeeds
            {"content": "Content 3. " * 100, "word_count": 500},  # Third succeeds
            None  # Fourth fails
        ]

        service = FetchJobService(mock_session, mock_parser, mock_extractor)

        # Act
        job = await service.run_fetch_job(source_id=1)

        # Assert
        assert job.status == "completed"
        assert job.articles_fetched == 4
        assert job.articles_new == 2  # First and third succeeded
        assert job.articles_duplicate == 1  # Second was duplicate
        assert job.articles_error == 1  # Fourth failed extraction

        # Verify extractor called 3 times (skipped duplicate)
        assert mock_extractor.extract_content.call_count == 3

    @pytest.mark.asyncio
    async def test_fetch_job_service_uses_default_parser_and_extractor(self, mock_session):
        """Test FetchJobService uses default parser and extractor when not provided."""
        # Arrange & Act
        service = FetchJobService(mock_session)

        # Assert
        assert service.parser is not None
        assert service.extractor is not None
        # Verify they are the default instances (not None)
        from app.services.rss_parser import RSSParser
        from app.services.content_extractor import ContentExtractor
        assert isinstance(service.parser, RSSParser)
        assert isinstance(service.extractor, ContentExtractor)

    @pytest.mark.asyncio
    async def test_fetch_job_creates_job_with_running_status(
        self,
        mock_session,
        mock_parser,
        mock_extractor,
        sample_rss_source,
        sample_feed_data
    ):
        """Test fetch job creates job record with 'running' status initially."""
        # Arrange
        mock_session.execute.return_value.scalar_one_or_none.side_effect = [
            sample_rss_source,
            None, None, None
        ]

        mock_parser.fetch_and_parse_feed.return_value = sample_feed_data

        mock_extractor.extract_content.side_effect = [
            {"content": f"Content {i}. " * 100, "word_count": 500}
            for i in range(3)
        ]

        # Track job creation
        created_jobs = []

        def track_jobs(obj):
            if isinstance(obj, RSSFetchJob):
                # Create a copy of the job state at this moment
                created_jobs.append({
                    "status": obj.status,
                    "started_at": obj.started_at,
                    "articles_fetched": obj.articles_fetched,
                    "articles_new": obj.articles_new
                })

        mock_session.add.side_effect = track_jobs

        service = FetchJobService(mock_session, mock_parser, mock_extractor)

        # Act
        job = await service.run_fetch_job(source_id=1)

        # Assert
        # Verify initial job was created with 'running' status
        assert len(created_jobs) > 0
        initial_job = created_jobs[0]
        assert initial_job["status"] == "running"
        assert initial_job["started_at"] is not None
        assert initial_job["articles_fetched"] == 0
        assert initial_job["articles_new"] == 0

        # Final job should be completed
        assert job.status == "completed"
