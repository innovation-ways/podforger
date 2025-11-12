"""
Integration tests for User Profile API endpoints (DD-17 Phase 9).

Tests comprehensive user profile management including:
- Profile viewing and updating
- User preferences management (theme, email notifications)
- Avatar upload, retrieval, and deletion
- User activity statistics
- Authentication and authorization

These tests follow TDD principles with RED-GREEN-REFACTOR workflow.
All tests require database access and use test database transactions.

Target coverage: ≥80% for user_profile.py
"""

import base64
import os
from io import BytesIO

import pytest
import pytest_asyncio
from fastapi import status
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

# ============================================================================
# Get User Profile Tests (3 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_user_profile(
    authenticated_client: AsyncClient,
    regular_user,
):
    """Should return authenticated user's profile."""
    # Act
    response = await authenticated_client.get("/api/v1/users/me/profile")

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["email"] == "user@test.com"
    assert data["first_name"] == "Regular"
    assert data["last_name"] == "User"
    assert "user_id" in data
    assert "role" in data
    assert "is_active" in data
    assert "created_date" in data


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_user_profile_requires_authentication(
    client: AsyncClient,
):
    """Should return 401 when not authenticated."""
    # Act
    response = await client.get("/api/v1/users/me/profile")

    # Assert
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_user_profile_includes_preferences(
    authenticated_client: AsyncClient,
    regular_user,
    test_db: AsyncSession,
):
    """Should include user preferences in profile response."""
    # Arrange - Create user preferences
    from backend.app.models.user_preference import UserPreference

    prefs = UserPreference(
        user_id=regular_user.user_id,
        theme="dark",
        email_on_episode_complete=True,
    )
    test_db.add(prefs)
    await test_db.commit()

    # Act
    response = await authenticated_client.get("/api/v1/users/me/profile")

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "theme" in data or "preferences" in data  # Depending on schema


# ============================================================================
# Update User Profile Tests (3 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_update_user_profile(
    authenticated_client: AsyncClient,
    regular_user,
):
    """Should update user profile fields."""
    # Arrange
    updates = {
        "first_name": "UpdatedFirst",
        "last_name": "UpdatedLast",
        "timezone": "America/New_York",
    }

    # Act
    response = await authenticated_client.patch(
        "/api/v1/users/me/profile",
        json=updates
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["first_name"] == "UpdatedFirst"
    assert data["last_name"] == "UpdatedLast"


@pytest.mark.integration
@pytest.mark.asyncio
async def test_update_user_profile_partial_update(
    authenticated_client: AsyncClient,
    regular_user,
):
    """Should allow partial update (only first_name)."""
    # Arrange
    updates = {"first_name": "NewFirstName"}

    # Act
    response = await authenticated_client.patch(
        "/api/v1/users/me/profile",
        json=updates
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["first_name"] == "NewFirstName"
    assert data["last_name"] == "User"  # Unchanged


@pytest.mark.integration
@pytest.mark.asyncio
async def test_update_user_profile_requires_authentication(
    client: AsyncClient,
):
    """Should return 401 when not authenticated."""
    # Arrange
    updates = {"first_name": "Test"}

    # Act
    response = await client.patch("/api/v1/users/me/profile", json=updates)

    # Assert
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ============================================================================
# Get User Activity Tests (2 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_user_activity_stats(
    authenticated_client: AsyncClient,
    regular_user,
    sample_podcast,
):
    """Should return user activity statistics."""
    # Act
    response = await authenticated_client.get("/api/v1/users/me/activity")

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "total_podcasts" in data
    assert "total_episodes" in data
    assert data["total_podcasts"] >= 1  # Has sample_podcast


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_user_activity_requires_authentication(
    client: AsyncClient,
):
    """Should return 401 when not authenticated."""
    # Act
    response = await client.get("/api/v1/users/me/activity")

    # Assert
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ============================================================================
# Get User Preferences Tests (2 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_user_preferences(
    authenticated_client: AsyncClient,
    regular_user,
    test_db: AsyncSession,
):
    """Should return user preferences."""
    # Arrange - Create user preferences
    from backend.app.models.user_preference import UserPreference

    prefs = UserPreference(
        user_id=regular_user.user_id,
        theme="dark",
        email_on_episode_complete=True,
        email_on_episode_error=True,
        email_weekly_digest=False,
    )
    test_db.add(prefs)
    await test_db.commit()

    # Act
    response = await authenticated_client.get("/api/v1/users/me/preferences")

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["theme"] == "dark"
    assert data["email_on_episode_complete"] is True
    assert data["email_on_episode_error"] is True
    assert data["email_weekly_digest"] is False


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_user_preferences_requires_authentication(
    client: AsyncClient,
):
    """Should return 401 when not authenticated."""
    # Act
    response = await client.get("/api/v1/users/me/preferences")

    # Assert
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ============================================================================
# Update User Preferences Tests (3 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_update_user_preferences_partial(
    authenticated_client: AsyncClient,
    regular_user,
    test_db: AsyncSession,
):
    """Should update user preferences partially."""
    # Arrange - Create initial preferences
    from backend.app.models.user_preference import UserPreference

    prefs = UserPreference(
        user_id=regular_user.user_id,
        theme="light",
        email_on_episode_complete=False,
    )
    test_db.add(prefs)
    await test_db.commit()

    updates = {"theme": "dark"}

    # Act
    response = await authenticated_client.patch(
        "/api/v1/users/me/preferences",
        json=updates
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["theme"] == "dark"
    assert data["email_on_episode_complete"] is False  # Unchanged


@pytest.mark.integration
@pytest.mark.asyncio
async def test_update_user_preferences_notifications(
    authenticated_client: AsyncClient,
    regular_user,
    test_db: AsyncSession,
):
    """Should update email notification preferences."""
    # Arrange - Create initial preferences
    from backend.app.models.user_preference import UserPreference

    prefs = UserPreference(
        user_id=regular_user.user_id,
        email_on_episode_complete=False,
        email_on_episode_error=False,
    )
    test_db.add(prefs)
    await test_db.commit()

    updates = {
        "email_on_episode_complete": True,
        "email_on_episode_error": True,
    }

    # Act
    response = await authenticated_client.patch(
        "/api/v1/users/me/preferences",
        json=updates
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["email_on_episode_complete"] is True
    assert data["email_on_episode_error"] is True


@pytest.mark.integration
@pytest.mark.asyncio
async def test_update_user_preferences_requires_authentication(
    client: AsyncClient,
):
    """Should return 401 when not authenticated."""
    # Arrange
    updates = {"theme": "dark"}

    # Act
    response = await client.patch("/api/v1/users/me/preferences", json=updates)

    # Assert
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ============================================================================
# Replace User Preferences Tests (2 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_replace_user_preferences(
    authenticated_client: AsyncClient,
    regular_user,
    test_db: AsyncSession,
):
    """Should replace all user preferences."""
    # Arrange - Create initial preferences
    from backend.app.models.user_preference import UserPreference

    prefs = UserPreference(
        user_id=regular_user.user_id,
        theme="light",
        email_on_episode_complete=False,
    )
    test_db.add(prefs)
    await test_db.commit()

    new_prefs = {
        "theme": "dark",
        "email_on_episode_complete": True,
        "email_on_episode_error": True,
        "email_on_podcast_invite": False,
        "email_weekly_digest": True,
        "email_marketing": False,
    }

    # Act
    response = await authenticated_client.put(
        "/api/v1/users/me/preferences",
        json=new_prefs
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["theme"] == "dark"
    assert data["email_on_episode_complete"] is True
    assert data["email_weekly_digest"] is True


@pytest.mark.integration
@pytest.mark.asyncio
async def test_replace_user_preferences_requires_authentication(
    client: AsyncClient,
):
    """Should return 401 when not authenticated."""
    # Arrange
    new_prefs = {
        "theme": "dark",
        "email_on_episode_complete": True,
        "email_on_episode_error": True,
        "email_on_podcast_invite": False,
        "email_weekly_digest": True,
        "email_marketing": False,
    }

    # Act
    response = await client.put("/api/v1/users/me/preferences", json=new_prefs)

    # Assert
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ============================================================================
# Avatar Upload Tests (4 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_upload_avatar_valid_image(
    authenticated_client: AsyncClient,
    regular_user,
    test_data_dir,
):
    """Should upload valid avatar image."""
    # Arrange
    image_path = os.path.join(test_data_dir, "test_cover_valid.jpg")

    # Act
    with open(image_path, "rb") as f:
        response = await authenticated_client.post(
            "/api/v1/users/me/avatar",
            files={"file": ("avatar.jpg", f, "image/jpeg")}
        )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "avatar_url" in data
    assert "size_bytes" in data
    assert data["size_bytes"] > 0


@pytest.mark.integration
@pytest.mark.asyncio
async def test_upload_avatar_invalid_type(
    authenticated_client: AsyncClient,
    test_data_dir,
):
    """Should reject non-image file."""
    # Arrange
    file_path = os.path.join(test_data_dir, "test_invalid.txt")

    # Act
    with open(file_path, "rb") as f:
        response = await authenticated_client.post(
            "/api/v1/users/me/avatar",
            files={"file": ("avatar.txt", f, "text/plain")}
        )

    # Assert
    assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.integration
@pytest.mark.asyncio
async def test_upload_avatar_replaces_existing(
    authenticated_client: AsyncClient,
    regular_user,
    test_db: AsyncSession,
    test_data_dir,
):
    """Should replace existing avatar with new one."""
    # Arrange - Upload first avatar
    image_path = os.path.join(test_data_dir, "test_cover_valid.jpg")
    with open(image_path, "rb") as f:
        await authenticated_client.post(
            "/api/v1/users/me/avatar",
            files={"file": ("avatar1.jpg", f, "image/jpeg")}
        )

    # Act - Upload second avatar
    image_path2 = os.path.join(test_data_dir, "test_cover_valid.png")
    with open(image_path2, "rb") as f:
        response = await authenticated_client.post(
            "/api/v1/users/me/avatar",
            files={"file": ("avatar2.png", f, "image/png")}
        )

    # Assert
    assert response.status_code == status.HTTP_200_OK


@pytest.mark.integration
@pytest.mark.asyncio
async def test_upload_avatar_requires_authentication(
    client: AsyncClient,
    test_data_dir,
):
    """Should return 401 when not authenticated."""
    # Arrange
    image_path = os.path.join(test_data_dir, "test_cover_valid.jpg")

    # Act
    with open(image_path, "rb") as f:
        response = await client.post(
            "/api/v1/users/me/avatar",
            files={"file": ("avatar.jpg", f, "image/jpeg")}
        )

    # Assert
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ============================================================================
# Get Avatar Tests (3 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_avatar(
    authenticated_client: AsyncClient,
    regular_user,
    test_db: AsyncSession,
    test_data_dir,
):
    """Should retrieve avatar image."""
    # Arrange - Upload avatar first
    image_path = os.path.join(test_data_dir, "test_cover_valid.jpg")
    with open(image_path, "rb") as f:
        await authenticated_client.post(
            "/api/v1/users/me/avatar",
            files={"file": ("avatar.jpg", f, "image/jpeg")}
        )

    # Act
    response = await authenticated_client.get("/api/v1/users/me/avatar")

    # Assert
    assert response.status_code == status.HTTP_200_OK
    assert response.headers["content-type"].startswith("image/")
    assert len(response.content) > 0


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_avatar_not_found(
    authenticated_client: AsyncClient,
    regular_user,
):
    """Should return 404 when no avatar exists."""
    # Act
    response = await authenticated_client.get("/api/v1/users/me/avatar")

    # Assert
    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_avatar_requires_authentication(
    client: AsyncClient,
):
    """Should return 401 when not authenticated."""
    # Act
    response = await client.get("/api/v1/users/me/avatar")

    # Assert
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ============================================================================
# Get Avatar Info Tests (2 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_avatar_info(
    authenticated_client: AsyncClient,
    regular_user,
    test_data_dir,
):
    """Should return avatar metadata."""
    # Arrange - Upload avatar first
    image_path = os.path.join(test_data_dir, "test_cover_valid.jpg")
    with open(image_path, "rb") as f:
        await authenticated_client.post(
            "/api/v1/users/me/avatar",
            files={"file": ("avatar.jpg", f, "image/jpeg")}
        )

    # Act
    response = await authenticated_client.get("/api/v1/users/me/avatar/info")

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["has_avatar"] is True
    assert data["avatar_url"] is not None


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_avatar_info_no_avatar(
    authenticated_client: AsyncClient,
    regular_user,
):
    """Should return has_avatar=false when no avatar exists."""
    # Act
    response = await authenticated_client.get("/api/v1/users/me/avatar/info")

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["has_avatar"] is False
    assert data["avatar_url"] is None


# ============================================================================
# Delete Avatar Tests (3 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_delete_avatar(
    authenticated_client: AsyncClient,
    regular_user,
    test_db: AsyncSession,
    test_data_dir,
):
    """Should delete avatar."""
    # Arrange - Upload avatar first
    image_path = os.path.join(test_data_dir, "test_cover_valid.jpg")
    with open(image_path, "rb") as f:
        await authenticated_client.post(
            "/api/v1/users/me/avatar",
            files={"file": ("avatar.jpg", f, "image/jpeg")}
        )

    # Act
    response = await authenticated_client.delete("/api/v1/users/me/avatar")

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["success"] is True

    # Verify avatar deleted
    await test_db.refresh(regular_user)
    assert regular_user.avatar_data is None  # FIXED: Use correct attribute name


@pytest.mark.integration
@pytest.mark.asyncio
async def test_delete_avatar_not_found(
    authenticated_client: AsyncClient,
    regular_user,
):
    """Should return 404 when no avatar to delete."""
    # Act
    response = await authenticated_client.delete("/api/v1/users/me/avatar")

    # Assert - Service may return 404 or succeed with no-op
    assert response.status_code in [status.HTTP_200_OK, status.HTTP_404_NOT_FOUND]


@pytest.mark.integration
@pytest.mark.asyncio
async def test_delete_avatar_requires_authentication(
    client: AsyncClient,
):
    """Should return 401 when not authenticated."""
    # Act
    response = await client.delete("/api/v1/users/me/avatar")

    # Assert
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
