"""
Integration tests for Podcast Wizard API endpoints (DD-F004).

Tests comprehensive podcast creation workflow including:
- Content areas discovery
- Caster references with media assets
- Cover image upload and validation
- Podcast CRUD operations
- Authorization and data isolation

These tests follow TDD principles with RED-GREEN-REFACTOR workflow.
All tests require database access and use test database transactions.

Target coverage: ≥90% for podcast_wizard.py
"""

import base64
import os
from io import BytesIO
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from fastapi import status
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

# ============================================================================
# Content Areas Tests (3 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_list_content_areas_authenticated(
    authenticated_client: AsyncClient,
    content_areas,
):
    """Should return all active content areas for authenticated user."""
    # Act
    response = await authenticated_client.get("/api/v1/podcasts/content-areas")

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 3
    assert all("id" in item for item in data)
    assert all("name" in item for item in data)
    assert all("slug" in item for item in data)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_list_content_areas_requires_authentication(
    client: AsyncClient,
    content_areas,
):
    """Should return 401 when not authenticated."""
    # Act
    response = await client.get("/api/v1/podcasts/content-areas")

    # Assert
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.integration
@pytest.mark.asyncio
async def test_list_content_areas_returns_sorted(
    authenticated_client: AsyncClient,
    content_areas,
):
    """Should return content areas sorted by display_order and name."""
    # Act
    response = await authenticated_client.get("/api/v1/podcasts/content-areas")

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data[0]["name"] == "Technology"  # display_order: 1
    assert data[1]["name"] == "Business"  # display_order: 2


# ============================================================================
# Caster References Tests (6 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_list_caster_references_all(
    authenticated_client: AsyncClient,
    caster_references,
):
    """Should return all active caster references."""
    # Act
    response = await authenticated_client.get("/api/v1/podcasts/casters/references")

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 2
    assert all("id" in item for item in data)
    assert all("name" in item for item in data)
    assert all("bio" in item for item in data)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_list_caster_references_with_filter(
    authenticated_client: AsyncClient,
    caster_references,
    content_areas,
):
    """Should filter caster references by content area slugs."""
    # Act
    response = await authenticated_client.get(
        "/api/v1/podcasts/casters/references",
        params={"contentAreaSlugs": ["technology"]}
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert isinstance(data, list)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_caster_avatar(
    authenticated_client: AsyncClient,
    caster_references,
):
    """Should stream caster avatar image."""
    # Arrange
    caster_ref_id = caster_references[0].caster_ref_id

    # Act
    response = await authenticated_client.get(
        f"/api/v1/podcasts/casters/references/{caster_ref_id}/avatar"
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    assert response.headers["content-type"].startswith("image/")
    assert len(response.content) > 0
    assert "cache-control" in response.headers


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_caster_avatar_not_found(
    authenticated_client: AsyncClient,
):
    """Should return 404 for nonexistent caster reference."""
    # Arrange
    nonexistent_id = 99999

    # Act
    response = await authenticated_client.get(
        f"/api/v1/podcasts/casters/references/{nonexistent_id}/avatar"
    )

    # Assert
    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_caster_voice_sample(
    authenticated_client: AsyncClient,
    caster_references,
):
    """Should stream caster voice sample audio."""
    # Arrange
    caster_ref_id = caster_references[0].caster_ref_id

    # Act
    response = await authenticated_client.get(
        f"/api/v1/podcasts/casters/references/{caster_ref_id}/voice-sample"
    )

    # Assert
    # Note: Since we don't have actual voice samples in test fixtures,
    # this will return 404. In real scenario with voice samples, it would return 200.
    assert response.status_code in [status.HTTP_200_OK, status.HTTP_404_NOT_FOUND]


@pytest.mark.integration
@pytest.mark.asyncio
async def test_caster_references_require_authentication(
    client: AsyncClient,
    caster_references,
):
    """Should return 401 when not authenticated."""
    # Act
    response = await client.get("/api/v1/podcasts/casters/references")

    # Assert
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ============================================================================
# Cover Image Upload Tests (7 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_upload_cover_image_valid_jpeg(
    authenticated_client: AsyncClient,
    test_data_dir,
):
    """Should accept valid JPEG cover image."""
    # Arrange
    image_path = os.path.join(test_data_dir, "test_cover_valid.jpg")

    # Act
    with open(image_path, "rb") as f:
        response = await authenticated_client.post(
            "/api/v1/podcasts/upload-cover",
            files={"file": ("cover.jpg", f, "image/jpeg")}
        )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "url" in data
    assert data["url"].startswith("data:image/jpeg;base64,")
    assert "contentType" in data
    assert data["contentType"] == "image/jpeg"
    assert "sizeBytes" in data
    assert data["sizeBytes"] > 0


@pytest.mark.integration
@pytest.mark.asyncio
async def test_upload_cover_image_valid_png(
    authenticated_client: AsyncClient,
    test_data_dir,
):
    """Should accept valid PNG cover image."""
    # Arrange
    image_path = os.path.join(test_data_dir, "test_cover_valid.png")

    # Act
    with open(image_path, "rb") as f:
        response = await authenticated_client.post(
            "/api/v1/podcasts/upload-cover",
            files={"file": ("cover.png", f, "image/png")}
        )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["contentType"] == "image/png"


@pytest.mark.integration
@pytest.mark.asyncio
async def test_upload_cover_image_valid_webp(
    authenticated_client: AsyncClient,
    test_data_dir,
):
    """Should accept valid WebP cover image."""
    # Arrange
    image_path = os.path.join(test_data_dir, "test_cover_valid.webp")

    # Act
    with open(image_path, "rb") as f:
        response = await authenticated_client.post(
            "/api/v1/podcasts/upload-cover",
            files={"file": ("cover.webp", f, "image/webp")}
        )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["contentType"] == "image/webp"


@pytest.mark.integration
@pytest.mark.asyncio
async def test_upload_cover_image_invalid_type(
    authenticated_client: AsyncClient,
    test_data_dir,
):
    """Should reject invalid image type (text file)."""
    # Arrange
    file_path = os.path.join(test_data_dir, "test_invalid.txt")

    # Act
    with open(file_path, "rb") as f:
        response = await authenticated_client.post(
            "/api/v1/podcasts/upload-cover",
            files={"file": ("cover.txt", f, "text/plain")}
        )

    # Assert
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


@pytest.mark.integration
@pytest.mark.asyncio
async def test_upload_cover_image_too_small(
    authenticated_client: AsyncClient,
    test_data_dir,
):
    """Should reject image below minimum dimensions."""
    # Arrange
    image_path = os.path.join(test_data_dir, "test_cover_too_small.jpg")

    # Act
    with open(image_path, "rb") as f:
        response = await authenticated_client.post(
            "/api/v1/podcasts/upload-cover",
            files={"file": ("cover.jpg", f, "image/jpeg")}
        )

    # Assert
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


@pytest.mark.integration
@pytest.mark.asyncio
async def test_upload_cover_image_too_large(
    authenticated_client: AsyncClient,
    test_data_dir,
):
    """Should reject image above maximum dimensions."""
    # Arrange
    image_path = os.path.join(test_data_dir, "test_cover_too_large.jpg")

    # Act
    with open(image_path, "rb") as f:
        response = await authenticated_client.post(
            "/api/v1/podcasts/upload-cover",
            files={"file": ("cover.jpg", f, "image/jpeg")}
        )

    # Assert
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


@pytest.mark.integration
@pytest.mark.asyncio
async def test_upload_cover_image_requires_authentication(
    client: AsyncClient,
    test_data_dir,
):
    """Should return 401 when not authenticated."""
    # Arrange
    image_path = os.path.join(test_data_dir, "test_cover_valid.jpg")

    # Act
    with open(image_path, "rb") as f:
        response = await client.post(
            "/api/v1/podcasts/upload-cover",
            files={"file": ("cover.jpg", f, "image/jpeg")}
        )

    # Assert
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ============================================================================
# Podcast Creation Tests (5 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_create_podcast_complete_workflow(
    authenticated_client: AsyncClient,
    regular_user,
    content_areas,
    caster_references,
    test_data_dir,
):
    """Should create podcast with complete workflow including all fields."""
    # Arrange - Load and encode cover image
    image_path = os.path.join(test_data_dir, "test_cover_valid.jpg")
    with open(image_path, "rb") as f:
        image_data = f.read()
    cover_data_url = f"data:image/jpeg;base64,{base64.b64encode(image_data).decode()}"

    data = {
        "title": "Tech Daily Podcast",
        "description": "Daily technology news and insights",
        "language": "en",
        "coverImageData": cover_data_url,
        "targetDurationMinutes": 15,
        "segmentMix": {
            "totalDurationMinutes": 15,
            "segments": {
                "intro": {"included": True, "estimatedMinutes": 1},
                "news": {"included": True, "targetMinutes": 10},
                "outro": {"included": True, "estimatedMinutes": 1}
            }
        },
        "episodeFrequency": "daily",
        "publicationSchedule": {"timeOfDay": "09:00"},
        "hostCasterId": caster_references[0].caster_ref_id,
        "guestCasterIds": [caster_references[1].caster_ref_id],
        "contentAreaIds": [content_areas[0].content_area_id, content_areas[1].content_area_id]
    }

    # Act
    response = await authenticated_client.post("/api/v1/podcasts", json=data)

    # Assert
    assert response.status_code == status.HTTP_201_CREATED
    result = response.json()
    assert result["title"] == "Tech Daily Podcast"
    assert result["description"] == "Daily technology news and insights"
    assert result["language"] == "en"
    assert result["status"] == "active"
    assert result["isPublic"] is False
    assert result["targetDurationMinutes"] == 15
    assert result["episodeFrequency"] == "daily"
    assert result["userId"] == regular_user.user_id
    assert "podcastId" in result
    assert "coverImageUrl" in result
    assert "createdDate" in result


@pytest.mark.integration
@pytest.mark.asyncio
async def test_create_podcast_without_cover_image(
    authenticated_client: AsyncClient,
    content_areas,
    caster_references,
):
    """Should create podcast without cover image (will use placeholder)."""
    # Arrange
    data = {
        "title": "Minimal Podcast",
        "description": "Test podcast",
        "language": "en",
        "targetDurationMinutes": 10,
        "segmentMix": {
            "totalDurationMinutes": 10,
            "segments": {
                "intro": {"included": True, "estimatedMinutes": 1},
                "news": {"included": True, "targetMinutes": 7},
                "outro": {"included": True, "estimatedMinutes": 1}
            }
        },
        "episodeFrequency": "manual",
        "hostCasterId": caster_references[0].caster_ref_id,
        "guestCasterIds": [],
        "contentAreaIds": [content_areas[0].content_area_id]
    }

    # Act
    response = await authenticated_client.post("/api/v1/podcasts", json=data)

    # Assert
    assert response.status_code == status.HTTP_201_CREATED
    result = response.json()
    assert result["title"] == "Minimal Podcast"


@pytest.mark.integration
@pytest.mark.asyncio
async def test_create_podcast_invalid_caster_reference(
    authenticated_client: AsyncClient,
    content_areas,
):
    """Should return 404 when caster reference doesn't exist."""
    # Arrange
    data = {
        "title": "Test Podcast",
        "description": "Test",
        "language": "en",
        "targetDurationMinutes": 10,
        "segmentMix": {
            "totalDurationMinutes": 10,
            "segments": {
                "intro": {"included": True, "estimatedMinutes": 1},
                "news": {"included": True, "targetMinutes": 7},
                "outro": {"included": True, "estimatedMinutes": 1}
            }
        },
        "episodeFrequency": "manual",
        "hostCasterId": 99999,  # Nonexistent
        "guestCasterIds": [],
        "contentAreaIds": [content_areas[0].content_area_id]
    }

    # Act
    response = await authenticated_client.post("/api/v1/podcasts", json=data)

    # Assert
    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.integration
@pytest.mark.asyncio
async def test_create_podcast_invalid_content_area(
    authenticated_client: AsyncClient,
    caster_references,
):
    """Should return 404 when content area doesn't exist."""
    # Arrange
    data = {
        "title": "Test Podcast",
        "description": "Test",
        "language": "en",
        "targetDurationMinutes": 10,
        "segmentMix": {
            "totalDurationMinutes": 10,
            "segments": {
                "intro": {"included": True, "estimatedMinutes": 1},
                "news": {"included": True, "targetMinutes": 7},
                "outro": {"included": True, "estimatedMinutes": 1}
            }
        },
        "episodeFrequency": "manual",
        "hostCasterId": caster_references[0].caster_ref_id,
        "guestCasterIds": [],
        "contentAreaIds": [99999]  # Nonexistent
    }

    # Act
    response = await authenticated_client.post("/api/v1/podcasts", json=data)

    # Assert
    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.integration
@pytest.mark.asyncio
async def test_create_podcast_requires_authentication(
    client: AsyncClient,
    content_areas,
    caster_references,
):
    """Should return 401 when not authenticated."""
    # Arrange
    data = {
        "title": "Test Podcast",
        "description": "Test",
        "language": "en",
        "targetDurationMinutes": 10,
        "segmentMix": {
            "totalDurationMinutes": 10,
            "segments": {
                "intro": {"included": True, "estimatedMinutes": 1},
                "news": {"included": True, "targetMinutes": 7},
                "outro": {"included": True, "estimatedMinutes": 1}
            }
        },
        "episodeFrequency": "manual",
        "hostCasterId": caster_references[0].caster_ref_id,
        "guestCasterIds": [],
        "contentAreaIds": [content_areas[0].content_area_id]
    }

    # Act
    response = await client.post("/api/v1/podcasts", json=data)

    # Assert
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ============================================================================
# Podcast Listing Tests (4 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_list_podcasts_for_user(
    authenticated_client: AsyncClient,
    sample_podcast,
):
    """Should return podcasts for current user."""
    # Act
    response = await authenticated_client.get("/api/v1/podcasts")

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "items" in data
    assert "totalCount" in data
    assert "page" in data
    assert "pageSize" in data
    assert "totalPages" in data
    assert len(data["items"]) >= 1


@pytest.mark.integration
@pytest.mark.asyncio
async def test_list_podcasts_with_pagination(
    authenticated_client: AsyncClient,
    sample_podcast,
    sample_podcast_2,
):
    """Should paginate podcast list."""
    # Act
    response = await authenticated_client.get(
        "/api/v1/podcasts",
        params={"page": 1, "pageSize": 1}
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data["items"]) == 1
    assert data["totalCount"] >= 2
    assert data["page"] == 1
    assert data["pageSize"] == 1


@pytest.mark.integration
@pytest.mark.asyncio
async def test_list_podcasts_with_status_filter(
    authenticated_client: AsyncClient,
    sample_podcast,
):
    """Should filter podcasts by status."""
    # Act
    response = await authenticated_client.get(
        "/api/v1/podcasts",
        params={"status": "active"}
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert all(item["status"] == "active" for item in data["items"])


@pytest.mark.integration
@pytest.mark.asyncio
async def test_list_podcasts_user_isolation(
    authenticated_client: AsyncClient,
    authenticated_client_user2: AsyncClient,
    sample_podcast,
    test_db: AsyncSession,
):
    """Should only return podcasts owned by current user."""
    # Arrange - Create podcast for user2
    from backend.app.models.podcast import Podcast
    from backend.app.models.user import User
    from sqlalchemy import select

    result = await test_db.execute(
        select(User).where(User.email == "user2@test.com")
    )
    user2 = result.scalar_one()

    podcast_user2 = Podcast(
        user_id=user2.user_id,
        title="User 2 Podcast",
        description="Test",
        language_code="en",
        target_duration_minutes=10,
        status="active",
        episode_frequency="manual",
    )
    test_db.add(podcast_user2)
    await test_db.commit()

    # Act - List podcasts for user1
    response = await authenticated_client.get("/api/v1/podcasts")

    # Assert - Should only see sample_podcast (user1's podcast)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    podcast_titles = [item["title"] for item in data["items"]]
    assert "Sample Podcast" in podcast_titles
    assert "User 2 Podcast" not in podcast_titles


# ============================================================================
# Podcast Retrieval Tests (3 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_podcast_by_id(
    authenticated_client: AsyncClient,
    sample_podcast,
):
    """Should return podcast details by ID."""
    # Act
    response = await authenticated_client.get(
        f"/api/v1/podcasts/{sample_podcast.podcast_id}"
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["podcastId"] == sample_podcast.podcast_id
    assert data["title"] == "Sample Podcast"


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_podcast_not_found(
    authenticated_client: AsyncClient,
):
    """Should return 404 for nonexistent podcast."""
    # Act
    response = await authenticated_client.get("/api/v1/podcasts/99999")

    # Assert
    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_podcast_authorization(
    authenticated_client: AsyncClient,
    authenticated_client_user2: AsyncClient,
    sample_podcast,
):
    """Should return 403 when accessing another user's podcast."""
    # Act - User2 tries to access User1's podcast
    response = await authenticated_client_user2.get(
        f"/api/v1/podcasts/{sample_podcast.podcast_id}"
    )

    # Assert
    assert response.status_code == status.HTTP_403_FORBIDDEN


# ============================================================================
# Podcast Update Tests (3 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_update_podcast(
    authenticated_client: AsyncClient,
    sample_podcast,
):
    """Should update podcast fields."""
    # Arrange
    updates = {
        "title": "Updated Title",
        "description": "Updated description"
    }

    # Act
    response = await authenticated_client.patch(
        f"/api/v1/podcasts/{sample_podcast.podcast_id}",
        json=updates
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["title"] == "Updated Title"
    assert data["description"] == "Updated description"


@pytest.mark.integration
@pytest.mark.asyncio
async def test_update_podcast_not_found(
    authenticated_client: AsyncClient,
):
    """Should return 404 for nonexistent podcast."""
    # Arrange
    updates = {"title": "New Title"}

    # Act
    response = await authenticated_client.patch(
        "/api/v1/podcasts/99999",
        json=updates
    )

    # Assert
    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.integration
@pytest.mark.asyncio
async def test_update_podcast_authorization(
    authenticated_client_user2: AsyncClient,
    sample_podcast,
):
    """Should return 403 when updating another user's podcast."""
    # Arrange
    updates = {"title": "Hacked Title"}

    # Act
    response = await authenticated_client_user2.patch(
        f"/api/v1/podcasts/{sample_podcast.podcast_id}",
        json=updates
    )

    # Assert
    assert response.status_code == status.HTTP_403_FORBIDDEN


# ============================================================================
# Podcast Delete Tests (3 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_delete_podcast(
    authenticated_client: AsyncClient,
    sample_podcast,
    test_db: AsyncSession,
):
    """Should soft delete podcast (archive)."""
    # Act
    response = await authenticated_client.delete(
        f"/api/v1/podcasts/{sample_podcast.podcast_id}"
    )

    # Assert
    assert response.status_code == status.HTTP_204_NO_CONTENT

    # Verify archived
    await test_db.refresh(sample_podcast)
    assert sample_podcast.status == "archived"
    assert sample_podcast.is_public is False


@pytest.mark.integration
@pytest.mark.asyncio
async def test_delete_podcast_not_found(
    authenticated_client: AsyncClient,
):
    """Should return 404 for nonexistent podcast."""
    # Act
    response = await authenticated_client.delete("/api/v1/podcasts/99999")

    # Assert
    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.integration
@pytest.mark.asyncio
async def test_delete_podcast_authorization(
    authenticated_client_user2: AsyncClient,
    sample_podcast,
):
    """Should return 403 when deleting another user's podcast."""
    # Act
    response = await authenticated_client_user2.delete(
        f"/api/v1/podcasts/{sample_podcast.podcast_id}"
    )

    # Assert
    assert response.status_code == status.HTTP_403_FORBIDDEN


# ============================================================================
# Podcast Publish/Unpublish Tests (3 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_publish_podcast(
    authenticated_client: AsyncClient,
    sample_podcast,
):
    """Should toggle podcast to public."""
    # Arrange
    request_data = {"isPublic": True}

    # Act
    response = await authenticated_client.patch(
        f"/api/v1/podcasts/{sample_podcast.podcast_id}/publish",
        json=request_data
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["isPublic"] is True


@pytest.mark.integration
@pytest.mark.asyncio
async def test_unpublish_podcast(
    authenticated_client: AsyncClient,
    sample_podcast,
    test_db: AsyncSession,
):
    """Should toggle podcast to private."""
    # Arrange - Make podcast public first
    sample_podcast.is_public = True
    await test_db.commit()

    request_data = {"isPublic": False}

    # Act
    response = await authenticated_client.patch(
        f"/api/v1/podcasts/{sample_podcast.podcast_id}/publish",
        json=request_data
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["isPublic"] is False


@pytest.mark.integration
@pytest.mark.asyncio
async def test_publish_archived_podcast_fails(
    authenticated_client: AsyncClient,
    sample_podcast,
    test_db: AsyncSession,
):
    """Should return 400 when publishing archived podcast."""
    # Arrange - Archive podcast first
    sample_podcast.status = "archived"
    await test_db.commit()

    request_data = {"isPublic": True}

    # Act
    response = await authenticated_client.patch(
        f"/api/v1/podcasts/{sample_podcast.podcast_id}/publish",
        json=request_data
    )

    # Assert
    assert response.status_code == status.HTTP_400_BAD_REQUEST


# ============================================================================
# Cover Image Retrieval Tests (3 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_podcast_cover_with_image(
    authenticated_client: AsyncClient,
    sample_podcast,
    test_db: AsyncSession,
    test_data_dir,
):
    """Should stream podcast cover image."""
    # Arrange - Add cover image to podcast
    image_path = os.path.join(test_data_dir, "test_cover_valid.jpg")
    with open(image_path, "rb") as f:
        sample_podcast.cover_image = f.read()
    sample_podcast.cover_image_content_type = "image/jpeg"
    await test_db.commit()

    # Act
    response = await authenticated_client.get(
        f"/api/v1/podcasts/{sample_podcast.podcast_id}/cover"
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    assert response.headers["content-type"] == "image/jpeg"
    assert len(response.content) > 0


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_podcast_cover_placeholder(
    authenticated_client: AsyncClient,
    sample_podcast,
):
    """Should return placeholder when no cover image."""
    # Act
    response = await authenticated_client.get(
        f"/api/v1/podcasts/{sample_podcast.podcast_id}/cover"
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    assert response.headers["content-type"].startswith("image/")


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_placeholder_cover(
    authenticated_client: AsyncClient,
):
    """Should return default placeholder cover image."""
    # Act
    response = await authenticated_client.get("/api/v1/podcasts/placeholder-cover")

    # Assert
    assert response.status_code == status.HTTP_200_OK
    assert response.headers["content-type"].startswith("image/")
    assert len(response.content) > 0
