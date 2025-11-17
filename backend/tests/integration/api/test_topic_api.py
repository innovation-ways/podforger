"""
Integration tests for Topic Management API endpoints.

Tests the full Topic CRUD API with authentication, authorization, and database integration.
"""

import pytest
import pytest_asyncio
from httpx import AsyncClient


@pytest.mark.asyncio
class TestTopicAPI:
    """Integration tests for topic management endpoints."""

    @pytest_asyncio.fixture
    async def sample_podcast(self, session, regular_user):
        """Create a sample podcast for testing."""
        from app.models.podcast import Podcast

        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Test Podcast",
            description="Test podcast for topics",
            language_code="en",
            is_active=True,
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)
        return podcast

    @pytest_asyncio.fixture
    async def other_user_podcast(self, session, other_user):
        """Create podcast owned by different user."""
        from app.models.user import User
        from app.models.podcast import Podcast
        from app.auth.password import hash_password

        other = User(
            email="other@example.com",
            hashed_password=hash_password("Other123!"),
            first_name="Other",
            last_name="User",
            is_active=True,
            is_verified=True,
        )
        session.add(other)
        await session.flush()

        podcast = Podcast(
            user_id=other.user_id,
            title="Other's Podcast",
            description="Owned by other user",
            language_code="en",
            is_active=True,
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)
        return podcast

    async def test_create_manual_topic_success(
        self, client: AsyncClient, user_token, sample_podcast, session
    ):
        """Test successful manual topic creation."""
        response = await client.post(
            f"/api/v1/podcasts/{sample_podcast.podcast_id}/topics",
            json={
                "title": "AI in Healthcare",
                "description": "How AI is transforming medical diagnosis",
            },
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "AI in Healthcare"
        assert data["podcast_id"] == sample_podcast.podcast_id
        assert data["topic_source"] == "manual"
        assert data["status"] == "active"
        assert data["is_used"] is False
        assert data["relevance_score"] == 100

    async def test_create_topic_requires_auth(
        self, client: AsyncClient, sample_podcast
    ):
        """Test that creating topic requires authentication."""
        response = await client.post(
            f"/api/v1/podcasts/{sample_podcast.podcast_id}/topics",
            json={"title": "Test Topic", "description": "Test"},
        )

        assert response.status_code == 401

    async def test_create_topic_requires_editor_role(
        self, client: AsyncClient, user_token, other_user_podcast
    ):
        """Test that creating topic requires editor/owner role."""
        response = await client.post(
            f"/api/v1/podcasts/{other_user_podcast.podcast_id}/topics",
            json={"title": "Test Topic", "description": "Test"},
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code == 403

    async def test_create_topic_validates_title_length(
        self, client: AsyncClient, user_token, sample_podcast
    ):
        """Test title validation (min 5 chars)."""
        response = await client.post(
            f"/api/v1/podcasts/{sample_podcast.podcast_id}/topics",
            json={"title": "AI", "description": "Too short"},
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code == 422

    async def test_list_topics_pagination(
        self, client: AsyncClient, user_token, sample_podcast, session
    ):
        """Test topic listing with pagination."""
        from app.models.topic import Topic

        # Create 25 topics
        for i in range(25):
            topic = Topic(
                podcast_id=sample_podcast.podcast_id,
                topic_title=f"Topic {i}",
                topic_description=f"Description {i}",
                topic_source="llm",
                status="active",
                is_used=False,
            )
            session.add(topic)
        await session.commit()

        # Get page 1
        response = await client.get(
            f"/api/v1/podcasts/{sample_podcast.podcast_id}/topics?page=1&page_size=10",
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["topics"]) == 10
        assert data["total"] == 25
        assert data["page"] == 1
        assert data["page_size"] == 10

    async def test_list_topics_filter_by_status(
        self, client: AsyncClient, user_token, sample_podcast, session
    ):
        """Test filtering topics by status."""
        from app.models.topic import Topic

        # Create active topics
        for i in range(3):
            topic = Topic(
                podcast_id=sample_podcast.podcast_id,
                topic_title=f"Active Topic {i}",
                topic_description=f"Description {i}",
                topic_source="llm",
                status="active",
                is_used=False,
            )
            session.add(topic)

        # Create archived topic
        archived = Topic(
            podcast_id=sample_podcast.podcast_id,
            topic_title="Archived Topic",
            topic_description="Old topic",
            topic_source="llm",
            status="archived",
            is_used=False,
        )
        session.add(archived)
        await session.commit()

        # Filter by active
        response = await client.get(
            f"/api/v1/podcasts/{sample_podcast.podcast_id}/topics?status=active",
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["topics"]) == 3
        for topic in data["topics"]:
            assert topic["status"] == "active"

    async def test_list_topics_filter_by_source(
        self, client: AsyncClient, user_token, sample_podcast, session
    ):
        """Test filtering topics by source."""
        from app.models.topic import Topic

        # Create manual and LLM topics
        manual = Topic(
            podcast_id=sample_podcast.podcast_id,
            topic_title="Manual Topic",
            topic_description="User created",
            topic_source="manual",
            status="active",
            is_used=False,
        )
        session.add(manual)

        for i in range(3):
            llm_topic = Topic(
                podcast_id=sample_podcast.podcast_id,
                topic_title=f"LLM Topic {i}",
                topic_description=f"Generated {i}",
                topic_source="llm",
                status="active",
                is_used=False,
            )
            session.add(llm_topic)
        await session.commit()

        # Filter by manual
        response = await client.get(
            f"/api/v1/podcasts/{sample_podcast.podcast_id}/topics?source=manual",
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["topics"]) == 1
        assert data["topics"][0]["topic_source"] == "manual"

    async def test_get_topic_details(
        self, client: AsyncClient, user_token, sample_podcast, session
    ):
        """Test getting specific topic details."""
        from app.models.topic import Topic

        topic = Topic(
            podcast_id=sample_podcast.podcast_id,
            topic_title="Test Topic",
            topic_description="Test description",
            topic_source="manual",
            status="active",
            is_used=False,
        )
        session.add(topic)
        await session.commit()
        await session.refresh(topic)

        response = await client.get(
            f"/api/v1/podcasts/{sample_podcast.podcast_id}/topics/{topic.topic_id}",
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["topic_id"] == topic.topic_id
        assert data["title"] == "Test Topic"
        assert data["topic_source"] == "manual"

    async def test_get_topic_not_found(
        self, client: AsyncClient, user_token, sample_podcast
    ):
        """Test getting non-existent topic returns 404."""
        response = await client.get(
            f"/api/v1/podcasts/{sample_podcast.podcast_id}/topics/99999",
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code == 404

    async def test_update_topic_title_and_description(
        self, client: AsyncClient, user_token, sample_podcast, session
    ):
        """Test updating topic title and description."""
        from app.models.topic import Topic

        topic = Topic(
            podcast_id=sample_podcast.podcast_id,
            topic_title="Original Title",
            topic_description="Original description",
            topic_source="manual",
            status="active",
            is_used=False,
        )
        session.add(topic)
        await session.commit()
        await session.refresh(topic)

        response = await client.patch(
            f"/api/v1/podcasts/{sample_podcast.podcast_id}/topics/{topic.topic_id}",
            json={
                "title": "Updated Title",
                "description": "Updated description",
            },
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Updated Title"
        assert data["description"] == "Updated description"

    async def test_update_topic_status_to_archived(
        self, client: AsyncClient, user_token, sample_podcast, session
    ):
        """Test archiving a topic by updating status."""
        from app.models.topic import Topic

        topic = Topic(
            podcast_id=sample_podcast.podcast_id,
            topic_title="Active Topic",
            topic_description="Will be archived",
            topic_source="manual",
            status="active",
            is_used=False,
        )
        session.add(topic)
        await session.commit()
        await session.refresh(topic)

        response = await client.patch(
            f"/api/v1/podcasts/{sample_podcast.podcast_id}/topics/{topic.topic_id}",
            json={"status": "archived"},
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "archived"

    async def test_update_topic_invalid_status(
        self, client: AsyncClient, user_token, sample_podcast, session
    ):
        """Test that invalid status values are rejected."""
        from app.models.topic import Topic

        topic = Topic(
            podcast_id=sample_podcast.podcast_id,
            topic_title="Test Topic",
            topic_description="Test",
            topic_source="manual",
            status="active",
            is_used=False,
        )
        session.add(topic)
        await session.commit()
        await session.refresh(topic)

        response = await client.patch(
            f"/api/v1/podcasts/{sample_podcast.podcast_id}/topics/{topic.topic_id}",
            json={"status": "invalid_status"},
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code == 400

    async def test_delete_topic_archives_it(
        self, client: AsyncClient, user_token, sample_podcast, session
    ):
        """Test that DELETE archives topic instead of hard deleting."""
        from app.models.topic import Topic

        topic = Topic(
            podcast_id=sample_podcast.podcast_id,
            topic_title="To Be Deleted",
            topic_description="Will be archived",
            topic_source="manual",
            status="active",
            is_used=False,
        )
        session.add(topic)
        await session.commit()
        await session.refresh(topic)
        topic_id = topic.topic_id

        response = await client.delete(
            f"/api/v1/podcasts/{sample_podcast.podcast_id}/topics/{topic_id}",
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code == 204

        # Verify topic still exists but is archived
        from sqlalchemy import select
        result = await session.execute(
            select(Topic).where(Topic.topic_id == topic_id)
        )
        archived_topic = result.scalar_one_or_none()
        assert archived_topic is not None
        assert archived_topic.status == "archived"

    async def test_topics_isolated_by_podcast(
        self, client: AsyncClient, user_token, sample_podcast, session, regular_user
    ):
        """Test that topics are isolated between podcasts."""
        from app.models.podcast import Podcast
        from app.models.topic import Topic

        # Create second podcast for same user
        podcast2 = Podcast(
            user_id=regular_user.user_id,
            title="Second Podcast",
            description="Another podcast",
            language_code="en",
            is_active=True,
        )
        session.add(podcast2)
        await session.flush()

        # Create topics for each podcast
        topic1 = Topic(
            podcast_id=sample_podcast.podcast_id,
            topic_title="Podcast 1 Topic",
            topic_description="For podcast 1",
            topic_source="manual",
            status="active",
            is_used=False,
        )
        topic2 = Topic(
            podcast_id=podcast2.podcast_id,
            topic_title="Podcast 2 Topic",
            topic_description="For podcast 2",
            topic_source="manual",
            status="active",
            is_used=False,
        )
        session.add_all([topic1, topic2])
        await session.commit()

        # List topics for podcast1
        response1 = await client.get(
            f"/api/v1/podcasts/{sample_podcast.podcast_id}/topics",
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response1.status_code == 200
        data1 = response1.json()
        assert len(data1["topics"]) == 1
        assert data1["topics"][0]["title"] == "Podcast 1 Topic"

        # List topics for podcast2
        response2 = await client.get(
            f"/api/v1/podcasts/{podcast2.podcast_id}/topics",
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response2.status_code == 200
        data2 = response2.json()
        assert len(data2["topics"]) == 1
        assert data2["topics"][0]["title"] == "Podcast 2 Topic"

    async def test_admin_can_manage_any_podcast_topics(
        self, client: AsyncClient, admin_token, other_user_podcast, session
    ):
        """Test that admin can manage topics for any podcast."""
        # Admin creates topic in other user's podcast
        response = await client.post(
            f"/api/v1/podcasts/{other_user_podcast.podcast_id}/topics",
            json={
                "title": "Admin Created Topic",
                "description": "Created by admin",
            },
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Admin Created Topic"
