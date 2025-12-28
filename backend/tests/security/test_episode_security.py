"""
Security tests for Episode Management API.

Tests authentication requirements, authorization enforcement, audio URL expiration,
cross-podcast access controls, and JWT token validation.
"""

import pytest
from datetime import datetime, timedelta
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from unittest.mock import patch, MagicMock

from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.user import User
from app.models.associations import UserPodcast


@pytest.fixture
async def security_test_user(db_session: AsyncSession) -> User:
    """Create user for security testing."""
    user = User(
        email="security@example.com",
        hashed_password="hashed_password",
        first_name="Security Test",
        last_name="User",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
async def malicious_user(db_session: AsyncSession) -> User:
    """Create malicious user for testing unauthorized access."""
    user = User(
        email="malicious@example.com",
        hashed_password="hashed_password",
        first_name="Malicious",
        last_name="User",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
async def secure_podcast(db_session: AsyncSession, security_test_user: User) -> Podcast:
    """Create podcast owned by security test user."""
    podcast = Podcast(
        user_id=security_test_user.user_id,
        title="Secure Podcast",
        description="Podcast for security testing",
        language_code="en",
        target_duration_minutes=15,
        is_active=True,
    )
    db_session.add(podcast)
    await db_session.flush()

    user_podcast = UserPodcast(
        user_id=security_test_user.user_id, podcast_id=podcast.podcast_id, role="owner"
    )
    db_session.add(user_podcast)

    await db_session.commit()
    await db_session.refresh(podcast)
    return podcast


# Test 1: Unauthenticated request rejected
async def test_unauthenticated_request_rejected(
    client: AsyncClient, secure_podcast: Podcast
) -> None:
    """Should reject unauthenticated requests with 401."""
    # Request without authentication headers
    response = await client.get(f"/api/v1/podcasts/{secure_podcast.podcast_id}/episodes")

    # Assertions
    assert response.status_code == 401
    assert "detail" in response.json()


# Test 2: Invalid token rejected
async def test_invalid_token_rejected(client: AsyncClient, secure_podcast: Podcast) -> None:
    """Should reject invalid JWT tokens with 401."""
    # Request with invalid token
    headers = {"Authorization": "Bearer invalid-token-xyz"}
    response = await client.get(
        f"/api/v1/podcasts/{secure_podcast.podcast_id}/episodes", headers=headers
    )

    # Assertions
    assert response.status_code == 401
    assert "detail" in response.json()


# Test 3: Cross-podcast access denied
async def test_cross_podcast_access_denied(
    client: AsyncClient, db_session: AsyncSession, malicious_user: User, secure_podcast: Podcast
) -> None:
    """Should deny access to episodes from unowned podcasts."""
    # Create episode in secure_podcast
    episode = Episode(
        podcast_id=secure_podcast.podcast_id,
        episode_number=1,
        title="Secure Episode",
        status="completed",
    )
    db_session.add(episode)
    await db_session.commit()
    await db_session.refresh(episode)

    # Malicious user attempts access
    headers = {"Authorization": f"Bearer malicious-token-{malicious_user.user_id}"}
    response = await client.get(f"/api/v1/episodes/{episode.episode_id}", headers=headers)

    # Assertions
    assert response.status_code == 403  # Forbidden
    assert "detail" in response.json()


# Test 4: Audio URL expiration enforced
@patch("app.services.audio_file_service.boto3")
async def test_audio_url_expiration(mock_boto3: MagicMock) -> None:
    """Should enforce 24-hour expiration on audio download URLs."""
    from app.services.audio_file_service import AudioFileService

    # Create service
    service = AudioFileService(
        s3_bucket="test-bucket", s3_prefix="episodes/", url_expiration_hours=24
    )

    # Mock S3 client
    mock_s3_client = MagicMock()
    mock_s3_client.generate_presigned_url.return_value = "https://s3.amazonaws.com/url"
    mock_boto3.client.return_value = mock_s3_client
    service.s3_client = mock_s3_client

    # Generate URL
    service.generate_download_url("s3://test-bucket/episode1.mp3")

    # Verify expiration is exactly 24 hours
    call_args = mock_s3_client.generate_presigned_url.call_args
    assert call_args[1]["ExpiresIn"] == 86400  # 24 hours in seconds


# Test 5: Viewer cannot delete episodes
async def test_viewer_cannot_delete(
    client: AsyncClient, db_session: AsyncSession, malicious_user: User, secure_podcast: Podcast
) -> None:
    """Should prevent viewers from deleting episodes."""
    # Make malicious_user a viewer
    user_podcast = UserPodcast(
        user_id=malicious_user.user_id, podcast_id=secure_podcast.podcast_id, role="viewer"
    )
    db_session.add(user_podcast)

    # Create episode
    episode = Episode(
        podcast_id=secure_podcast.podcast_id,
        episode_number=1,
        title="Protected",
        status="completed",
    )
    db_session.add(episode)
    await db_session.commit()
    await db_session.refresh(episode)

    # Attempt deletion as viewer
    headers = {"Authorization": f"Bearer viewer-token-{malicious_user.user_id}"}
    response = await client.delete(f"/api/v1/episodes/{episode.episode_id}", headers=headers)

    # Assertions
    assert response.status_code == 403  # Forbidden
    assert "detail" in response.json()

    # Verify episode was NOT deleted
    still_exists = await db_session.get(Episode, episode.episode_id)
    assert still_exists is not None
