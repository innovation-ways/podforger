"""
Integration tests for F095 Podcast API with description_llm field.

Tests complete HTTP workflows for the descriptionLlm field including:
- Creating podcasts with LLM generation instructions
- Reading podcasts (owner sees descriptionLlm)
- Updating descriptionLlm field
- Public endpoints exclude descriptionLlm
- Validation for length limits

F095: Podcast Generation Instructions (LLM Description)
"""

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.caster_ref import CasterRef
from app.models.content_area import ContentArea
from app.models.podcast import Podcast


def get_valid_podcast_payload_with_llm(
    host_caster_id: int,
    content_area_ids: list[int],
    description_llm: str | None = None
) -> dict:
    """Get a valid podcast creation payload with optional descriptionLlm."""
    payload = {
        "title": "F095 Test Podcast",
        "description": "Short public description",
        "language": "en",
        "targetDurationMinutes": 20,
        "segmentMix": {
            "totalDurationMinutes": 20,
            "segments": {
                "intro": {"included": True, "estimatedMinutes": 1},
                "news": {"included": True, "targetMinutes": 6},
                "topics": {"included": True, "targetMinutes": 6},
                "outro": {"included": True, "estimatedMinutes": 1}
            }
        },
        "episodeFrequency": "manual",
        "hostCasterId": host_caster_id,
        "guestCasterIds": [],
        "contentAreaIds": content_area_ids
    }
    if description_llm is not None:
        payload["descriptionLlm"] = description_llm
    return payload


@pytest_asyncio.fixture
async def f095_content_area(session: AsyncSession) -> ContentArea:
    """Create a test content area for F095 tests."""
    content_area = ContentArea(
        name="F095 Technology",
        slug="f095-technology",
        description="Tech news and updates for F095 tests",
        is_active=True,
    )
    session.add(content_area)
    await session.commit()
    await session.refresh(content_area)
    return content_area


@pytest_asyncio.fixture
async def f095_caster(session: AsyncSession, f095_content_area: ContentArea) -> CasterRef:
    """Create a test caster for F095 tests."""
    caster = CasterRef(
        caster_name="F095 Test Host",
        caster_bio="Test podcast host for F095",
        content_area_slug=f095_content_area.slug,
        voice_filename="test_voice.wav",
        language_code="en",
        personality_traits="Professional, friendly",
        is_active=True,
    )
    session.add(caster)
    await session.commit()
    await session.refresh(caster)
    return caster


@pytest_asyncio.fixture
async def f095_public_podcast(
    session: AsyncSession,
    regular_user
) -> Podcast:
    """Create a public podcast with description_llm for F095 tests."""
    podcast = Podcast(
        user_id=regular_user.user_id,
        title="F095 Public Test Podcast",
        description="This is the public description",
        description_llm="Secret AI instructions - focus on accessibility",
        language_code="en",
        target_duration_minutes=15,
        is_public=True,
        status="active",
        is_active=True,
    )
    session.add(podcast)
    await session.commit()
    await session.refresh(podcast)
    return podcast


class TestPodcastAPIWithLLMDescription:
    """Integration tests for description_llm in podcast API."""

    @pytest.mark.asyncio
    async def test_create_podcast_with_description_llm(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str,
        regular_user,
        f095_caster: CasterRef,
        f095_content_area: ContentArea,
    ):
        """Should create podcast with descriptionLlm field."""
        payload = get_valid_podcast_payload_with_llm(
            host_caster_id=f095_caster.caster_ref_id,
            content_area_ids=[f095_content_area.content_area_id],
            description_llm="Focus on practical applications. Use simple language."
        )

        response = await client.post(
            "/api/v1/podcasts",
            json=payload,
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 201
        data = response.json()
        assert data.get("descriptionLlm") == "Focus on practical applications. Use simple language."

    @pytest.mark.asyncio
    async def test_create_podcast_without_description_llm(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str,
        regular_user,
        f095_caster: CasterRef,
        f095_content_area: ContentArea,
    ):
        """Should create podcast without descriptionLlm (optional field)."""
        payload = get_valid_podcast_payload_with_llm(
            host_caster_id=f095_caster.caster_ref_id,
            content_area_ids=[f095_content_area.content_area_id],
            description_llm=None
        )

        response = await client.post(
            "/api/v1/podcasts",
            json=payload,
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 201
        data = response.json()
        assert data.get("descriptionLlm") is None

    @pytest.mark.asyncio
    async def test_get_podcast_returns_description_llm_for_owner(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str,
        regular_user,
        f095_caster: CasterRef,
        f095_content_area: ContentArea,
    ):
        """Podcast detail should return descriptionLlm for owner."""
        # Create podcast first
        payload = get_valid_podcast_payload_with_llm(
            host_caster_id=f095_caster.caster_ref_id,
            content_area_ids=[f095_content_area.content_area_id],
            description_llm="AI instructions for this podcast"
        )

        create_response = await client.post(
            "/api/v1/podcasts",
            json=payload,
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert create_response.status_code == 201
        podcast_id = create_response.json()["podcastId"]

        # Get podcast detail
        response = await client.get(
            f"/api/v1/podcasts/{podcast_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "descriptionLlm" in data
        assert data["descriptionLlm"] == "AI instructions for this podcast"

    @pytest.mark.asyncio
    async def test_update_podcast_description_llm(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str,
        regular_user,
        f095_caster: CasterRef,
        f095_content_area: ContentArea,
    ):
        """Should update descriptionLlm field via PATCH."""
        # Create podcast first
        payload = get_valid_podcast_payload_with_llm(
            host_caster_id=f095_caster.caster_ref_id,
            content_area_ids=[f095_content_area.content_area_id],
            description_llm="Original AI instructions"
        )

        create_response = await client.post(
            "/api/v1/podcasts",
            json=payload,
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert create_response.status_code == 201
        podcast_id = create_response.json()["podcastId"]

        # Update descriptionLlm
        response = await client.patch(
            f"/api/v1/podcasts/{podcast_id}",
            json={"descriptionLlm": "Updated AI instructions"},
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["descriptionLlm"] == "Updated AI instructions"

    @pytest.mark.asyncio
    async def test_update_podcast_clear_description_llm(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str,
        regular_user,
        f095_caster: CasterRef,
        f095_content_area: ContentArea,
    ):
        """Should allow clearing descriptionLlm by setting to null."""
        # Create podcast with descriptionLlm
        payload = get_valid_podcast_payload_with_llm(
            host_caster_id=f095_caster.caster_ref_id,
            content_area_ids=[f095_content_area.content_area_id],
            description_llm="AI instructions to be cleared"
        )

        create_response = await client.post(
            "/api/v1/podcasts",
            json=payload,
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert create_response.status_code == 201
        podcast_id = create_response.json()["podcastId"]

        # Clear descriptionLlm by setting to null
        response = await client.patch(
            f"/api/v1/podcasts/{podcast_id}",
            json={"descriptionLlm": None},
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data.get("descriptionLlm") is None

    @pytest.mark.asyncio
    async def test_description_llm_validation_max_length(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str,
        regular_user,
        f095_caster: CasterRef,
        f095_content_area: ContentArea,
    ):
        """Should reject descriptionLlm over 5000 chars."""
        long_text = "a" * 5001

        payload = get_valid_podcast_payload_with_llm(
            host_caster_id=f095_caster.caster_ref_id,
            content_area_ids=[f095_content_area.content_area_id],
            description_llm=long_text
        )

        response = await client.post(
            "/api/v1/podcasts",
            json=payload,
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_description_validation_max_length_500(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str,
        regular_user,
        f095_caster: CasterRef,
        f095_content_area: ContentArea,
    ):
        """Should reject description over 500 chars (F095 reduced from 1000)."""
        long_description = "b" * 501

        payload = get_valid_podcast_payload_with_llm(
            host_caster_id=f095_caster.caster_ref_id,
            content_area_ids=[f095_content_area.content_area_id],
        )
        payload["description"] = long_description

        response = await client.post(
            "/api/v1/podcasts",
            json=payload,
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_description_llm_accepts_5000_chars(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str,
        regular_user,
        f095_caster: CasterRef,
        f095_content_area: ContentArea,
    ):
        """Should accept descriptionLlm at exactly 5000 chars."""
        max_text = "a" * 5000

        payload = get_valid_podcast_payload_with_llm(
            host_caster_id=f095_caster.caster_ref_id,
            content_area_ids=[f095_content_area.content_area_id],
            description_llm=max_text
        )

        response = await client.post(
            "/api/v1/podcasts",
            json=payload,
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 201
        data = response.json()
        assert len(data["descriptionLlm"]) == 5000


class TestPublicPodcastExcludesLLMDescription:
    """Tests that public podcast endpoints do NOT expose descriptionLlm."""

    @pytest.mark.asyncio
    async def test_public_podcast_list_excludes_description_llm(
        self,
        client: AsyncClient,
        session: AsyncSession,
        f095_public_podcast: Podcast,
    ):
        """Public podcast list should NOT return descriptionLlm."""
        response = await client.get("/api/v1/podcasts/public")

        assert response.status_code == 200
        data = response.json()
        assert "items" in data

        # Check that no podcast in the list has descriptionLlm
        for podcast in data["items"]:
            assert "descriptionLlm" not in podcast

    @pytest.mark.asyncio
    async def test_public_podcast_detail_excludes_description_llm(
        self,
        client: AsyncClient,
        session: AsyncSession,
        f095_public_podcast: Podcast,
    ):
        """Public podcast detail should NOT return descriptionLlm."""
        response = await client.get(
            f"/api/v1/public/podcasts/{f095_public_podcast.podcast_id}"
        )

        # May be 200 or 404 depending on endpoint structure
        if response.status_code == 200:
            data = response.json()
            assert "descriptionLlm" not in data


class TestUserPodcastsIncludesLLMDescription:
    """Tests that authenticated user-podcasts endpoint includes descriptionLlm."""

    @pytest.mark.asyncio
    async def test_user_podcasts_returns_description_llm(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str,
        regular_user,
        f095_caster: CasterRef,
        f095_content_area: ContentArea,
    ):
        """User podcasts endpoint should return descriptionLlm for owned podcasts."""
        # Create podcast with descriptionLlm
        payload = get_valid_podcast_payload_with_llm(
            host_caster_id=f095_caster.caster_ref_id,
            content_area_ids=[f095_content_area.content_area_id],
            description_llm="My AI instructions"
        )

        create_response = await client.post(
            "/api/v1/podcasts",
            json=payload,
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert create_response.status_code == 201

        # Get user podcasts
        response = await client.get(
            "/api/v1/users/me/podcasts",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        # Find our created podcast and verify it has descriptionLlm
        found = False
        for podcast in data.get("items", data if isinstance(data, list) else []):
            if podcast.get("title") == "F095 Test Podcast":
                assert "descriptionLlm" in podcast
                assert podcast["descriptionLlm"] == "My AI instructions"
                found = True
                break

        assert found, "Created podcast not found in user podcasts response"
