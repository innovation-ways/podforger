"""
Unit tests for RSS Source Service.

Tests RSS source CRUD operations with URL validation and SSRF prevention.
Follows TDD principles with comprehensive coverage of:
- Create operations with validation
- Read operations
- Update operations with validation
- Delete operations (soft delete)
- List operations with pagination and filtering
- Manual fetch triggering
- Edge cases and error handling
"""

import pytest
from unittest.mock import AsyncMock, Mock, patch, call
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.rss_source_service import RSSSourceService
from app.models.rss import RSSSource


@pytest.fixture
async def db_session():
    """Create mock database session for testing."""
    session = AsyncMock(spec=AsyncSession)
    session.add = Mock()
    session.commit = AsyncMock()
    session.refresh = AsyncMock()
    session.execute = AsyncMock()
    return session


@pytest.fixture
def rss_service(db_session):
    """Create RSSSourceService instance with mocked session."""
    return RSSSourceService(db_session)


class TestRSSSourceServiceInit:
    """Test RSSSourceService initialization."""

    def test_init_with_session(self, db_session):
        """Should initialize service with database session."""
        # Act
        service = RSSSourceService(db_session)

        # Assert
        assert service.session == db_session


class TestRSSSourceCreate:
    """Test RSS source creation with validation."""

    @pytest.mark.asyncio
    async def test_create_rss_source_success_with_all_fields(self, rss_service, db_session):
        """Should create RSS source with all valid fields."""
        # Arrange
        rss_name = "Tech News"
        feed_url = "https://example.com/feed.xml"
        rss_areas = ["technology", "AI", "software"]
        fetch_interval_minutes = 60

        # Mock RSSSource model
        with patch("app.services.rss_source_service.RSSSource") as MockRSSSource:
            mock_instance = Mock()
            mock_instance.rss_id = 1
            mock_instance.rss_name = rss_name
            mock_instance.feed_url = feed_url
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
            db_session.add.assert_called_once_with(mock_instance)
            db_session.commit.assert_called_once()
            db_session.refresh.assert_called_once_with(mock_instance)
            assert result == mock_instance

    @pytest.mark.asyncio
    async def test_create_rss_source_success_with_defaults(self, rss_service, db_session):
        """Should create RSS source with default values when optionals not provided."""
        # Arrange
        rss_name = "Tech News"
        feed_url = "https://example.com/feed.xml"

        with patch("app.services.rss_source_service.RSSSource") as MockRSSSource:
            mock_instance = Mock()
            mock_instance.rss_id = 1
            MockRSSSource.return_value = mock_instance

            # Act
            result = await rss_service.create_rss_source(
                rss_name=rss_name,
                feed_url=feed_url
            )

            # Assert
            call_args = MockRSSSource.call_args[1]
            assert call_args["rss_areas"] == []  # Default empty list
            assert call_args["fetch_interval_minutes"] == 60  # Default value
            assert call_args["is_active"] is True

    @pytest.mark.asyncio
    async def test_create_rss_source_success_with_http_url(self, rss_service, db_session):
        """Should accept valid HTTP URL (not just HTTPS)."""
        # Arrange
        rss_name = "Tech News"
        feed_url = "http://example.com/feed.xml"

        with patch("app.services.rss_source_service.RSSSource") as MockRSSSource:
            mock_instance = Mock()
            MockRSSSource.return_value = mock_instance

            # Act
            result = await rss_service.create_rss_source(
                rss_name=rss_name,
                feed_url=feed_url
            )

            # Assert
            assert MockRSSSource.called
            call_args = MockRSSSource.call_args[1]
            assert call_args["feed_url"] == feed_url

    @pytest.mark.asyncio
    async def test_create_rss_source_with_minimum_fetch_interval(self, rss_service, db_session):
        """Should accept minimum fetch interval (15 minutes)."""
        # Arrange
        rss_name = "Tech News"
        feed_url = "https://example.com/feed.xml"
        fetch_interval_minutes = 15  # Minimum allowed

        with patch("app.services.rss_source_service.RSSSource") as MockRSSSource:
            mock_instance = Mock()
            MockRSSSource.return_value = mock_instance

            # Act
            result = await rss_service.create_rss_source(
                rss_name=rss_name,
                feed_url=feed_url,
                fetch_interval_minutes=fetch_interval_minutes
            )

            # Assert
            call_args = MockRSSSource.call_args[1]
            assert call_args["fetch_interval_minutes"] == 15

    @pytest.mark.asyncio
    async def test_create_rss_source_with_maximum_fetch_interval(self, rss_service, db_session):
        """Should accept maximum fetch interval (1440 minutes / 24 hours)."""
        # Arrange
        rss_name = "Tech News"
        feed_url = "https://example.com/feed.xml"
        fetch_interval_minutes = 1440  # Maximum allowed

        with patch("app.services.rss_source_service.RSSSource") as MockRSSSource:
            mock_instance = Mock()
            MockRSSSource.return_value = mock_instance

            # Act
            result = await rss_service.create_rss_source(
                rss_name=rss_name,
                feed_url=feed_url,
                fetch_interval_minutes=fetch_interval_minutes
            )

            # Assert
            call_args = MockRSSSource.call_args[1]
            assert call_args["fetch_interval_minutes"] == 1440

    @pytest.mark.asyncio
    async def test_create_rss_source_invalid_url_with_spaces(self, rss_service):
        """Should reject invalid URL with spaces."""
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
    async def test_create_rss_source_invalid_url_malformed(self, rss_service):
        """Should reject malformed URL."""
        # Arrange
        rss_name = "Tech News"
        feed_url = "not-a-url-at-all"

        # Act & Assert
        with pytest.raises(ValueError, match="Only http:// and https:// URLs are allowed"):
            await rss_service.create_rss_source(
                rss_name=rss_name,
                feed_url=feed_url
            )

    @pytest.mark.asyncio
    async def test_create_rss_source_invalid_scheme_file(self, rss_service):
        """Should reject file:// URL scheme (SSRF prevention)."""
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
    async def test_create_rss_source_invalid_scheme_ftp(self, rss_service):
        """Should reject ftp:// URL scheme (SSRF prevention)."""
        # Arrange
        rss_name = "Tech News"
        feed_url = "ftp://example.com/feed.xml"

        # Act & Assert
        with pytest.raises(ValueError, match="Only http:// and https:// URLs are allowed"):
            await rss_service.create_rss_source(
                rss_name=rss_name,
                feed_url=feed_url
            )

    @pytest.mark.asyncio
    async def test_create_rss_source_invalid_scheme_data(self, rss_service):
        """Should reject data:// URL scheme (SSRF prevention)."""
        # Arrange
        rss_name = "Tech News"
        feed_url = "data:text/html,<script>alert('xss')</script>"

        # Act & Assert
        with pytest.raises(ValueError, match="Only http:// and https:// URLs are allowed"):
            await rss_service.create_rss_source(
                rss_name=rss_name,
                feed_url=feed_url
            )

    @pytest.mark.asyncio
    async def test_create_rss_source_invalid_fetch_interval_too_low(self, rss_service):
        """Should reject fetch interval below minimum (< 15 minutes)."""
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
    async def test_create_rss_source_invalid_fetch_interval_zero(self, rss_service):
        """Should reject zero fetch interval."""
        # Arrange
        rss_name = "Tech News"
        feed_url = "https://example.com/feed.xml"
        fetch_interval_minutes = 0

        # Act & Assert
        with pytest.raises(ValueError, match="Fetch interval must be between 15 and 1440 minutes"):
            await rss_service.create_rss_source(
                rss_name=rss_name,
                feed_url=feed_url,
                fetch_interval_minutes=fetch_interval_minutes
            )

    @pytest.mark.asyncio
    async def test_create_rss_source_invalid_fetch_interval_negative(self, rss_service):
        """Should reject negative fetch interval."""
        # Arrange
        rss_name = "Tech News"
        feed_url = "https://example.com/feed.xml"
        fetch_interval_minutes = -1

        # Act & Assert
        with pytest.raises(ValueError, match="Fetch interval must be between 15 and 1440 minutes"):
            await rss_service.create_rss_source(
                rss_name=rss_name,
                feed_url=feed_url,
                fetch_interval_minutes=fetch_interval_minutes
            )

    @pytest.mark.asyncio
    async def test_create_rss_source_invalid_fetch_interval_too_high(self, rss_service):
        """Should reject fetch interval above maximum (> 1440 minutes)."""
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

    @pytest.mark.asyncio
    async def test_create_rss_source_empty_rss_areas(self, rss_service, db_session):
        """Should accept empty rss_areas list."""
        # Arrange
        rss_name = "Tech News"
        feed_url = "https://example.com/feed.xml"
        rss_areas = []

        with patch("app.services.rss_source_service.RSSSource") as MockRSSSource:
            mock_instance = Mock()
            MockRSSSource.return_value = mock_instance

            # Act
            result = await rss_service.create_rss_source(
                rss_name=rss_name,
                feed_url=feed_url,
                rss_areas=rss_areas
            )

            # Assert
            call_args = MockRSSSource.call_args[1]
            assert call_args["rss_areas"] == []


class TestRSSSourceRead:
    """Test RSS source retrieval operations."""

    @pytest.mark.asyncio
    async def test_get_rss_source_found(self, rss_service, db_session):
        """Should retrieve RSS source by ID when it exists."""
        # Arrange
        rss_id = 1
        mock_rss = Mock(spec=RSSSource)
        mock_rss.rss_id = rss_id
        mock_rss.rss_name = "Tech News"
        mock_rss.feed_url = "https://example.com/feed.xml"

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_rss)
        db_session.execute.return_value = mock_result

        # Act
        result = await rss_service.get_rss_source(rss_id)

        # Assert
        assert result == mock_rss
        assert result.rss_id == rss_id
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
        db_session.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_rss_source_with_zero_id(self, rss_service, db_session):
        """Should handle zero ID (edge case)."""
        # Arrange
        rss_id = 0

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=None)
        db_session.execute.return_value = mock_result

        # Act
        result = await rss_service.get_rss_source(rss_id)

        # Assert
        assert result is None


class TestRSSSourceUpdate:
    """Test RSS source update operations with validation."""

    @pytest.mark.asyncio
    async def test_update_rss_source_all_fields(self, rss_service, db_session):
        """Should update all RSS source fields."""
        # Arrange
        rss_id = 1
        mock_rss = Mock(spec=RSSSource)
        mock_rss.rss_id = rss_id

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_rss)
        db_session.execute.return_value = mock_result

        new_name = "Updated Tech News"
        new_url = "https://new.example.com/feed.xml"
        new_areas = ["tech", "science"]
        new_interval = 120

        # Act
        result = await rss_service.update_rss_source(
            rss_id=rss_id,
            rss_name=new_name,
            feed_url=new_url,
            rss_areas=new_areas,
            fetch_interval_minutes=new_interval
        )

        # Assert
        assert mock_rss.rss_name == new_name
        assert mock_rss.feed_url == new_url
        assert mock_rss.rss_areas == new_areas
        assert mock_rss.fetch_interval_minutes == new_interval
        db_session.commit.assert_called_once()
        db_session.refresh.assert_called_once_with(mock_rss)
        assert result == mock_rss

    @pytest.mark.asyncio
    async def test_update_rss_source_name_only(self, rss_service, db_session):
        """Should update only RSS name when other fields not provided."""
        # Arrange
        rss_id = 1
        mock_rss = Mock(spec=RSSSource)
        mock_rss.rss_id = rss_id
        original_url = "https://example.com/feed.xml"
        mock_rss.feed_url = original_url

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_rss)
        db_session.execute.return_value = mock_result

        new_name = "Updated Name"

        # Act
        result = await rss_service.update_rss_source(
            rss_id=rss_id,
            rss_name=new_name
        )

        # Assert
        assert mock_rss.rss_name == new_name
        assert mock_rss.feed_url == original_url  # Unchanged
        db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_rss_source_url_only(self, rss_service, db_session):
        """Should update only feed URL when other fields not provided."""
        # Arrange
        rss_id = 1
        mock_rss = Mock(spec=RSSSource)
        mock_rss.rss_id = rss_id
        original_name = "Tech News"
        mock_rss.rss_name = original_name

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_rss)
        db_session.execute.return_value = mock_result

        new_url = "https://new.example.com/feed.xml"

        # Act
        result = await rss_service.update_rss_source(
            rss_id=rss_id,
            feed_url=new_url
        )

        # Assert
        assert mock_rss.feed_url == new_url
        assert mock_rss.rss_name == original_name  # Unchanged

    @pytest.mark.asyncio
    async def test_update_rss_source_areas_only(self, rss_service, db_session):
        """Should update only RSS areas when other fields not provided."""
        # Arrange
        rss_id = 1
        mock_rss = Mock(spec=RSSSource)

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_rss)
        db_session.execute.return_value = mock_result

        new_areas = ["politics", "economy"]

        # Act
        result = await rss_service.update_rss_source(
            rss_id=rss_id,
            rss_areas=new_areas
        )

        # Assert
        assert mock_rss.rss_areas == new_areas

    @pytest.mark.asyncio
    async def test_update_rss_source_fetch_interval_only(self, rss_service, db_session):
        """Should update only fetch interval when other fields not provided."""
        # Arrange
        rss_id = 1
        mock_rss = Mock(spec=RSSSource)

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_rss)
        db_session.execute.return_value = mock_result

        new_interval = 180

        # Act
        result = await rss_service.update_rss_source(
            rss_id=rss_id,
            fetch_interval_minutes=new_interval
        )

        # Assert
        assert mock_rss.fetch_interval_minutes == new_interval

    @pytest.mark.asyncio
    async def test_update_rss_source_not_found(self, rss_service, db_session):
        """Should raise ValueError when RSS source not found."""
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

        # Commit should not be called if source not found
        db_session.commit.assert_not_called()

    @pytest.mark.asyncio
    async def test_update_rss_source_invalid_url(self, rss_service, db_session):
        """Should reject invalid URL in update."""
        # Arrange
        rss_id = 1
        mock_rss = Mock(spec=RSSSource)

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_rss)
        db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="Only http:// and https:// URLs are allowed"):
            await rss_service.update_rss_source(
                rss_id=rss_id,
                feed_url="invalid-url-without-protocol"
            )

        db_session.commit.assert_not_called()

    @pytest.mark.asyncio
    async def test_update_rss_source_invalid_scheme(self, rss_service, db_session):
        """Should reject non-HTTP(S) URL scheme in update."""
        # Arrange
        rss_id = 1
        mock_rss = Mock(spec=RSSSource)

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_rss)
        db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="Only http:// and https:// URLs are allowed"):
            await rss_service.update_rss_source(
                rss_id=rss_id,
                feed_url="ftp://example.com/feed.xml"
            )

    @pytest.mark.asyncio
    async def test_update_rss_source_invalid_fetch_interval_too_low(self, rss_service, db_session):
        """Should reject fetch interval below minimum in update."""
        # Arrange
        rss_id = 1
        mock_rss = Mock(spec=RSSSource)

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_rss)
        db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="Fetch interval must be between 15 and 1440 minutes"):
            await rss_service.update_rss_source(
                rss_id=rss_id,
                fetch_interval_minutes=10
            )

    @pytest.mark.asyncio
    async def test_update_rss_source_invalid_fetch_interval_too_high(self, rss_service, db_session):
        """Should reject fetch interval above maximum in update."""
        # Arrange
        rss_id = 1
        mock_rss = Mock(spec=RSSSource)

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_rss)
        db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="Fetch interval must be between 15 and 1440 minutes"):
            await rss_service.update_rss_source(
                rss_id=rss_id,
                fetch_interval_minutes=1500
            )

    @pytest.mark.asyncio
    async def test_update_rss_source_with_empty_areas(self, rss_service, db_session):
        """Should allow updating to empty RSS areas list."""
        # Arrange
        rss_id = 1
        mock_rss = Mock(spec=RSSSource)

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_rss)
        db_session.execute.return_value = mock_result

        # Act
        result = await rss_service.update_rss_source(
            rss_id=rss_id,
            rss_areas=[]
        )

        # Assert
        assert mock_rss.rss_areas == []


class TestRSSSourceDelete:
    """Test RSS source deletion (soft delete) operations."""

    @pytest.mark.asyncio
    async def test_delete_rss_source_success(self, rss_service, db_session):
        """Should soft delete RSS source by setting is_active to False."""
        # Arrange
        rss_id = 1
        mock_rss = Mock(spec=RSSSource)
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
    async def test_delete_rss_source_already_inactive(self, rss_service, db_session):
        """Should still mark as inactive even if already inactive."""
        # Arrange
        rss_id = 1
        mock_rss = Mock(spec=RSSSource)
        mock_rss.rss_id = rss_id
        mock_rss.is_active = False  # Already inactive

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
        """Should raise ValueError when RSS source not found."""
        # Arrange
        rss_id = 999

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=None)
        db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="RSS source 999 not found"):
            await rss_service.delete_rss_source(rss_id)

        # Should not commit if source not found
        db_session.commit.assert_not_called()


class TestRSSSourceList:
    """Test RSS source listing with pagination and filtering."""

    @pytest.mark.asyncio
    async def test_list_rss_sources_default_pagination(self, rss_service, db_session):
        """Should list RSS sources with default pagination (page 1, 20 items)."""
        # Arrange
        mock_sources = [Mock(spec=RSSSource) for _ in range(3)]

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
        assert db_session.execute.call_count == 2

    @pytest.mark.asyncio
    async def test_list_rss_sources_custom_page_size(self, rss_service, db_session):
        """Should respect custom page size."""
        # Arrange
        mock_sources = [Mock(spec=RSSSource) for _ in range(5)]

        count_result = Mock()
        count_result.scalar = Mock(return_value=10)

        list_result = Mock()
        list_result.scalars = Mock(return_value=Mock(all=Mock(return_value=mock_sources)))

        db_session.execute.side_effect = [count_result, list_result]

        # Act
        result = await rss_service.list_rss_sources(page=1, page_size=5)

        # Assert
        assert len(result["items"]) == 5
        assert result["page_size"] == 5
        assert result["total_count"] == 10

    @pytest.mark.asyncio
    async def test_list_rss_sources_second_page(self, rss_service, db_session):
        """Should handle pagination offset correctly for page 2."""
        # Arrange
        mock_sources = [Mock(spec=RSSSource) for _ in range(2)]

        count_result = Mock()
        count_result.scalar = Mock(return_value=12)

        list_result = Mock()
        list_result.scalars = Mock(return_value=Mock(all=Mock(return_value=mock_sources)))

        db_session.execute.side_effect = [count_result, list_result]

        # Act
        result = await rss_service.list_rss_sources(page=2, page_size=10)

        # Assert
        assert result["page"] == 2
        assert result["total_count"] == 12
        assert len(result["items"]) == 2

    @pytest.mark.asyncio
    async def test_list_rss_sources_filter_active_only(self, rss_service, db_session):
        """Should filter RSS sources by active status (True)."""
        # Arrange
        mock_sources = [Mock(spec=RSSSource)]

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

    @pytest.mark.asyncio
    async def test_list_rss_sources_filter_inactive_only(self, rss_service, db_session):
        """Should filter RSS sources by active status (False)."""
        # Arrange
        mock_sources = [Mock(spec=RSSSource) for _ in range(2)]

        count_result = Mock()
        count_result.scalar = Mock(return_value=2)

        list_result = Mock()
        list_result.scalars = Mock(return_value=Mock(all=Mock(return_value=mock_sources)))

        db_session.execute.side_effect = [count_result, list_result]

        # Act
        result = await rss_service.list_rss_sources(is_active=False)

        # Assert
        assert result["total_count"] == 2
        assert len(result["items"]) == 2

    @pytest.mark.asyncio
    async def test_list_rss_sources_no_filter(self, rss_service, db_session):
        """Should return all RSS sources when no filter applied."""
        # Arrange
        mock_sources = [Mock(spec=RSSSource) for _ in range(5)]

        count_result = Mock()
        count_result.scalar = Mock(return_value=5)

        list_result = Mock()
        list_result.scalars = Mock(return_value=Mock(all=Mock(return_value=mock_sources)))

        db_session.execute.side_effect = [count_result, list_result]

        # Act
        result = await rss_service.list_rss_sources()

        # Assert
        assert result["total_count"] == 5
        assert len(result["items"]) == 5

    @pytest.mark.asyncio
    async def test_list_rss_sources_empty_result(self, rss_service, db_session):
        """Should handle empty result set."""
        # Arrange
        count_result = Mock()
        count_result.scalar = Mock(return_value=0)

        list_result = Mock()
        list_result.scalars = Mock(return_value=Mock(all=Mock(return_value=[])))

        db_session.execute.side_effect = [count_result, list_result]

        # Act
        result = await rss_service.list_rss_sources()

        # Assert
        assert result["total_count"] == 0
        assert result["items"] == []
        assert result["page"] == 1
        assert result["page_size"] == 20


class TestRSSSourceManualFetch:
    """Test manual RSS fetch triggering."""

    @pytest.mark.asyncio
    async def test_trigger_manual_fetch_success(self, rss_service, db_session):
        """Should trigger manual RSS fetch for active source."""
        # Arrange
        rss_id = 1
        mock_rss = Mock(spec=RSSSource)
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
            assert "Manual fetch scheduled" in result["message"]
            MockTaskService.assert_called_once_with(db_session)
            mock_task_service.enqueue.assert_called_once_with(
                task_type="rss_fetch_single",
                payload={"source_id": rss_id},
                priority=5
            )

    @pytest.mark.asyncio
    async def test_trigger_manual_fetch_not_found(self, rss_service, db_session):
        """Should raise ValueError when RSS source not found."""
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
        """Should raise ValueError when RSS source is not active."""
        # Arrange
        rss_id = 1
        mock_rss = Mock(spec=RSSSource)
        mock_rss.rss_id = rss_id
        mock_rss.is_active = False

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_rss)
        db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="RSS source 1 is not active"):
            await rss_service.trigger_manual_fetch(rss_id)

    @pytest.mark.asyncio
    async def test_trigger_manual_fetch_high_priority(self, rss_service, db_session):
        """Should enqueue manual fetch with high priority (5)."""
        # Arrange
        rss_id = 1
        mock_rss = Mock(spec=RSSSource)
        mock_rss.rss_id = rss_id
        mock_rss.rss_name = "Tech News"
        mock_rss.is_active = True

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_rss)
        db_session.execute.return_value = mock_result

        with patch("app.services.rss_source_service.TaskQueueService") as MockTaskService:
            mock_task_service = Mock()
            mock_task_service.enqueue = AsyncMock(return_value=456)
            MockTaskService.return_value = mock_task_service

            # Act
            await rss_service.trigger_manual_fetch(rss_id)

            # Assert - verify high priority is used
            call_args = mock_task_service.enqueue.call_args
            assert call_args[1]["priority"] == 5

    @pytest.mark.asyncio
    async def test_trigger_manual_fetch_correct_payload(self, rss_service, db_session):
        """Should include correct source_id in task payload."""
        # Arrange
        rss_id = 42
        mock_rss = Mock(spec=RSSSource)
        mock_rss.rss_id = rss_id
        mock_rss.rss_name = "Tech News"
        mock_rss.is_active = True

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_rss)
        db_session.execute.return_value = mock_result

        with patch("app.services.rss_source_service.TaskQueueService") as MockTaskService:
            mock_task_service = Mock()
            mock_task_service.enqueue = AsyncMock(return_value=789)
            MockTaskService.return_value = mock_task_service

            # Act
            await rss_service.trigger_manual_fetch(rss_id)

            # Assert - verify correct payload
            call_args = mock_task_service.enqueue.call_args
            assert call_args[1]["payload"] == {"source_id": rss_id}
            assert call_args[1]["task_type"] == "rss_fetch_single"
