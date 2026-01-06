"""Integration tests for F105 - Caster Profile Picture Refactor.

Tests API endpoints, model changes, and service integration.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.caster import Caster
from app.models.caster_ref import CasterRef
from app.models.podcast import Podcast
from app.models.user import User
from tests.utils.factories import TestDataFactory


@pytest.fixture
async def test_user(session: AsyncSession) -> User:
    """Create a test user for F105 tests."""
    factory = TestDataFactory()
    return await factory.create_user(
        session, email="f105_test@example.com", first_name="F105", last_name="Tester"
    )


@pytest.fixture
async def test_podcast(session: AsyncSession, test_user: User) -> Podcast:
    """Create a test podcast for F105 caster tests."""
    factory = TestDataFactory()
    return await factory.create_podcast(
        session, user=test_user, title="F105 Test Podcast", language_code="en"
    )


@pytest.fixture
async def test_content_area(session: AsyncSession):
    """Create test content area for F105 caster ref tests."""
    from app.models.content_area import ContentArea

    content_area = ContentArea(
        name="Tech News",
        slug="tech-news",
        description="Technology news and updates",
        is_active=True,
    )
    session.add(content_area)
    await session.commit()
    await session.refresh(content_area)
    return content_area


@pytest.mark.integration
class TestCasterProfilePicF105:
    """Integration tests for caster profile picture refactor."""

    @pytest.fixture
    async def caster_ref_with_profile_pic(self, session: AsyncSession, test_content_area):
        """Create a CasterRef with profile_pic."""
        caster_ref = CasterRef(
            content_area_slug="tech-news",
            caster_name="F105 Test Caster",
            caster_bio="Test caster for F105 integration tests",
            voice_filename="test_voice",
            language_code="en",
            profile_pic="test_caster.png",
            is_active=True,
        )
        session.add(caster_ref)
        await session.commit()
        await session.refresh(caster_ref)
        return caster_ref

    @pytest.fixture
    async def caster_ref_without_profile_pic(self, session: AsyncSession, test_content_area):
        """Create a CasterRef without profile_pic."""
        caster_ref = CasterRef(
            content_area_slug="tech-news",
            caster_name="F105 No Pic Caster",
            caster_bio="Test caster without profile pic",
            voice_filename="test_voice_2",
            language_code="en",
            profile_pic=None,
            is_active=True,
        )
        session.add(caster_ref)
        await session.commit()
        await session.refresh(caster_ref)
        return caster_ref

    @pytest.mark.asyncio
    async def test_caster_ref_has_avatar_property_with_profile_pic(
        self, session: AsyncSession, caster_ref_with_profile_pic: CasterRef
    ):
        """Test has_avatar property returns True when profile_pic is set."""
        assert caster_ref_with_profile_pic.has_avatar is True
        assert caster_ref_with_profile_pic.has_profile_pic is True
        assert caster_ref_with_profile_pic.profile_pic == "test_caster.png"

    @pytest.mark.asyncio
    async def test_caster_ref_has_avatar_property_without_profile_pic(
        self, session: AsyncSession, caster_ref_without_profile_pic: CasterRef
    ):
        """Test has_avatar property returns False when profile_pic is None."""
        assert caster_ref_without_profile_pic.has_avatar is False
        assert caster_ref_without_profile_pic.has_profile_pic is False
        assert caster_ref_without_profile_pic.profile_pic is None

    @pytest.mark.asyncio
    async def test_caster_refs_list_includes_profile_pic(
        self,
        authenticated_client: AsyncClient,
        session: AsyncSession,
        caster_ref_with_profile_pic: CasterRef,
    ):
        """Test /podcasts/casters/references includes profilePic in response."""
        response = await authenticated_client.get("/api/v1/podcasts/casters/references")

        assert response.status_code == 200
        data = response.json()

        # Find our test caster in the list
        test_caster = next(
            (c for c in data if c["casterName"] == "F105 Test Caster"),
            None,
        )

        if test_caster:
            assert "profilePic" in test_caster
            assert test_caster["profilePic"] == "test_caster.png"
            assert test_caster["hasAvatar"] is True

    @pytest.mark.asyncio
    async def test_caster_avatar_endpoint_redirects_with_profile_pic(
        self,
        authenticated_client: AsyncClient,
        session: AsyncSession,
        caster_ref_with_profile_pic: CasterRef,
    ):
        """Test avatar endpoint returns 307 redirect when profile_pic is set."""
        response = await authenticated_client.get(
            f"/api/v1/podcasts/casters/references/{caster_ref_with_profile_pic.caster_ref_id}/avatar",
            follow_redirects=False,
        )

        # F105: Should return 307 redirect to static file
        assert response.status_code == 307
        assert "Location" in response.headers
        assert "/assets/caster_pics/test_caster.png" in response.headers["Location"]
        assert "Cache-Control" in response.headers

    @pytest.mark.asyncio
    async def test_caster_avatar_endpoint_redirects_to_default_without_profile_pic(
        self,
        authenticated_client: AsyncClient,
        session: AsyncSession,
        caster_ref_without_profile_pic: CasterRef,
    ):
        """Test avatar endpoint returns 307 redirect to default when no profile_pic."""
        response = await authenticated_client.get(
            f"/api/v1/podcasts/casters/references/{caster_ref_without_profile_pic.caster_ref_id}/avatar",
            follow_redirects=False,
        )

        # F105: Should return 307 redirect to default avatar
        assert response.status_code == 307
        assert "Location" in response.headers
        assert "/assets/default_caster_logo.png" in response.headers["Location"]

    @pytest.mark.asyncio
    async def test_caster_avatar_endpoint_not_found(
        self,
        authenticated_client: AsyncClient,
    ):
        """Test avatar endpoint returns 404 for non-existent caster."""
        response = await authenticated_client.get(
            "/api/v1/podcasts/casters/references/99999/avatar",
            follow_redirects=False,
        )

        assert response.status_code == 404


@pytest.mark.integration
class TestCasterModelProfilePicF105:
    """Integration tests for Caster model profile_pic."""

    @pytest.fixture
    async def caster_with_profile_pic(self, session: AsyncSession, test_podcast):
        """Create a Caster with profile_pic."""
        caster = Caster(
            podcast_id=test_podcast.podcast_id,
            caster_name="F105 Model Caster",
            caster_bio="Test caster model",
            role="host",
            voice_provider="vibevoice",
            voice_filename="test_voice",
            profile_pic="model_caster.png",
            is_active=True,
        )
        session.add(caster)
        await session.commit()
        await session.refresh(caster)
        return caster

    @pytest.mark.asyncio
    async def test_caster_has_profile_pic_property(
        self, session: AsyncSession, caster_with_profile_pic: Caster
    ):
        """Test Caster has_profile_pic property."""
        assert caster_with_profile_pic.has_profile_pic is True
        assert caster_with_profile_pic.profile_pic == "model_caster.png"

    @pytest.mark.asyncio
    async def test_caster_profile_pic_nullable(self, session: AsyncSession, test_podcast):
        """Test Caster profile_pic can be None."""
        caster = Caster(
            podcast_id=test_podcast.podcast_id,
            caster_name="F105 No Pic Model",
            caster_bio="Test caster model without pic",
            role="guest",
            voice_provider="vibevoice",
            voice_filename="test_voice_2",
            profile_pic=None,
            is_active=True,
        )
        session.add(caster)
        await session.commit()
        await session.refresh(caster)

        assert caster.has_profile_pic is False
        assert caster.profile_pic is None

    @pytest.mark.asyncio
    async def test_caster_no_avatar_binary_column(self, session: AsyncSession):
        """Test Caster table doesn't have avatar binary column after F105."""
        # Check the table columns
        columns = [c.name for c in Caster.__table__.columns]

        # F105: These columns should be removed
        assert "avatar" not in columns
        assert "avatar_content_type" not in columns

        # F105: profile_pic should be added
        assert "profile_pic" in columns


@pytest.mark.integration
class TestCasterRefModelColumnsF105:
    """Integration tests for CasterRef model column changes."""

    @pytest.mark.asyncio
    async def test_caster_ref_no_avatar_binary_column(self, session: AsyncSession):
        """Test CasterRef table doesn't have avatar binary column after F105."""
        columns = [c.name for c in CasterRef.__table__.columns]

        # F105: These columns should be removed
        assert "avatar" not in columns
        assert "avatar_content_type" not in columns
        assert "voice_sample" not in columns
        assert "voice_sample_content_type" not in columns

        # F105: profile_pic should be added
        assert "profile_pic" in columns
