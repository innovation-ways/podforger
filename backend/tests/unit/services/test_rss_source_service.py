"""
Unit tests for RSS Source Service.

Tests RSS source CRUD operations with URL validation and SSRF prevention.
"""

import pytest
from unittest.mock import AsyncMock, Mock, patch
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.fixture
async def db_session():
    """Create mock database session."""
    session = AsyncMock(spec=AsyncSession)
    session.add = Mock()
    session.commit = AsyncMock()
    session.refresh = AsyncMock()
    session.execute = AsyncMock()
    return session


@pytest.fixture
def rss_service(db_session):
    """Create RSSSourceService instance."""
    from app.services.rss_source_service import RSSSourceService
    return RSSSourceService(db_session)


class TestRSSSourceCreate:
    """Test RSS source creation."""

    @pytest.mark.asyncio
    async def test_create_rss_source_success(self, rss_service, db_session):
        """Should create RSS source with valid data."""
        # Arrange
        rss_name = "Tech News"
        feed_url = "https://example.com/feed.xml"
        rss_areas = ["technology", "AI"]
        fetch_interval_minutes = 60

        # Mock RSSSource model
        with patch("app.services.rss_source_service.RSSSource") as MockRSSSource:
            mock_instance = Mock()
            mock_instance.rss_id = 1
            MockRSSSource.return_value = mock_instance

            # Act
            result = await rss_service.create_rss_source(
                rss_name=rss_name,
                feed_url=feed_url,
                rss_areas=rss_areas,
                fetch_interval_minutes=fetch_interval_minutes
            )

            # Assert
            MockRSSSource.assert_called_once()
            call_args = MockRSSSource.call_args[1]
            assert call_args["rss_name"] == rss_name
            assert call_args["feed_url"] == feed_url
            assert call_args["rss_areas"] == rss_areas
            assert call_args["fetch_interval_minutes"] == fetch_interval_minutes
            assert call_args["is_active"] is True
            db_session.add.assert_called_once()
            db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_rss_source_invalid_url(self, rss_service):
        """Should reject invalid URL."""
        # Arrange
        rss_name = "Tech News"
        feed_url = "http://not a valid url with spaces"

        # Act & Assert
        with pytest.raises(ValueError, match="Invalid URL"):
            await rss_service.create_rss_source(
                rss_name=rss_name,
                feed_url=feed_url
            )

    @pytest.mark.asyncio
    async def test_create_rss_source_invalid_scheme(self, rss_service):
        """Should reject non-HTTP(S) URL schemes (SSRF prevention)."""
        # Arrange
        rss_name = "Tech News"
        feed_url = "file:///etc/passwd"

        # Act & Assert
        with pytest.raises(ValueError, match="Only http:// and https:// URLs are allowed"):
            await rss_service.create_rss_source(
                rss_name=rss_name,
                feed_url=feed_url
            )

    @pytest.mark.asyncio
    async def test_create_rss_source_invalid_fetch_interval_too_low(self, rss_service):
        """Should reject fetch interval below minimum (15 minutes)."""
        # Arrange
        rss_name = "Tech News"
        feed_url = "https://example.com/feed.xml"
        fetch_interval_minutes = 10  # Too low

        # Act & Assert
        with pytest.raises(ValueError, match="Fetch interval must be between 15 and 1440 minutes"):
            await rss_service.create_rss_source(
                rss_name=rss_name,
                feed_url=feed_url,
                fetch_interval_minutes=fetch_interval_minutes
            )

    @pytest.mark.asyncio
    async def test_create_rss_source_invalid_fetch_interval_too_high(self, rss_service):
        """Should reject fetch interval above maximum (1440 minutes)."""
        # Arrange
        rss_name = "Tech News"
        feed_url = "https://example.com/feed.xml"
        fetch_interval_minutes = 2000  # Too high

        # Act & Assert
        with pytest.raises(ValueError, match="Fetch interval must be between 15 and 1440 minutes"):
            await rss_service.create_rss_source(
                rss_name=rss_name,
                feed_url=feed_url,
                fetch_interval_minutes=fetch_interval_minutes
            )


class TestRSSSourceRead:
    """Test RSS source retrieval."""

    @pytest.mark.asyncio
    async def test_get_rss_source_found(self, rss_service, db_session):
        """Should retrieve RSS source by ID."""
        # Arrange
        rss_id = 1
        mock_rss = Mock()
        mock_rss.rss_id = rss_id

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_rss)
        db_session.execute.return_value = mock_result

        # Act
        result = await rss_service.get_rss_source(rss_id)

        # Assert
        assert result == mock_rss
        db_session.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_rss_source_not_found(self, rss_service, db_session):
        """Should return None when RSS source not found."""
        # Arrange
        rss_id = 999

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=None)
        db_session.execute.return_value = mock_result

        # Act
        result = await rss_service.get_rss_source(rss_id)

        # Assert
        assert result is None


class TestRSSSourceUpdate:
    """Test RSS source updates."""

    @pytest.mark.asyncio
    async def test_update_rss_source_success(self, rss_service, db_session):
        """Should update RSS source fields."""
        # Arrange
        rss_id = 1
        mock_rss = Mock()
        mock_rss.rss_id = rss_id

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_rss)
        db_session.execute.return_value = mock_result

        new_name = "Updated Tech News"
        new_url = "https://new.example.com/feed.xml"

        # Act
        result = await rss_service.update_rss_source(
            rss_id=rss_id,
            rss_name=new_name,
            feed_url=new_url
        )

        # Assert
        assert mock_rss.rss_name == new_name
        assert mock_rss.feed_url == new_url
        db_session.commit.assert_called_once()
        db_session.refresh.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_rss_source_not_found(self, rss_service, db_session):
        """Should raise error when RSS source not found."""
        # Arrange
        rss_id = 999

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=None)
        db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="RSS source 999 not found"):
            await rss_service.update_rss_source(
                rss_id=rss_id,
                rss_name="New Name"
            )

    @pytest.mark.asyncio
    async def test_update_rss_source_invalid_url(self, rss_service, db_session):
        """Should reject invalid URL in update."""
        # Arrange
        rss_id = 1
        mock_rss = Mock()

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_rss)
        db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="Invalid URL"):
            await rss_service.update_rss_source(
                rss_id=rss_id,
                feed_url="invalid-url"
            )


class TestRSSSourceDelete:
    """Test RSS source deletion (soft delete)."""

    @pytest.mark.asyncio
    async def test_delete_rss_source_success(self, rss_service, db_session):
        """Should soft delete RSS source (set is_active=false)."""
        # Arrange
        rss_id = 1
        mock_rss = Mock()
        mock_rss.rss_id = rss_id
        mock_rss.is_active = True

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_rss)
        db_session.execute.return_value = mock_result

        # Act
        await rss_service.delete_rss_source(rss_id)

        # Assert
        assert mock_rss.is_active is False
        db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_rss_source_not_found(self, rss_service, db_session):
        """Should raise error when RSS source not found."""
        # Arrange
        rss_id = 999

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=None)
        db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="RSS source 999 not found"):
            await rss_service.delete_rss_source(rss_id)


class TestRSSSourceList:
    """Test RSS source listing with pagination."""

    @pytest.mark.asyncio
    async def test_list_rss_sources_default_pagination(self, rss_service, db_session):
        """Should list RSS sources with default pagination."""
        # Arrange
        mock_sources = [Mock(), Mock(), Mock()]

        # Mock count query
        count_result = Mock()
        count_result.scalar = Mock(return_value=3)

        # Mock list query
        list_result = Mock()
        list_result.scalars = Mock(return_value=Mock(all=Mock(return_value=mock_sources)))

        db_session.execute.side_effect = [count_result, list_result]

        # Act
        result = await rss_service.list_rss_sources(page=1, page_size=20)

        # Assert
        assert result["items"] == mock_sources
        assert result["total_count"] == 3
        assert result["page"] == 1
        assert result["page_size"] == 20

    @pytest.mark.asyncio
    async def test_list_rss_sources_filter_active(self, rss_service, db_session):
        """Should filter RSS sources by active status."""
        # Arrange
        mock_sources = [Mock()]

        count_result = Mock()
        count_result.scalar = Mock(return_value=1)

        list_result = Mock()
        list_result.scalars = Mock(return_value=Mock(all=Mock(return_value=mock_sources)))

        db_session.execute.side_effect = [count_result, list_result]

        # Act
        result = await rss_service.list_rss_sources(is_active=True)

        # Assert
        assert result["total_count"] == 1
        assert len(result["items"]) == 1


class TestRSSSourceManualFetch:
    """Test manual RSS fetch triggering."""

    @pytest.mark.asyncio
    async def test_trigger_manual_fetch_success(self, rss_service, db_session):
        """Should trigger manual RSS fetch for active source."""
        # Arrange
        rss_id = 1
        mock_rss = Mock()
        mock_rss.rss_id = rss_id
        mock_rss.rss_name = "Tech News"
        mock_rss.is_active = True

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_rss)
        db_session.execute.return_value = mock_result

        # Mock TaskQueueService
        with patch("app.services.rss_source_service.TaskQueueService") as MockTaskService:
            mock_task_service = Mock()
            mock_task_service.enqueue = AsyncMock(return_value=123)
            MockTaskService.return_value = mock_task_service

            # Act
            result = await rss_service.trigger_manual_fetch(rss_id)

            # Assert
            assert result["task_id"] == 123
            assert "Tech News" in result["message"]
            mock_task_service.enqueue.assert_called_once_with(
                task_type="rss_fetch_single",
                payload={"source_id": rss_id},
                priority=5
            )

    @pytest.mark.asyncio
    async def test_trigger_manual_fetch_not_found(self, rss_service, db_session):
        """Should raise error when RSS source not found."""
        # Arrange
        rss_id = 999

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=None)
        db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="RSS source 999 not found"):
            await rss_service.trigger_manual_fetch(rss_id)

    @pytest.mark.asyncio
    async def test_trigger_manual_fetch_inactive_source(self, rss_service, db_session):
        """Should raise error when RSS source is not active."""
        # Arrange
        rss_id = 1
        mock_rss = Mock()
        mock_rss.rss_id = rss_id
        mock_rss.is_active = False

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_rss)
        db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="RSS source 1 is not active"):
            await rss_service.trigger_manual_fetch(rss_id)
