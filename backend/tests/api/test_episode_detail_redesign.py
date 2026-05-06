"""
Tests for Episode Detail Redesign API endpoints.

Episode Detail Redesign:
- GET /api/v1/episodes/{episode_id}/adjacent - Get adjacent episodes for navigation
- GET /api/v1/episodes/{episode_id}/casters - Get all casters in episode segments
- GET /api/v1/casters/{caster_id}/avatar - Get caster avatar with fallback chain
"""

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timezone

from app.models import User, Podcast, Episode, EpisodeSegment
from app.models.caster import Caster
from app.models.caster_ref import CasterRef
from app.models.associations import UserPodcast


# ============================================================================
# Test Fixtures
# ============================================================================


@pytest_asyncio.fixture
async def test_user(session: AsyncSession):
    """Create test user for API tests."""
    from app.auth.password import hash_password
    import uuid

    user = User(
        email=f"episode_redesign_{uuid.uuid4().hex[:8]}@example.com",
        first_name="Test",
        last_name="User",
        hashed_password=hash_password("TestPass123!"),
        is_active=True,
        is_verified=True,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


@pytest_asyncio.fixture
async def other_test_user(session: AsyncSession):
    """Create another test user for forbidden access tests."""
    from app.auth.password import hash_password
    import uuid

    user = User(
        email=f"other_user_{uuid.uuid4().hex[:8]}@example.com",
        first_name="Other",
        last_name="User",
        hashed_password=hash_password("TestPass123!"),
        is_active=True,
        is_verified=True,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


@pytest_asyncio.fixture
async def auth_token(test_user: User):
    """Generate JWT token for test user."""
    from app.auth.backend import get_jwt_strategy

    jwt_strategy = get_jwt_strategy()
    token = await jwt_strategy.write_token(test_user)
    return token


@pytest_asyncio.fixture
async def other_auth_token(other_test_user: User):
    """Generate JWT token for other user."""
    from app.auth.backend import get_jwt_strategy

    jwt_strategy = get_jwt_strategy()
    token = await jwt_strategy.write_token(other_test_user)
    return token


@pytest_asyncio.fixture
async def auth_headers(auth_token: str):
    """Generate auth headers with Bearer token."""
    return {"Authorization": f"Bearer {auth_token}"}


@pytest_asyncio.fixture
async def other_auth_headers(other_auth_token: str):
    """Generate auth headers for other user."""
    return {"Authorization": f"Bearer {other_auth_token}"}


@pytest_asyncio.fixture
async def test_podcast(session: AsyncSession, test_user: User):
    """Create test podcast owned by test user."""
    podcast = Podcast(
        user_id=test_user.user_id,
        title="Episode Redesign Test Podcast",
        description="Podcast for testing episode detail redesign",
        language_code="en",
        target_duration_minutes=30,
        episode_frequency="weekly",
        is_public=True,
    )
    session.add(podcast)
    await session.flush()

    # Create UserPodcast relationship
    user_podcast = UserPodcast(
        user_id=test_user.user_id, podcast_id=podcast.podcast_id, role="owner"
    )
    session.add(user_podcast)

    await session.commit()
    await session.refresh(podcast)
    return podcast


@pytest_asyncio.fixture
async def private_podcast(session: AsyncSession, test_user: User):
    """Create private podcast owned by test user."""
    podcast = Podcast(
        user_id=test_user.user_id,
        title="Private Test Podcast",
        description="Private podcast for access control testing",
        language_code="en",
        target_duration_minutes=30,
        episode_frequency="weekly",
        is_public=False,
    )
    session.add(podcast)
    await session.flush()

    # Create UserPodcast relationship
    user_podcast = UserPodcast(
        user_id=test_user.user_id, podcast_id=podcast.podcast_id, role="owner"
    )
    session.add(user_podcast)

    await session.commit()
    await session.refresh(podcast)
    return podcast


@pytest_asyncio.fixture
async def test_episodes(session: AsyncSession, test_podcast: Podcast):
    """Create multiple episodes for testing navigation."""
    episodes = []
    for i in range(5):
        episode = Episode(
            podcast_id=test_podcast.podcast_id,
            episode_number=i + 1,
            title=f"Episode {i + 1}",
            description=f"Test episode {i + 1}",
            status="completed" if i < 4 else "pending",  # Last one is pending
            created_date=datetime.now(timezone.utc),
            completed_date=datetime.now(timezone.utc) if i < 4 else None,
        )
        session.add(episode)
        episodes.append(episode)

    await session.commit()
    for ep in episodes:
        await session.refresh(ep)
    return episodes


@pytest_asyncio.fixture
async def test_casters(session: AsyncSession, test_podcast: Podcast):
    """Create test casters for the podcast."""
    casters = []
    for i in range(2):
        caster = Caster(
            podcast_id=test_podcast.podcast_id,
            caster_name=f"Caster {i + 1}",
            caster_bio=f"Bio for caster {i + 1}",
            role="host" if i == 0 else "guest",
            personality_traits={"description": "Enthusiastic, knowledgeable"},
            expertise_areas=["AI", "Technology"] if i == 0 else ["Science", "Research"],
            voice_provider="VibeVoice",
            voice_filename=f"voice_{i + 1}.wav",
            language_code="en",
            is_active=True,
        )
        session.add(caster)
        casters.append(caster)

    await session.commit()
    for caster in casters:
        await session.refresh(caster)
    return casters


@pytest_asyncio.fixture
async def test_episode_with_segments(
    session: AsyncSession, test_podcast: Podcast, test_casters: list
):
    """Create episode with segments and caster assignments."""
    # Create episode
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=10,
        title="Episode with Segments",
        description="Test episode with segments and casters",
        status="completed",
        created_date=datetime.now(timezone.utc),
        completed_date=datetime.now(timezone.utc),
    )
    session.add(episode)
    await session.flush()

    # Create segments with caster assignments
    segment_configs = [
        ("intro", 30, [test_casters[0].caster_id]),
        ("news", 120, [test_casters[0].caster_id, test_casters[1].caster_id]),
        ("topic", 180, [test_casters[0].caster_id, test_casters[1].caster_id]),
        ("outro", 30, [test_casters[0].caster_id]),
    ]

    segments = []
    for i, (seg_type, duration, caster_ids) in enumerate(segment_configs):
        segment = EpisodeSegment(
            episode_id=episode.episode_id,
            segment_type=seg_type,
            segment_order=i + 1,
            script_text=f"Script for {seg_type} segment",
            audio_duration_seconds=duration,
            participating_casters=caster_ids,
            status="completed",
        )
        session.add(segment)
        segments.append(segment)

    await session.commit()
    await session.refresh(episode)
    return {"episode": episode, "segments": segments}


@pytest_asyncio.fixture
async def caster_with_avatar(session: AsyncSession, test_podcast: Podcast):
    """Create caster with direct avatar image."""
    # Create small test image (1x1 pixel PNG)
    test_avatar = bytes(
        [
            0x89,
            0x50,
            0x4E,
            0x47,
            0x0D,
            0x0A,
            0x1A,
            0x0A,  # PNG signature
            0x00,
            0x00,
            0x00,
            0x0D,
            0x49,
            0x48,
            0x44,
            0x52,  # IHDR chunk
            0x00,
            0x00,
            0x00,
            0x01,
            0x00,
            0x00,
            0x00,
            0x01,  # 1x1 pixels
            0x08,
            0x02,
            0x00,
            0x00,
            0x00,
            0x90,
            0x77,
            0x53,
            0xDE,
            0x00,
            0x00,
            0x00,
            0x0C,
            0x49,
            0x44,
            0x41,  # IDAT chunk
            0x54,
            0x08,
            0xD7,
            0x63,
            0xF8,
            0xFF,
            0xFF,
            0x3F,
            0x00,
            0x05,
            0xFE,
            0x02,
            0xFE,
            0xDC,
            0xCC,
            0x59,
            0xE7,
            0x00,
            0x00,
            0x00,
            0x00,
            0x49,
            0x45,
            0x4E,  # IEND chunk
            0x44,
            0xAE,
            0x42,
            0x60,
            0x82,
        ]
    )

    caster = Caster(
        podcast_id=test_podcast.podcast_id,
        caster_name="Caster with Avatar",
        caster_bio="Has direct avatar",
        role="host",
        voice_provider="VibeVoice",
        voice_filename="voice_avatar.wav",
        language_code="en",
        is_active=True,
        avatar=test_avatar,
        avatar_content_type="image/png",
    )
    session.add(caster)
    await session.commit()
    await session.refresh(caster)
    return caster


@pytest_asyncio.fixture
async def caster_with_ref_avatar(session: AsyncSession, test_podcast: Podcast):
    """Create caster with avatar from caster_ref."""
    # Create caster reference with avatar
    test_avatar = bytes(
        [
            0x89,
            0x50,
            0x4E,
            0x47,
            0x0D,
            0x0A,
            0x1A,
            0x0A,  # PNG signature
            0x00,
            0x00,
            0x00,
            0x0D,
            0x49,
            0x48,
            0x44,
            0x52,
            0x00,
            0x00,
            0x00,
            0x01,
            0x00,
            0x00,
            0x00,
            0x01,
            0x08,
            0x02,
            0x00,
            0x00,
            0x00,
            0x90,
            0x77,
            0x53,
            0xDE,
            0x00,
            0x00,
            0x00,
            0x0C,
            0x49,
            0x44,
            0x41,
            0x54,
            0x08,
            0xD7,
            0x63,
            0xF8,
            0xFF,
            0xFF,
            0x3F,
            0x00,
            0x05,
            0xFE,
            0x02,
            0xFE,
            0xDC,
            0xCC,
            0x59,
            0xE7,
            0x00,
            0x00,
            0x00,
            0x00,
            0x49,
            0x45,
            0x4E,
            0x44,
            0xAE,
            0x42,
            0x60,
            0x82,
        ]
    )

    caster_ref = CasterRef(
        ref_name="Reference Caster",
        display_name="Reference Display",
        description="Reference caster description",
        default_role="host",
        personality_profile="Friendly and professional",
        voice_provider="VibeVoice",
        voice_filename="ref_voice.wav",
        language_code="en",
        is_active=True,
        avatar=test_avatar,
        avatar_content_type="image/png",
    )
    session.add(caster_ref)
    await session.flush()

    caster = Caster(
        podcast_id=test_podcast.podcast_id,
        caster_name="Caster with Ref Avatar",
        caster_bio="Uses caster_ref avatar",
        role="host",
        voice_provider="VibeVoice",
        voice_filename="voice_ref.wav",
        language_code="en",
        is_active=True,
        caster_ref_id=caster_ref.caster_ref_id,
        avatar=None,  # No direct avatar
    )
    session.add(caster)
    await session.commit()
    await session.refresh(caster)
    return caster


@pytest_asyncio.fixture
async def caster_no_avatar(session: AsyncSession, test_podcast: Podcast):
    """Create caster without any avatar (should redirect to default)."""
    caster = Caster(
        podcast_id=test_podcast.podcast_id,
        caster_name="Caster No Avatar",
        caster_bio="No avatar at all",
        role="guest",
        voice_provider="VibeVoice",
        voice_filename="voice_noavatar.wav",
        language_code="en",
        is_active=True,
        avatar=None,
        caster_ref_id=None,
    )
    session.add(caster)
    await session.commit()
    await session.refresh(caster)
    return caster


# ============================================================================
# Tests for GET /api/v1/episodes/{episode_id}/adjacent
# ============================================================================


class TestAdjacentEpisodesEndpoint:
    """Test suite for GET /api/v1/episodes/{episode_id}/adjacent"""

    @pytest.mark.asyncio
    async def test_get_adjacent_episodes_success(
        self, client: AsyncClient, auth_headers: dict, test_episodes: list
    ):
        """
        Test successful retrieval of adjacent episodes.

        Expected Response:
        - 200 OK
        - previous: Episode with highest episode_number < current
        - next: Episode with lowest episode_number > current
        """
        # Get middle episode (episode 3, has both prev and next)
        middle_episode = test_episodes[2]  # Episode 3

        response = await client.get(
            f"/api/v1/episodes/{middle_episode.episode_id}/adjacent",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # Verify previous episode
        assert data["previous"] is not None
        assert data["previous"]["episode_number"] == 2
        assert data["previous"]["episode_id"] == test_episodes[1].episode_id

        # Verify next episode
        assert data["next"] is not None
        assert data["next"]["episode_number"] == 4
        assert data["next"]["episode_id"] == test_episodes[3].episode_id

    @pytest.mark.asyncio
    async def test_get_adjacent_episodes_first_episode(
        self, client: AsyncClient, auth_headers: dict, test_episodes: list
    ):
        """
        Test adjacent episodes for first episode (no previous).

        Expected Response:
        - 200 OK
        - previous: null
        - next: Second episode
        """
        first_episode = test_episodes[0]  # Episode 1

        response = await client.get(
            f"/api/v1/episodes/{first_episode.episode_id}/adjacent",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # No previous episode
        assert data["previous"] is None

        # Next episode should be episode 2
        assert data["next"] is not None
        assert data["next"]["episode_number"] == 2

    @pytest.mark.asyncio
    async def test_get_adjacent_episodes_last_completed(
        self, client: AsyncClient, auth_headers: dict, test_episodes: list
    ):
        """
        Test adjacent episodes for last completed episode (no next).

        Expected Response:
        - 200 OK
        - previous: Previous completed episode
        - next: null (next episode is pending, not completed)
        """
        last_completed = test_episodes[3]  # Episode 4 (completed)

        response = await client.get(
            f"/api/v1/episodes/{last_completed.episode_id}/adjacent",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # Should have previous
        assert data["previous"] is not None
        assert data["previous"]["episode_number"] == 3

        # No next (episode 5 is pending)
        assert data["next"] is None

    @pytest.mark.asyncio
    async def test_get_adjacent_episodes_not_found(self, client: AsyncClient, auth_headers: dict):
        """
        Test adjacent episodes for non-existent episode.

        Expected Response:
        - 404 Not Found
        """
        response = await client.get(
            "/api/v1/episodes/999999/adjacent",
            headers=auth_headers,
        )

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_get_adjacent_episodes_forbidden(
        self,
        client: AsyncClient,
        other_auth_headers: dict,
        private_podcast: Podcast,
        session: AsyncSession,
    ):
        """
        Test forbidden access to adjacent episodes of private podcast.

        Expected Response:
        - 403 Forbidden
        """
        # Create episode in private podcast
        episode = Episode(
            podcast_id=private_podcast.podcast_id,
            episode_number=1,
            title="Private Episode",
            status="completed",
        )
        session.add(episode)
        await session.commit()
        await session.refresh(episode)

        response = await client.get(
            f"/api/v1/episodes/{episode.episode_id}/adjacent",
            headers=other_auth_headers,
        )

        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_get_adjacent_episodes_requires_auth(
        self, client: AsyncClient, test_episodes: list
    ):
        """
        Test adjacent episodes requires authentication.

        Expected Response:
        - 401 Unauthorized
        """
        response = await client.get(
            f"/api/v1/episodes/{test_episodes[0].episode_id}/adjacent",
        )

        assert response.status_code == 401


# ============================================================================
# Tests for GET /api/v1/episodes/{episode_id}/casters
# ============================================================================


class TestEpisodeCastersEndpoint:
    """Test suite for GET /api/v1/episodes/{episode_id}/casters"""

    @pytest.mark.asyncio
    async def test_get_episode_casters_success(
        self,
        client: AsyncClient,
        auth_headers: dict,
        test_episode_with_segments: dict,
        test_casters: list,
    ):
        """
        Test successful retrieval of episode casters.

        Expected Response:
        - 200 OK
        - casters: Dictionary mapping caster_id to caster details
        """
        episode = test_episode_with_segments["episode"]

        response = await client.get(
            f"/api/v1/episodes/{episode.episode_id}/casters",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # Should have casters dictionary
        assert "casters" in data
        assert isinstance(data["casters"], dict)

        # Should include both casters
        assert len(data["casters"]) == 2

        # Verify caster details
        for caster_id_str, caster_info in data["casters"].items():
            assert "caster_id" in caster_info
            assert "caster_name" in caster_info
            assert "caster_bio" in caster_info
            assert "role" in caster_info
            assert "avatar_url" in caster_info
            assert "language_code" in caster_info

    @pytest.mark.asyncio
    async def test_get_episode_casters_includes_details(
        self,
        client: AsyncClient,
        auth_headers: dict,
        test_episode_with_segments: dict,
        test_casters: list,
    ):
        """
        Test that caster response includes all required fields.

        Fields to verify:
        - casterId, casterName, casterBio, role
        - personalityTraits, expertiseAreas
        - avatarUrl, languageCode
        """
        episode = test_episode_with_segments["episode"]

        response = await client.get(
            f"/api/v1/episodes/{episode.episode_id}/casters",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # Check first caster has all fields
        first_caster = list(data["casters"].values())[0]
        assert first_caster["caster_name"] is not None
        assert first_caster["caster_bio"] is not None
        assert first_caster["role"] in ["host", "guest"]
        assert "avatar_url" in first_caster

    @pytest.mark.asyncio
    async def test_get_episode_casters_includes_profile_pic_field(
        self,
        client: AsyncClient,
        auth_headers: dict,
        test_episode_with_segments: dict,
        test_casters: list,
    ):
        """
        Test that caster response includes profilePic field (F105 profile photo fix).

        Expected Response:
        - 200 OK
        - Each caster includes profilePic field (can be null or filename string)
        """
        episode = test_episode_with_segments["episode"]

        response = await client.get(
            f"/api/v1/episodes/{episode.episode_id}/casters",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # Verify each caster has the profilePic field
        for caster_id_str, caster_info in data["casters"].items():
            # profilePic should be present (even if null)
            assert "profile_pic" in caster_info or "profilePic" in caster_info, (
                f"Caster {caster_id_str} missing profilePic field"
            )

    @pytest.mark.asyncio
    async def test_get_episode_casters_no_segments(
        self,
        client: AsyncClient,
        auth_headers: dict,
        test_episodes: list,
    ):
        """
        Test casters for episode with no segments.

        Expected Response:
        - 200 OK
        - casters: Empty dictionary
        """
        # Use episode without segments
        episode = test_episodes[0]

        response = await client.get(
            f"/api/v1/episodes/{episode.episode_id}/casters",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["casters"] == {}

    @pytest.mark.asyncio
    async def test_get_episode_casters_not_found(self, client: AsyncClient, auth_headers: dict):
        """
        Test casters for non-existent episode.

        Expected Response:
        - 404 Not Found
        """
        response = await client.get(
            "/api/v1/episodes/999999/casters",
            headers=auth_headers,
        )

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_get_episode_casters_forbidden(
        self,
        client: AsyncClient,
        other_auth_headers: dict,
        private_podcast: Podcast,
        session: AsyncSession,
    ):
        """
        Test forbidden access to casters of private podcast episode.

        Expected Response:
        - 403 Forbidden
        """
        episode = Episode(
            podcast_id=private_podcast.podcast_id,
            episode_number=1,
            title="Private Episode",
            status="completed",
        )
        session.add(episode)
        await session.commit()
        await session.refresh(episode)

        response = await client.get(
            f"/api/v1/episodes/{episode.episode_id}/casters",
            headers=other_auth_headers,
        )

        assert response.status_code == 403


# ============================================================================
# Tests for GET /api/v1/casters/{caster_id}/avatar
# ============================================================================


class TestCasterAvatarEndpoint:
    """Test suite for GET /api/v1/casters/{caster_id}/avatar"""

    @pytest.mark.asyncio
    async def test_get_caster_avatar_direct(
        self,
        client: AsyncClient,
        auth_headers: dict,
        caster_with_avatar: Caster,
    ):
        """
        Test avatar retrieval from direct caster avatar.

        Expected Response:
        - 200 OK
        - Content-Type: image/png
        - Binary image data
        """
        response = await client.get(
            f"/api/v1/casters/{caster_with_avatar.caster_id}/avatar",
            headers=auth_headers,
        )

        assert response.status_code == 200
        assert response.headers["content-type"] == "image/png"
        assert len(response.content) > 0
        assert "cache-control" in response.headers

    @pytest.mark.asyncio
    async def test_get_caster_avatar_from_ref(
        self,
        client: AsyncClient,
        auth_headers: dict,
        caster_with_ref_avatar: Caster,
    ):
        """
        Test avatar retrieval from caster_ref fallback.

        Expected Response:
        - 200 OK
        - Content-Type: image/png
        - Binary image data from caster_ref
        """
        response = await client.get(
            f"/api/v1/casters/{caster_with_ref_avatar.caster_id}/avatar",
            headers=auth_headers,
        )

        assert response.status_code == 200
        assert response.headers["content-type"] == "image/png"
        assert len(response.content) > 0

    @pytest.mark.asyncio
    async def test_get_caster_avatar_default_redirect(
        self,
        client: AsyncClient,
        auth_headers: dict,
        caster_no_avatar: Caster,
    ):
        """
        Test avatar redirect to default when no avatar available.

        Expected Response:
        - 307 Temporary Redirect
        - Location: /assets/default_caster_logo.png
        """
        response = await client.get(
            f"/api/v1/casters/{caster_no_avatar.caster_id}/avatar",
            headers=auth_headers,
            follow_redirects=False,
        )

        assert response.status_code == 307
        assert response.headers["location"] == "/assets/default_caster_logo.png"

    @pytest.mark.asyncio
    async def test_get_caster_avatar_not_found(self, client: AsyncClient, auth_headers: dict):
        """
        Test avatar for non-existent caster.

        Expected Response:
        - 404 Not Found
        """
        response = await client.get(
            "/api/v1/casters/999999/avatar",
            headers=auth_headers,
        )

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_get_caster_avatar_requires_auth(
        self, client: AsyncClient, caster_with_avatar: Caster
    ):
        """
        Test avatar requires authentication.

        Expected Response:
        - 401 Unauthorized
        """
        response = await client.get(
            f"/api/v1/casters/{caster_with_avatar.caster_id}/avatar",
        )

        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_get_caster_avatar_caching_headers(
        self,
        client: AsyncClient,
        auth_headers: dict,
        caster_with_avatar: Caster,
    ):
        """
        Test that avatar response includes caching headers.

        Expected Headers:
        - Cache-Control: public, max-age=3600
        """
        response = await client.get(
            f"/api/v1/casters/{caster_with_avatar.caster_id}/avatar",
            headers=auth_headers,
        )

        assert response.status_code == 200
        cache_control = response.headers.get("cache-control", "")
        assert "public" in cache_control
        assert "max-age=3600" in cache_control


# ============================================================================
# Integration Tests - Combined Scenarios
# ============================================================================


class TestEpisodeDetailRedesignIntegration:
    """Integration tests for episode detail redesign features."""

    @pytest.mark.asyncio
    async def test_full_episode_navigation_flow(
        self,
        client: AsyncClient,
        auth_headers: dict,
        test_episodes: list,
    ):
        """
        Test complete navigation flow through episodes.

        Navigates: Episode 1 -> 2 -> 3 -> 4 using adjacent endpoints.
        """
        current_episode = test_episodes[0]  # Start at Episode 1

        # Navigate through all completed episodes
        navigation_count = 0
        max_navigations = 4

        while navigation_count < max_navigations:
            response = await client.get(
                f"/api/v1/episodes/{current_episode.episode_id}/adjacent",
                headers=auth_headers,
            )
            assert response.status_code == 200
            data = response.json()

            if data["next"] is None:
                break

            # Move to next episode
            next_episode_id = data["next"]["episode_id"]
            current_episode = next(ep for ep in test_episodes if ep.episode_id == next_episode_id)
            navigation_count += 1

        # Should have navigated through episodes 2, 3, 4
        assert navigation_count == 3

    @pytest.mark.asyncio
    async def test_episode_with_casters_and_avatars(
        self,
        client: AsyncClient,
        auth_headers: dict,
        test_episode_with_segments: dict,
        test_casters: list,
    ):
        """
        Test fetching episode casters and their avatars.

        Flow:
        1. Get episode casters
        2. Fetch each caster's avatar
        """
        episode = test_episode_with_segments["episode"]

        # Get casters
        casters_response = await client.get(
            f"/api/v1/episodes/{episode.episode_id}/casters",
            headers=auth_headers,
        )
        assert casters_response.status_code == 200
        casters_data = casters_response.json()

        # Fetch avatar for each caster (should redirect to default since no avatar set)
        for caster_id_str, caster_info in casters_data["casters"].items():
            avatar_response = await client.get(
                f"/api/v1/casters/{caster_info['caster_id']}/avatar",
                headers=auth_headers,
                follow_redirects=False,
            )
            # Should redirect to default since test_casters don't have avatars
            assert avatar_response.status_code == 307
