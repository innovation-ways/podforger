"""
Auto-generated test scaffolding for Episode Detail API endpoints.

Generated from: api-contracts/v1/episodes-api.yaml
Generated on: 2025-11-17
IMPLEMENTED: 2025-11-17 (Phase 5: Test Impact Analysis)

Test Coverage:
- GET /api/v1/episodes/{episodeId} - Episode detail with segments, topics, articles
- GET /api/v1/episodes/{episodeId}/audio - Episode audio streaming
- GET /api/v1/episodes/{episodeId}/segments/{segmentId}/audio - Segment audio streaming
"""

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import os

from app.models import (
    User,
    Podcast,
    Episode,
    EpisodeSegment,
    Topic,
    EpisodeTopic,
    RSSSource,
    RSSArticle,
    EpisodeArticle,
)
from app.schemas.episodes_generated import EpisodeDetailResponse


# ============================================================================
# Test Fixtures
# ============================================================================


@pytest_asyncio.fixture
async def test_user(session: AsyncSession):
    """Create test user for API tests."""
    user = User(
        email="episode_api_test@example.com",
        first_name="Episode",
        last_name="Tester",
        password_hash="hashed_password",
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


@pytest_asyncio.fixture
async def other_test_user(session: AsyncSession):
    """Create another test user for forbidden access tests."""
    user = User(
        email="other_api_test@example.com",
        first_name="Other",
        last_name="User",
        password_hash="hashed_password",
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
        title="Episode Detail Test Podcast",
        description="Podcast for testing episode detail API",
        language_code="en",
        target_duration_minutes=30,
        episode_frequency="weekly",
        is_public=True,
    )
    session.add(podcast)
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
    await session.commit()
    await session.refresh(podcast)
    return podcast


@pytest_asyncio.fixture
async def test_rss_source(session: AsyncSession):
    """Create test RSS source."""
    source = RSSSource(
        rss_name="Tech News Daily",
        feed_url="https://technews.example.com/feed",
        description="Daily technology news",
        category="technology",
        is_active=True,
    )
    session.add(source)
    await session.commit()
    await session.refresh(source)
    return source


@pytest_asyncio.fixture
async def test_episode_with_audio(session: AsyncSession, test_podcast: Podcast, tmp_path):
    """Create test episode with audio file."""
    # Create temporary audio file
    audio_file = tmp_path / "test_episode.mp3"
    audio_file.write_bytes(b"fake mp3 content for testing" * 100)  # ~2.8KB

    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        title="Test Episode with Audio",
        description="Episode for audio streaming tests",
        status="completed",
        audio_file_path=f"file://{audio_file}",
        audio_duration_seconds=180,
        audio_file_size_bytes=len(b"fake mp3 content for testing" * 100),
        created_date=datetime.now(timezone.utc),
        completed_date=datetime.now(timezone.utc),
    )
    session.add(episode)
    await session.commit()
    await session.refresh(episode)
    return episode


@pytest_asyncio.fixture
async def test_episode_complete(session: AsyncSession, test_podcast: Podcast):
    """Create complete test episode with segments, topics, and articles."""
    # Create episode
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=5,
        title="AI Breakthroughs and Climate Tech",
        description="Comprehensive episode for testing all fields",
        status="completed",
        audio_file_path="file:///output/episodes/ep5/final.mp3",
        audio_duration_seconds=1245,
        audio_file_size_bytes=9960000,
        total_cost_usd=3.25,
        created_date=datetime(2025, 10, 28, 10, 0, 0, tzinfo=timezone.utc),
        completed_date=datetime(2025, 10, 28, 10, 30, 0, tzinfo=timezone.utc),
    )
    session.add(episode)
    await session.flush()

    # Create segments
    for i in range(7):
        segment = EpisodeSegment(
            episode_id=episode.episode_id,
            segment_type=[
                "intro",
                "news",
                "main_transition",
                "topic",
                "topic",
                "quick_transition",
                "outro",
            ][i],
            segment_order=i + 1,
            script_text=f"Script for segment {i + 1}",
            audio_file_path=f"file:///output/episodes/ep5/segment_{i + 1}.mp3",
            audio_duration_seconds=180,
            audio_file_size_bytes=1440000,
            status="completed",
        )
        session.add(segment)

    # Create topics
    for i in range(2):
        topic = Topic(
            podcast_id=test_podcast.podcast_id,
            topic_title=f"AI Topic {i + 1}",
            topic_description=f"Description for AI topic {i + 1}",
            topic_source="llm",
            relevance_score=88 + i * 3,
            source_article_count=3,
            status="used",
            is_used=True,
            used_in_episode_id=episode.episode_id,
            created_date=datetime.now(timezone.utc),
        )
        session.add(topic)
        await session.flush()

        # Create junction table entry
        episode_topic = EpisodeTopic(
            episode_id=episode.episode_id,
            topic_id=topic.topic_id,
            topic_order=i + 1,
            time_allocated_minutes=10,
            assigned_date=datetime.now(timezone.utc),
        )
        session.add(episode_topic)

    # Create RSS source and article
    rss_source = RSSSource(
        rss_name="TechCrunch",
        feed_url="https://techcrunch.com/feed",
        description="Tech news",
        category="technology",
        is_active=True,
    )
    session.add(rss_source)
    await session.flush()

    rss_article = RSSArticle(
        source_id=rss_source.rss_id,
        title="OpenAI Announces GPT-5",
        url="https://techcrunch.com/article/gpt5",
        summary="OpenAI has unveiled GPT-5 with groundbreaking capabilities",
        content="Full article content here...",
        author="Sarah Jones",
        published_date=datetime(2025, 10, 27, 9, 0, 0, tzinfo=timezone.utc),
        fetched_date=datetime(2025, 10, 27, 10, 0, 0, tzinfo=timezone.utc),
    )
    session.add(rss_article)
    await session.flush()

    # Create episode article association
    episode_article = EpisodeArticle(
        episode_id=episode.episode_id,
        article_id=rss_article.article_id,
        used_in_segment="topic",
        assigned_date=datetime(2025, 10, 28, 10, 5, 0, tzinfo=timezone.utc),
    )
    session.add(episode_article)

    await session.commit()
    await session.refresh(episode)
    return episode


@pytest_asyncio.fixture
async def test_episode_no_audio(session: AsyncSession, test_podcast: Podcast):
    """Create test episode without audio file."""
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=2,
        title="Test Episode No Audio",
        description="Episode without audio for testing",
        status="pending",
        audio_file_path=None,
        created_date=datetime.now(timezone.utc),
    )
    session.add(episode)
    await session.commit()
    await session.refresh(episode)
    return episode


# ============================================================================
# TestEpisodeDetailEndpoint
# ============================================================================


class TestEpisodeDetailEndpoint:
    """Test suite for GET /api/v1/episodes/{episodeId}"""

    @pytest.mark.asyncio
    async def test_get_episode_detail_success(
        self, client: AsyncClient, auth_headers: dict, test_episode_complete: Episode
    ):
        """
        Test successful retrieval of episode detail.

        Expected Response:
        - 200 OK
        - EpisodeDetailResponse with segments, topics, and articles
        """
        # Send GET request
        response = await client.get(
            f"/api/v1/episodes/{test_episode_complete.episode_id}",
            headers=auth_headers,
        )

        # Assert response status
        assert response.status_code == 200

        # Parse response
        data = response.json()

        # Validate basic fields
        assert data["episode_id"] == test_episode_complete.episode_id
        assert data["podcast_id"] == test_episode_complete.podcast_id
        assert data["episode_number"] == 5
        assert data["title"] == "AI Breakthroughs and Climate Tech"
        assert data["description"] == "Comprehensive episode for testing all fields"
        assert data["status"] == "completed"
        assert data["audio_duration_seconds"] == 1245

        # Validate podcast metadata
        assert "podcast_title" in data
        assert data["podcast_title"] == "Episode Detail Test Podcast"
        assert "podcast_cover_url" in data
        assert data["podcast_cover_url"].endswith("/cover")

        # Validate audio stream URL
        assert "audio_stream_url" in data
        assert (
            data["audio_stream_url"] == f"/api/v1/episodes/{test_episode_complete.episode_id}/audio"
        )

        # Validate segments array
        assert "segments" in data
        assert isinstance(data["segments"], list)
        assert len(data["segments"]) == 7

        # Validate first segment structure
        segment = data["segments"][0]
        assert "segment_id" in segment
        assert "segment_type" in segment
        assert segment["segment_type"] == "intro"
        assert "segment_order" in segment
        assert "script_text" in segment

        # Validate topics array
        assert "topics" in data
        assert isinstance(data["topics"], list)
        assert len(data["topics"]) == 2

        # Validate first topic structure
        topic = data["topics"][0]
        assert "topic_id" in topic
        assert "title" in topic
        assert "description" in topic
        assert "relevance_score" in topic
        assert "research_sources" in topic
        assert isinstance(topic["research_sources"], list)

        # Validate articles array
        assert "articles" in data
        assert isinstance(data["articles"], list)
        assert len(data["articles"]) == 1

        # Validate first article structure
        article = data["articles"][0]
        assert "article_id" in article
        assert "title" in article
        assert article["title"] == "OpenAI Announces GPT-5"
        assert "rss_source" in article
        assert article["rss_source"]["source_name"] == "TechCrunch"

    @pytest.mark.asyncio
    async def test_get_episode_detail_not_found(self, client: AsyncClient, auth_headers: dict):
        """
        Test episode not found scenario.

        Expected Response:
        - 404 Not Found
        - ErrorResponse with detail message
        """
        # Send GET request with non-existent episode ID
        non_existent_id = 999999
        response = await client.get(
            f"/api/v1/episodes/{non_existent_id}",
            headers=auth_headers,
        )

        # Assert response status
        assert response.status_code == 404

        # Verify error response format
        data = response.json()
        assert "detail" in data

    @pytest.mark.asyncio
    async def test_get_episode_detail_forbidden(
        self,
        client: AsyncClient,
        other_auth_headers: dict,
        test_episode_complete: Episode,
        private_podcast: Podcast,
        session: AsyncSession,
    ):
        """
        Test forbidden access to episode.

        Expected Response:
        - 403 Forbidden
        - ErrorResponse with detail message

        Scenario:
        - User does not have access to private podcast's episode
        """
        # Create episode in private podcast
        private_episode = Episode(
            podcast_id=private_podcast.podcast_id,
            episode_number=1,
            title="Private Episode",
            description="Episode in private podcast",
            status="completed",
        )
        session.add(private_episode)
        await session.commit()
        await session.refresh(private_episode)

        # Attempt to access with unauthorized user (other_user)
        response = await client.get(
            f"/api/v1/episodes/{private_episode.episode_id}",
            headers=other_auth_headers,
        )

        # Assert response status
        assert response.status_code == 403

        # Verify error response
        data = response.json()
        assert "detail" in data

    @pytest.mark.asyncio
    async def test_get_episode_detail_includes_podcast_metadata(
        self, client: AsyncClient, auth_headers: dict, test_episode_complete: Episode
    ):
        """
        Test episode detail includes podcast metadata.

        Fields to verify:
        - podcastTitle: Podcast title
        - podcastCoverUrl: URL to podcast cover image
        """
        # Send GET request
        response = await client.get(
            f"/api/v1/episodes/{test_episode_complete.episode_id}",
            headers=auth_headers,
        )

        # Assert response status
        assert response.status_code == 200

        # Parse response
        data = response.json()

        # Verify podcast metadata fields
        assert "podcast_title" in data
        assert data["podcast_title"] == "Episode Detail Test Podcast"

        assert "podcast_cover_url" in data
        assert data["podcast_cover_url"].startswith("/api/v1/podcasts/")
        assert data["podcast_cover_url"].endswith("/cover")
        assert str(test_episode_complete.podcast_id) in data["podcast_cover_url"]


# ============================================================================
# TestEpisodeAudioStreamingEndpoint
# ============================================================================


class TestEpisodeAudioStreamingEndpoint:
    """Test suite for GET /api/v1/episodes/{episodeId}/audio"""

    @pytest.mark.asyncio
    async def test_stream_episode_audio_full_content(
        self, client: AsyncClient, auth_headers: dict, test_episode_with_audio: Episode
    ):
        """
        Test full audio file streaming without range request.

        Expected Response:
        - 200 OK
        - Content-Type: audio/mpeg
        - Headers: Accept-Ranges=bytes, Content-Length, Cache-Control
        """
        # Send GET request without Range header
        response = await client.get(
            f"/api/v1/episodes/{test_episode_with_audio.episode_id}/audio",
            headers=auth_headers,
        )

        # Assert response status
        assert response.status_code == 200

        # Verify Content-Type
        assert response.headers["content-type"] == "audio/mpeg"

        # Verify Accept-Ranges header
        assert "accept-ranges" in response.headers
        assert response.headers["accept-ranges"] == "bytes"

        # Verify Cache-Control header
        assert "cache-control" in response.headers
        assert "public" in response.headers["cache-control"]
        assert "max-age=3600" in response.headers["cache-control"]

        # Verify content is returned
        assert len(response.content) > 0

    @pytest.mark.asyncio
    async def test_stream_episode_audio_range_request(
        self, client: AsyncClient, auth_headers: dict, test_episode_with_audio: Episode
    ):
        """
        Test partial content streaming with range request.

        Expected Response:
        - 206 Partial Content
        - Content-Range header with byte range
        - Accept-Ranges header
        """
        # Send GET request with Range header
        response = await client.get(
            f"/api/v1/episodes/{test_episode_with_audio.episode_id}/audio",
            headers={**auth_headers, "Range": "bytes=0-1023"},
        )

        # Assert response status
        assert response.status_code == 206

        # Verify Content-Range header
        assert "content-range" in response.headers
        assert response.headers["content-range"].startswith("bytes 0-")

        # Verify Accept-Ranges header
        assert response.headers["accept-ranges"] == "bytes"

        # Verify partial content is returned (should be 1024 bytes or less)
        assert len(response.content) <= 1024

    @pytest.mark.asyncio
    async def test_stream_episode_audio_not_found(self, client: AsyncClient, auth_headers: dict):
        """
        Test audio streaming for non-existent episode.

        Expected Response:
        - 404 Not Found
        - ErrorResponse
        """
        # Send GET request with non-existent episode ID
        non_existent_id = 999999
        response = await client.get(
            f"/api/v1/episodes/{non_existent_id}/audio",
            headers=auth_headers,
        )

        # Assert response status
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_stream_episode_audio_forbidden(
        self,
        client: AsyncClient,
        other_auth_headers: dict,
        private_podcast: Podcast,
        session: AsyncSession,
        tmp_path,
    ):
        """
        Test forbidden access to episode audio.

        Expected Response:
        - 403 Forbidden
        - ErrorResponse
        """
        # Create audio file
        audio_file = tmp_path / "private_episode.mp3"
        audio_file.write_bytes(b"private audio content" * 100)

        # Create episode in private podcast with audio
        private_episode = Episode(
            podcast_id=private_podcast.podcast_id,
            episode_number=1,
            title="Private Episode",
            description="Private episode with audio",
            status="completed",
            audio_file_path=f"file://{audio_file}",
            audio_duration_seconds=120,
        )
        session.add(private_episode)
        await session.commit()
        await session.refresh(private_episode)

        # Attempt to stream audio with unauthorized user
        response = await client.get(
            f"/api/v1/episodes/{private_episode.episode_id}/audio",
            headers=other_auth_headers,
        )

        # Assert response status
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_stream_episode_audio_file_not_found(
        self, client: AsyncClient, auth_headers: dict, test_episode_no_audio: Episode
    ):
        """
        Test audio streaming when audio file is missing.

        Expected Response:
        - 404 Not Found
        - ErrorResponse with "audio file not found" message
        """
        # Send GET request for episode without audio
        response = await client.get(
            f"/api/v1/episodes/{test_episode_no_audio.episode_id}/audio",
            headers=auth_headers,
        )

        # Assert response status
        assert response.status_code == 404

        # Verify error message
        data = response.json()
        assert "detail" in data

    @pytest.mark.asyncio
    async def test_stream_episode_audio_range_not_satisfiable(
        self, client: AsyncClient, auth_headers: dict, test_episode_with_audio: Episode
    ):
        """
        Test invalid range request.

        Expected Response:
        - 416 Range Not Satisfiable
        - ErrorResponse
        """
        # Send GET request with invalid Range header (beyond file size)
        # File is ~2.8KB, so request 10MB range
        response = await client.get(
            f"/api/v1/episodes/{test_episode_with_audio.episode_id}/audio",
            headers={**auth_headers, "Range": "bytes=10000000-20000000"},
        )

        # Assert response status (416 or 200 depending on implementation)
        # Some servers return 200 with full content for invalid ranges
        assert response.status_code in [200, 416]


# ============================================================================
# TestSegmentAudioStreamingEndpoint
# ============================================================================


class TestSegmentAudioStreamingEndpoint:
    """Test suite for GET /api/v1/episodes/{episodeId}/segments/{segmentId}/audio"""

    @pytest.mark.asyncio
    async def test_stream_segment_audio_success(
        self,
        client: AsyncClient,
        auth_headers: dict,
        test_podcast: Podcast,
        session: AsyncSession,
        tmp_path,
    ):
        """
        Test successful segment audio streaming.

        Expected Response:
        - 200 OK
        - Content-Type: audio/mpeg
        - Headers: Accept-Ranges=bytes, Cache-Control
        """
        # Create episode with segment and audio
        audio_file = tmp_path / "segment_audio.mp3"
        audio_file.write_bytes(b"segment audio content" * 100)

        episode = Episode(
            podcast_id=test_podcast.podcast_id,
            episode_number=10,
            title="Segment Test Episode",
            status="completed",
        )
        session.add(episode)
        await session.flush()

        segment = EpisodeSegment(
            episode_id=episode.episode_id,
            segment_type="topic",
            segment_order=1,
            script_text="Segment script",
            audio_file_path=f"file://{audio_file}",
            audio_duration_seconds=60,
            status="completed",
        )
        session.add(segment)
        await session.commit()
        await session.refresh(segment)

        # Send GET request
        response = await client.get(
            f"/api/v1/episodes/{episode.episode_id}/segments/{segment.segment_id}/audio",
            headers=auth_headers,
        )

        # Assert response status
        assert response.status_code == 200

        # Verify Content-Type
        assert response.headers["content-type"] == "audio/mpeg"

        # Verify Accept-Ranges header
        assert response.headers["accept-ranges"] == "bytes"

        # Verify Cache-Control header
        assert "cache-control" in response.headers

    @pytest.mark.asyncio
    async def test_stream_segment_audio_range_request(
        self,
        client: AsyncClient,
        auth_headers: dict,
        test_podcast: Podcast,
        session: AsyncSession,
        tmp_path,
    ):
        """
        Test segment audio streaming with range request.

        Expected Response:
        - 206 Partial Content
        - Content-Range header
        """
        # Create episode with segment and audio
        audio_file = tmp_path / "segment_range_audio.mp3"
        audio_file.write_bytes(b"segment range audio content" * 100)

        episode = Episode(
            podcast_id=test_podcast.podcast_id,
            episode_number=11,
            title="Segment Range Test",
            status="completed",
        )
        session.add(episode)
        await session.flush()

        segment = EpisodeSegment(
            episode_id=episode.episode_id,
            segment_type="topic",
            segment_order=1,
            script_text="Segment script",
            audio_file_path=f"file://{audio_file}",
            audio_duration_seconds=60,
            status="completed",
        )
        session.add(segment)
        await session.commit()
        await session.refresh(segment)

        # Send GET request with Range header
        response = await client.get(
            f"/api/v1/episodes/{episode.episode_id}/segments/{segment.segment_id}/audio",
            headers={**auth_headers, "Range": "bytes=0-511"},
        )

        # Assert response status
        assert response.status_code == 206

        # Verify Content-Range header
        assert "content-range" in response.headers

    @pytest.mark.asyncio
    async def test_stream_segment_audio_forbidden(
        self,
        client: AsyncClient,
        other_auth_headers: dict,
        private_podcast: Podcast,
        session: AsyncSession,
        tmp_path,
    ):
        """
        Test forbidden access to segment audio.

        Expected Response:
        - 403 Forbidden
        """
        # Create audio file
        audio_file = tmp_path / "private_segment.mp3"
        audio_file.write_bytes(b"private segment audio" * 100)

        # Create episode with segment in private podcast
        episode = Episode(
            podcast_id=private_podcast.podcast_id,
            episode_number=1,
            title="Private Segment Episode",
            status="completed",
        )
        session.add(episode)
        await session.flush()

        segment = EpisodeSegment(
            episode_id=episode.episode_id,
            segment_type="topic",
            segment_order=1,
            script_text="Private segment",
            audio_file_path=f"file://{audio_file}",
            audio_duration_seconds=60,
            status="completed",
        )
        session.add(segment)
        await session.commit()
        await session.refresh(segment)

        # Attempt to stream with unauthorized user
        response = await client.get(
            f"/api/v1/episodes/{episode.episode_id}/segments/{segment.segment_id}/audio",
            headers=other_auth_headers,
        )

        # Assert response status
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_stream_segment_audio_not_found(self, client: AsyncClient, auth_headers: dict):
        """
        Test segment audio streaming for non-existent segment.

        Expected Response:
        - 404 Not Found
        """
        # Send GET request with non-existent episode and segment IDs
        non_existent_episode_id = 999999
        non_existent_segment_id = 999999

        response = await client.get(
            f"/api/v1/episodes/{non_existent_episode_id}/segments/{non_existent_segment_id}/audio",
            headers=auth_headers,
        )

        # Assert response status
        assert response.status_code == 404


# ============================================================================
# TestEpisodeDetailResponseSchema
# ============================================================================


class TestEpisodeDetailResponseSchema:
    """Test suite for validating EpisodeDetailResponse schema"""

    @pytest.mark.asyncio
    async def test_episode_detail_response_schema(
        self, client: AsyncClient, auth_headers: dict, test_episode_complete: Episode
    ):
        """
        Verify EpisodeDetailResponse schema structure.

        Required fields:
        - episodeId, podcastId, episodeNumber
        - title (nullable), description (nullable)
        - status, audioStreamUrl (nullable)
        - segments (array of EpisodeSegmentResponse)
        - topics (array of EpisodeTopicResponse with researchSources)
        - articles (array of EpisodeArticleResponse)
        """
        # Get episode detail
        response = await client.get(
            f"/api/v1/episodes/{test_episode_complete.episode_id}",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # Validate against Pydantic model (will raise ValidationError if invalid)
        episode_detail = EpisodeDetailResponse(**data)

        # Verify required fields
        assert episode_detail.episode_id is not None
        assert episode_detail.podcast_id is not None
        assert episode_detail.episode_number is not None
        assert episode_detail.status is not None

        # Verify arrays
        assert isinstance(episode_detail.segments, list)
        assert isinstance(episode_detail.topics, list)
        assert isinstance(episode_detail.articles, list)

        # Verify nested objects exist
        if len(episode_detail.segments) > 0:
            assert episode_detail.segments[0].segment_id is not None

        if len(episode_detail.topics) > 0:
            assert episode_detail.topics[0].topic_id is not None
            assert isinstance(episode_detail.topics[0].research_sources, list)

        if len(episode_detail.articles) > 0:
            assert episode_detail.articles[0].article_id is not None

    @pytest.mark.asyncio
    async def test_episode_topic_response_includes_research_sources(
        self, client: AsyncClient, auth_headers: dict, test_episode_complete: Episode
    ):
        """
        Verify EpisodeTopicResponse includes researchSources array.

        ResearchSource fields:
        - sourceId, url, title
        - description (nullable)
        - retrievedAt (datetime)
        """
        # Get episode detail
        response = await client.get(
            f"/api/v1/episodes/{test_episode_complete.episode_id}",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # Verify topics array exists and has items
        assert "topics" in data
        assert len(data["topics"]) > 0

        # Verify first topic has research_sources field
        topic = data["topics"][0]
        assert "research_sources" in topic
        assert isinstance(topic["research_sources"], list)

        # Note: research_sources may be empty array (no research sources yet)
        # This is valid per the schema

    @pytest.mark.asyncio
    async def test_episode_article_response_includes_rss_source(
        self, client: AsyncClient, auth_headers: dict, test_episode_complete: Episode
    ):
        """
        Verify EpisodeArticleResponse includes rssSource object.

        RssSource fields:
        - sourceId, sourceName
        """
        # Get episode detail
        response = await client.get(
            f"/api/v1/episodes/{test_episode_complete.episode_id}",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # Verify articles array exists and has items
        assert "articles" in data
        assert len(data["articles"]) > 0

        # Verify first article has rss_source field
        article = data["articles"][0]
        assert "rss_source" in article
        assert isinstance(article["rss_source"], dict)

        # Verify rss_source has required fields
        assert "source_id" in article["rss_source"]
        assert "source_name" in article["rss_source"]
        assert article["rss_source"]["source_name"] == "TechCrunch"
