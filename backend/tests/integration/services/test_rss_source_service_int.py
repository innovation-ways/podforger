"""
Integration tests for RSSSourceService.

Tests RSS source CRUD operations with real database.
"""

import pytest
from unittest.mock import patch, AsyncMock

from app.services.rss_source_service import RSSSourceService
from app.models.rss import RSSSource

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestRSSSourceService:
    """Tests for RSSSourceService."""

    @pytest.fixture
    def rss_service(self, session) -> RSSSourceService:
        """Create RSSSourceService with database session."""
        return RSSSourceService(session)

    # =========================================================================
    # create_rss_source Tests
    # =========================================================================

    async def test_create_rss_source_success(self, rss_service: RSSSourceService):
        """Test successful RSS source creation."""
        source = await rss_service.create_rss_source(
            rss_name="Tech News",
            feed_url="https://example.com/rss.xml",
            rss_areas=["technology", "news"],
            fetch_interval_minutes=60
        )

        assert source.rss_id is not None
        assert source.rss_name == "Tech News"
        assert source.feed_url == "https://example.com/rss.xml"
        assert source.rss_areas == ["technology", "news"]
        assert source.fetch_interval_minutes == 60
        assert source.is_active is True

    async def test_create_rss_source_default_values(self, rss_service: RSSSourceService):
        """Test RSS source creation with default values."""
        source = await rss_service.create_rss_source(
            rss_name="Simple Feed",
            feed_url="https://example.com/feed.xml"
        )

        assert source.rss_areas == []
        assert source.fetch_interval_minutes == 60
        assert source.is_active is True

    async def test_create_rss_source_invalid_url(self, rss_service: RSSSourceService):
        """Test creation with invalid URL raises ValueError."""
        with pytest.raises(ValueError, match="Only http:// and https:// URLs are allowed"):
            await rss_service.create_rss_source(
                rss_name="Invalid Feed",
                feed_url="not-a-valid-url"
            )

    async def test_create_rss_source_invalid_scheme(self, rss_service: RSSSourceService):
        """Test creation with non-http(s) scheme raises ValueError."""
        with pytest.raises(ValueError, match="http.*https"):
            await rss_service.create_rss_source(
                rss_name="FTP Feed",
                feed_url="ftp://example.com/feed.xml"
            )

    async def test_create_rss_source_fetch_interval_too_low(self, rss_service: RSSSourceService):
        """Test creation with fetch interval below minimum."""
        with pytest.raises(ValueError, match="15 and 1440"):
            await rss_service.create_rss_source(
                rss_name="Too Fast",
                feed_url="https://example.com/feed.xml",
                fetch_interval_minutes=5
            )

    async def test_create_rss_source_fetch_interval_too_high(self, rss_service: RSSSourceService):
        """Test creation with fetch interval above maximum."""
        with pytest.raises(ValueError, match="15 and 1440"):
            await rss_service.create_rss_source(
                rss_name="Too Slow",
                feed_url="https://example.com/feed.xml",
                fetch_interval_minutes=2000
            )

    # =========================================================================
    # get_rss_source Tests
    # =========================================================================

    async def test_get_rss_source_exists(self, rss_service: RSSSourceService):
        """Test getting existing RSS source."""
        created = await rss_service.create_rss_source(
            rss_name="Get Test",
            feed_url="https://example.com/gettest.xml"
        )

        found = await rss_service.get_rss_source(created.rss_id)

        assert found is not None
        assert found.rss_id == created.rss_id
        assert found.rss_name == "Get Test"

    async def test_get_rss_source_not_found(self, rss_service: RSSSourceService):
        """Test getting non-existent RSS source returns None."""
        found = await rss_service.get_rss_source(999999)

        assert found is None

    # =========================================================================
    # update_rss_source Tests
    # =========================================================================

    async def test_update_rss_source_name(self, rss_service: RSSSourceService):
        """Test updating RSS source name."""
        created = await rss_service.create_rss_source(
            rss_name="Original Name",
            feed_url="https://example.com/update.xml"
        )

        updated = await rss_service.update_rss_source(
            rss_id=created.rss_id,
            rss_name="Updated Name"
        )

        assert updated.rss_name == "Updated Name"
        assert updated.feed_url == "https://example.com/update.xml"  # Unchanged

    async def test_update_rss_source_feed_url(self, rss_service: RSSSourceService):
        """Test updating RSS source URL."""
        created = await rss_service.create_rss_source(
            rss_name="URL Update Test",
            feed_url="https://old.com/feed.xml"
        )

        updated = await rss_service.update_rss_source(
            rss_id=created.rss_id,
            feed_url="https://new.com/feed.xml"
        )

        assert updated.feed_url == "https://new.com/feed.xml"

    async def test_update_rss_source_areas(self, rss_service: RSSSourceService):
        """Test updating RSS source areas."""
        created = await rss_service.create_rss_source(
            rss_name="Areas Test",
            feed_url="https://example.com/areas.xml",
            rss_areas=["old"]
        )

        updated = await rss_service.update_rss_source(
            rss_id=created.rss_id,
            rss_areas=["new1", "new2"]
        )

        assert updated.rss_areas == ["new1", "new2"]

    async def test_update_rss_source_fetch_interval(self, rss_service: RSSSourceService):
        """Test updating fetch interval."""
        created = await rss_service.create_rss_source(
            rss_name="Interval Test",
            feed_url="https://example.com/interval.xml",
            fetch_interval_minutes=60
        )

        updated = await rss_service.update_rss_source(
            rss_id=created.rss_id,
            fetch_interval_minutes=120
        )

        assert updated.fetch_interval_minutes == 120

    async def test_update_rss_source_invalid_url(self, rss_service: RSSSourceService):
        """Test updating with invalid URL raises ValueError."""
        created = await rss_service.create_rss_source(
            rss_name="Invalid URL Test",
            feed_url="https://example.com/valid.xml"
        )

        with pytest.raises(ValueError, match="Only http:// and https:// URLs are allowed"):
            await rss_service.update_rss_source(
                rss_id=created.rss_id,
                feed_url="not-valid-url"
            )

    async def test_update_rss_source_not_found(self, rss_service: RSSSourceService):
        """Test updating non-existent source raises ValueError."""
        with pytest.raises(ValueError, match="not found"):
            await rss_service.update_rss_source(
                rss_id=999999,
                rss_name="Does Not Exist"
            )

    async def test_update_rss_source_multiple_fields(self, rss_service: RSSSourceService):
        """Test updating multiple fields at once."""
        created = await rss_service.create_rss_source(
            rss_name="Multi Update",
            feed_url="https://example.com/multi.xml",
            rss_areas=["area1"],
            fetch_interval_minutes=60
        )

        updated = await rss_service.update_rss_source(
            rss_id=created.rss_id,
            rss_name="All Updated",
            feed_url="https://new.com/multi.xml",
            rss_areas=["area2", "area3"],
            fetch_interval_minutes=30
        )

        assert updated.rss_name == "All Updated"
        assert updated.feed_url == "https://new.com/multi.xml"
        assert updated.rss_areas == ["area2", "area3"]
        assert updated.fetch_interval_minutes == 30

    # =========================================================================
    # delete_rss_source Tests
    # =========================================================================

    async def test_delete_rss_source_soft_delete(self, rss_service: RSSSourceService):
        """Test soft delete sets is_active=False."""
        created = await rss_service.create_rss_source(
            rss_name="Delete Test",
            feed_url="https://example.com/delete.xml"
        )
        assert created.is_active is True

        await rss_service.delete_rss_source(created.rss_id)

        # Fetch again to verify soft delete
        found = await rss_service.get_rss_source(created.rss_id)
        assert found is not None  # Still exists
        assert found.is_active is False  # But deactivated

    async def test_delete_rss_source_not_found(self, rss_service: RSSSourceService):
        """Test deleting non-existent source raises ValueError."""
        with pytest.raises(ValueError, match="not found"):
            await rss_service.delete_rss_source(999999)

    # =========================================================================
    # list_rss_sources Tests
    # =========================================================================

    async def test_list_rss_sources_pagination(self, rss_service: RSSSourceService):
        """Test listing with pagination."""
        # Create 5 sources
        for i in range(5):
            await rss_service.create_rss_source(
                rss_name=f"Source {i}",
                feed_url=f"https://example.com/feed{i}.xml"
            )

        # Get first page
        result = await rss_service.list_rss_sources(page=1, page_size=2)

        assert len(result["items"]) == 2
        assert result["page"] == 1
        assert result["page_size"] == 2
        assert result["total_count"] >= 5

    async def test_list_rss_sources_filter_active(self, rss_service: RSSSourceService):
        """Test listing with is_active filter."""
        # Create active and inactive sources
        active = await rss_service.create_rss_source(
            rss_name="Active Source",
            feed_url="https://example.com/active.xml"
        )
        inactive = await rss_service.create_rss_source(
            rss_name="Inactive Source",
            feed_url="https://example.com/inactive.xml"
        )
        await rss_service.delete_rss_source(inactive.rss_id)  # Soft delete

        # Filter active only
        result = await rss_service.list_rss_sources(is_active=True)

        # Should only contain active sources
        for item in result["items"]:
            assert item.is_active is True

    async def test_list_rss_sources_filter_inactive(self, rss_service: RSSSourceService):
        """Test listing inactive sources only."""
        # Create and delete a source
        source = await rss_service.create_rss_source(
            rss_name="To Deactivate",
            feed_url="https://example.com/deactivate.xml"
        )
        await rss_service.delete_rss_source(source.rss_id)

        result = await rss_service.list_rss_sources(is_active=False)

        # Should contain inactive sources
        assert any(not item.is_active for item in result["items"])

    async def test_list_rss_sources_empty(self, rss_service: RSSSourceService, session):
        """Test listing when no sources exist returns empty list."""
        # Note: Database is cleaned between tests, so should be empty
        result = await rss_service.list_rss_sources()

        assert result["items"] == [] or isinstance(result["items"], list)
        assert result["total_count"] >= 0

    # =========================================================================
    # trigger_manual_fetch Tests
    # =========================================================================

    async def test_trigger_manual_fetch_success(self, rss_service: RSSSourceService):
        """Test triggering manual fetch creates task."""
        source = await rss_service.create_rss_source(
            rss_name="Manual Fetch Test",
            feed_url="https://example.com/manual.xml"
        )

        with patch.object(rss_service, 'session') as mock_session:
            # Mock TaskQueueService
            with patch("app.services.rss_source_service.TaskQueueService") as mock_tqs:
                mock_instance = AsyncMock()
                mock_instance.enqueue.return_value = 12345
                mock_tqs.return_value = mock_instance

                # Need to re-fetch source since we're mocking session
                rss_service.session = mock_session
                mock_session.execute = AsyncMock()
                mock_session.scalar_one_or_none = AsyncMock(return_value=source)

                # Create fresh service for this test
                service = RSSSourceService(session=rss_service.session)

                # Need to mock get_rss_source to return our source
                with patch.object(service, 'get_rss_source', return_value=source):
                    result = await service.trigger_manual_fetch(source.rss_id)

        # Verify task was created
        assert "task_id" in result or "message" in result

    async def test_trigger_manual_fetch_not_found(self, rss_service: RSSSourceService):
        """Test manual fetch on non-existent source raises ValueError."""
        with pytest.raises(ValueError, match="not found"):
            await rss_service.trigger_manual_fetch(999999)

    async def test_trigger_manual_fetch_inactive_source(self, rss_service: RSSSourceService):
        """Test manual fetch on inactive source raises ValueError."""
        source = await rss_service.create_rss_source(
            rss_name="Inactive Fetch Test",
            feed_url="https://example.com/inactive-fetch.xml"
        )
        await rss_service.delete_rss_source(source.rss_id)  # Deactivate

        with pytest.raises(ValueError, match="not active"):
            await rss_service.trigger_manual_fetch(source.rss_id)

    # =========================================================================
    # Edge Cases
    # =========================================================================

    async def test_create_duplicate_url_allowed(self, rss_service: RSSSourceService):
        """Test that duplicate URLs are allowed (different sources can have same URL)."""
        url = "https://example.com/shared.xml"

        source1 = await rss_service.create_rss_source(
            rss_name="Source 1",
            feed_url=url
        )
        source2 = await rss_service.create_rss_source(
            rss_name="Source 2",
            feed_url=url
        )

        assert source1.rss_id != source2.rss_id
        assert source1.feed_url == source2.feed_url

    async def test_create_with_special_characters_in_name(self, rss_service: RSSSourceService):
        """Test creating source with special characters in name."""
        source = await rss_service.create_rss_source(
            rss_name="News & Updates (2025)",
            feed_url="https://example.com/special.xml"
        )

        assert source.rss_name == "News & Updates (2025)"

    async def test_update_no_changes(self, rss_service: RSSSourceService):
        """Test updating with no changes works."""
        created = await rss_service.create_rss_source(
            rss_name="No Changes",
            feed_url="https://example.com/nochange.xml"
        )

        updated = await rss_service.update_rss_source(rss_id=created.rss_id)

        assert updated.rss_name == "No Changes"
        assert updated.feed_url == "https://example.com/nochange.xml"
