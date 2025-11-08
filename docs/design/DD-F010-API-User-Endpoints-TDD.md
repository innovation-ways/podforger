# DD-F010: API User Endpoints - Test Coverage Implementation

**Status:** PENDING
**Priority:** CRITICAL
**Coverage Impact:** 55% → 60% (+5%)
**Estimated Tests:** ~50 integration tests
**Target Coverage:** 80%+ for all user-facing API endpoints

---

## Executive Summary

This document specifies comprehensive test coverage requirements for **3 user-facing API endpoint modules** currently at **0% test coverage**. These endpoints handle podcast wizard creation, RSS source management, and user profile operations - critical user-facing features.

**Critical Gaps:**
- All 3 user endpoint files have **zero test coverage**
- No tests for podcast creation wizard workflow
- Missing tests for user profile CRUD operations
- No tests for user-specific RSS source management

---

## Files Requiring Tests

### User API Endpoints (3 files - 0% coverage)

| File | Lines | Function | Priority |
|------|-------|----------|----------|
| `app/api/v1/podcast_wizard.py` | 65 | Podcast creation wizard | CRITICAL |
| `app/api/v1/rss_sources.py` | 43 | User RSS source management | HIGH |
| `app/api/v1/user_profile.py` | 52 | User profile operations | HIGH |

**Total Lines:** 160 lines requiring test coverage

---

## Test Requirements

### Coverage Targets

**Minimum Requirements:**
- **80% line coverage** for each file
- **90%+ coverage** for podcast wizard (critical user journey)
- **All HTTP methods tested:** GET, POST, PATCH, DELETE
- **All status codes tested:** 200, 201, 400, 401, 403, 404, 422

---

## Module 1: Podcast Wizard (`podcast_wizard.py`)

### Critical User Journey
```
1. User selects content areas
2. User selects/creates casters
3. User configures episode settings
4. User uploads cover image
5. User reviews and creates podcast
```

### Required Tests (25-30 tests)

#### Content Areas
```python
async def test_list_content_areas_authenticated():
    """Test listing available content areas."""
    response = await client_user.get("/api/v1/podcasts/content-areas")
    assert response.status_code == 200
    assert "items" in response.json()

async def test_list_content_areas_unauthenticated():
    """Test content areas require authentication."""
    response = await client.get("/api/v1/podcasts/content-areas")
    assert response.status_code == 401
```

#### Caster References
```python
async def test_list_caster_references():
    """Test listing available caster templates."""
    response = await client_user.get("/api/v1/podcasts/casters/references")
    assert response.status_code == 200

async def test_filter_caster_references_by_gender():
    """Test filtering casters by gender."""
    response = await client_user.get(
        "/api/v1/podcasts/casters/references",
        params={"gender": "male"}
    )
    assert response.status_code == 200
    items = response.json()["items"]
    assert all(c["gender"] == "male" for c in items)

async def test_get_caster_reference_avatar():
    """Test retrieving caster avatar image."""
    response = await client_user.get("/api/v1/podcasts/casters/references/1/avatar")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("image/")

async def test_get_caster_reference_voice_sample():
    """Test retrieving voice sample."""
    response = await client_user.get("/api/v1/podcasts/casters/references/1/voice-sample")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("audio/")
```

#### Cover Image Upload
```python
async def test_upload_cover_image_valid():
    """Test uploading valid cover image."""
    with open("test_image.jpg", "rb") as f:
        response = await client_user.post(
            "/api/v1/podcasts/upload-cover",
            files={"file": ("cover.jpg", f, "image/jpeg")}
        )
    assert response.status_code == 200
    assert "preview" in response.json()  # base64 preview

async def test_upload_cover_image_invalid_type():
    """Test rejection of invalid image types."""
    with open("test.txt", "rb") as f:
        response = await client_user.post(
            "/api/v1/podcasts/upload-cover",
            files={"file": ("cover.txt", f, "text/plain")}
        )
    assert response.status_code == 422

async def test_upload_cover_image_too_large():
    """Test rejection of oversized images."""
    # Create 15MB image (exceeds 10MB limit)
    large_image = b"x" * (15 * 1024 * 1024)
    response = await client_user.post(
        "/api/v1/podcasts/upload-cover",
        files={"file": ("cover.jpg", large_image, "image/jpeg")}
    )
    assert response.status_code == 422

async def test_get_podcast_cover_image():
    """Test retrieving podcast cover image."""
    response = await client_user.get("/api/v1/podcasts/1/cover")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("image/")

async def test_get_placeholder_cover():
    """Test placeholder cover generation."""
    response = await client_user.get("/api/v1/podcasts/placeholder-cover")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/svg+xml"
```

#### Podcast Creation
```python
async def test_create_podcast_complete_workflow():
    """Test complete podcast creation with all fields."""
    data = {
        "title": "Tech Daily",
        "description": "Daily tech news",
        "language": "en",
        "coverImageData": "data:image/jpeg;base64,...",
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
        "hostCasterId": 1,
        "guestCasterIds": [2],
        "contentAreaIds": [1, 2]
    }
    response = await client_user.post("/api/v1/podcasts", json=data)
    assert response.status_code == 201
    assert response.json()["id"] is not None

async def test_create_podcast_missing_required_fields():
    """Test validation of required fields."""
    data = {"title": "Incomplete"}
    response = await client_user.post("/api/v1/podcasts", json=data)
    assert response.status_code == 422

async def test_create_podcast_invalid_segment_mix():
    """Test segment mix validation rules."""
    data = {
        "title": "Test",
        "segmentMix": {
            "totalDurationMinutes": 15,
            "segments": {
                # Missing required intro and outro
                "news": {"included": True, "targetMinutes": 10}
            }
        }
    }
    response = await client_user.post("/api/v1/podcasts", json=data)
    assert response.status_code == 422
    assert "intro" in response.json()["detail"].lower()

async def test_create_podcast_creates_scheduled_tasks():
    """Test podcast creation schedules episodes."""
    data = {...}  # Valid podcast data
    response = await client_user.post("/api/v1/podcasts", json=data)
    podcast_id = response.json()["id"]

    # Verify scheduled task created
    schedules = await get_scheduled_tasks(podcast_id)
    assert len(schedules) > 0
    assert schedules[0]["task_type"] == "episode_generation"
```

#### Podcast Updates
```python
async def test_update_podcast_details():
    """Test updating podcast details."""
    data = {"title": "Updated Title", "description": "New description"}
    response = await client_user.patch("/api/v1/podcasts/1", json=data)
    assert response.status_code == 200
    assert response.json()["title"] == "Updated Title"

async def test_update_podcast_ownership_check():
    """Test users can only update their own podcasts."""
    # User A creates podcast
    podcast = await create_podcast(user_a)
    # User B tries to update
    response = await client_user_b.patch(f"/api/v1/podcasts/{podcast.id}", json={"title": "Hijack"})
    assert response.status_code == 403

async def test_toggle_podcast_public_private():
    """Test publishing/unpublishing podcast."""
    response = await client_user.patch("/api/v1/podcasts/1/publish", json={"is_public": True})
    assert response.status_code == 200
    assert response.json()["is_public"] is True
```

#### Podcast Listing & Filtering
```python
async def test_list_user_podcasts():
    """Test listing podcasts for authenticated user."""
    response = await client_user.get("/api/v1/podcasts")
    assert response.status_code == 200
    assert "items" in response.json()

async def test_list_podcasts_pagination():
    """Test podcast listing pagination."""
    response = await client_user.get("/api/v1/podcasts?limit=10&offset=0")
    assert response.status_code == 200
    assert len(response.json()["items"]) <= 10

async def test_list_podcasts_filter_by_status():
    """Test filtering podcasts by status."""
    response = await client_user.get("/api/v1/podcasts?status=active")
    assert response.status_code == 200
    items = response.json()["items"]
    assert all(p["status"] == "active" for p in items)
```

---

## Module 2: RSS Sources (`rss_sources.py`)

### Required Tests (15-20 tests)

#### User RSS Source Management
```python
async def test_list_user_rss_sources():
    """Test listing RSS sources for authenticated user."""
    response = await client_user.get("/api/v1/rss-sources")
    assert response.status_code == 200

async def test_add_rss_source():
    """Test adding new RSS source."""
    data = {
        "url": "https://example.com/feed.xml",
        "name": "Tech News Feed"
    }
    response = await client_user.post("/api/v1/rss-sources", json=data)
    assert response.status_code == 201

async def test_add_rss_source_invalid_url():
    """Test validation of RSS feed URL."""
    data = {"url": "not-a-url", "name": "Invalid"}
    response = await client_user.post("/api/v1/rss-sources", json=data)
    assert response.status_code == 422

async def test_add_rss_source_duplicate():
    """Test duplicate RSS source detection."""
    data = {"url": "https://example.com/feed.xml", "name": "Feed"}
    await client_user.post("/api/v1/rss-sources", json=data)
    # Attempt duplicate
    response = await client_user.post("/api/v1/rss-sources", json=data)
    assert response.status_code in [400, 409]

async def test_update_rss_source():
    """Test updating RSS source."""
    data = {"name": "Updated Name"}
    response = await client_user.patch("/api/v1/rss-sources/1", json=data)
    assert response.status_code == 200

async def test_delete_rss_source():
    """Test deleting RSS source."""
    response = await client_user.delete("/api/v1/rss-sources/1")
    assert response.status_code == 204

async def test_rss_source_ownership():
    """Test users can only access their own RSS sources."""
    # User A creates RSS source
    source = await create_rss_source(user_a)
    # User B tries to access
    response = await client_user_b.get(f"/api/v1/rss-sources/{source.id}")
    assert response.status_code == 403
```

---

## Module 3: User Profile (`user_profile.py`)

### Required Tests (10-15 tests)

#### Profile Operations
```python
async def test_get_current_user_profile():
    """Test retrieving current user profile."""
    response = await client_user.get("/api/v1/users/me/profile")
    assert response.status_code == 200
    assert "email" in response.json()

async def test_get_profile_unauthenticated():
    """Test profile requires authentication."""
    response = await client.get("/api/v1/users/me/profile")
    assert response.status_code == 401

async def test_update_user_profile():
    """Test updating user profile."""
    data = {
        "first_name": "John",
        "last_name": "Doe",
        "display_name": "JohnD"
    }
    response = await client_user.patch("/api/v1/users/me/profile", json=data)
    assert response.status_code == 200
    assert response.json()["first_name"] == "John"

async def test_update_email_validation():
    """Test email format validation."""
    data = {"email": "invalid-email"}
    response = await client_user.patch("/api/v1/users/me/profile", json=data)
    assert response.status_code == 422

async def test_get_user_preferences():
    """Test retrieving user preferences."""
    response = await client_user.get("/api/v1/users/me/preferences")
    assert response.status_code == 200
    assert "theme" in response.json()

async def test_update_user_preferences():
    """Test updating user preferences."""
    data = {"theme": "dark", "email_notifications": False}
    response = await client_user.patch("/api/v1/users/me/preferences", json=data)
    assert response.status_code == 200

async def test_get_user_activity_stats():
    """Test retrieving user activity statistics."""
    response = await client_user.get("/api/v1/users/me/activity")
    assert response.status_code == 200
    assert "podcasts_count" in response.json()
```

---

## Test File Organization

```
tests/integration/api/
├── test_podcast_wizard_api.py      (25-30 tests)
├── test_rss_sources_api.py         (15-20 tests)
└── test_user_profile_api.py        (10-15 tests)

Total: ~50 integration tests
```

---

## Acceptance Criteria

**Each user endpoint file must have:**
- [ ] ≥80% line coverage
- [ ] All HTTP methods tested
- [ ] Authentication tests (401 when not authenticated)
- [ ] Authorization tests (users can only access their own data)
- [ ] Input validation tests
- [ ] File upload tests (podcast wizard)
- [ ] Image validation tests (cover images)
- [ ] Schedule creation tests (podcast wizard)

**Module-Wide Requirements:**
- [ ] All 3 files reach ≥80% coverage
- [ ] End-to-end podcast creation workflow tested
- [ ] All user data properly isolated (users can't see others' data)
- [ ] All file uploads validated for type and size
- [ ] Zero failing tests

---

## TDD Workflow

**🔴 RED:** Write failing tests for each endpoint
**🟢 GREEN:** Verify tests pass (endpoints already exist)
**🔵 REFACTOR:** Add edge cases, improve test quality

---

## Dependencies

- `docs/design/DD-F004-Podcast-Wizard.md` - Podcast wizard specification
- `backend/app/api/v1/podcast_wizard.py` - Source code
- `backend/app/schemas/podcast_wizard.py` - Pydantic schemas
- `backend/app/services/cover_image_service.py` - Cover image logic

---

**Status:** Ready for implementation
**Last Updated:** 2025-11-08
**Document Version:** 1.0
