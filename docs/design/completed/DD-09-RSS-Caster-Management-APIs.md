# Design Document: RSS Source & Caster Management APIs

**Document ID**: `DD-09-RSS-Caster-Management-APIs`
**Task/Issue ID**: `1.8.1, 1.8.2`
**Author**: AI Agent
**Created**: 2025-10-25
**Last Updated**: 2025-10-25
**Status**: `DRAFT`

---

## Document Control

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 0.1 | 2025-10-25 | AI Agent | Initial stub created |
| 1.0 | 2025-10-25 | AI Agent | Complete design specification |

---

## Table of Contents

1. [Overview and Context](#1-overview-and-context)
2. [Goals and Success Criteria](#2-goals-and-success-criteria)
3. [Database Schema Validation](#3-database-schema-validation)
4. [Test-First Design (TDD)](#4-test-first-design-tdd)
5. [Detailed Implementation Design](#5-detailed-implementation-design)
6. [API Design](#6-api-design)
7. [Observability & Monitoring](#7-observability--monitoring)
8. [AI-First Development Practices](#8-ai-first-development-practices)
9. [Dependencies](#9-dependencies)
10. [Risks and Mitigation](#10-risks-and-mitigation)
11. [Testing Strategy](#11-testing-strategy)
12. [Migration and Rollout](#12-migration-and-rollout)
13. [Future Enhancements](#13-future-enhancements)
14. [Success Metrics](#14-success-metrics)
15. [Security Considerations](#15-security-considerations)
16. [Documentation](#16-documentation)

---

## 1. Overview and Context

### 1.1 Purpose

This design document specifies the **RSS Source & Caster Management APIs** for PodForger, which provide CRUD operations and administrative functionality for managing RSS feed sources and podcast casters (hosts/guests).

### 1.2 Background

These APIs enable administrators and podcast owners to:
- Configure RSS feed sources for article fetching
- Manage casters with voice configurations and personality traits
- Control active/inactive status
- Trigger manual RSS fetches
- Filter and search casters by role, language, expertise

### 1.3 Scope

**In Scope**:
- RSS Source CRUD operations (create, read, update, delete)
- RSS Source listing with pagination and filtering
- Manual RSS fetch triggering
- Caster CRUD operations with voice file management
- Caster personality traits and expertise management
- Caster listing with filtering (role, language, active status)
- Voice file upload and validation

**Out of Scope** (Future Enhancements):
- Bulk RSS source import
- RSS source health monitoring dashboard
- Caster voice sample preview/playback
- Advanced personality trait editor UI
- Caster analytics (usage in episodes)

### 1.4 System Architecture Context

```
┌─────────────────────────────────────────────────────────┐
│              DD-09: Management APIs                     │
│                                                          │
│  ┌────────────────────────────────────┐                │
│  │   RSS Source Management            │                │
│  │  - CRUD operations                 │                │
│  │  - Fetch interval validation       │                │
│  │  - Manual fetch triggering         │                │
│  │  - Active/inactive control         │                │
│  └────────────────────────────────────┘                │
│                                                          │
│  ┌────────────────────────────────────┐                │
│  │   Caster Management                │                │
│  │  - CRUD operations                 │                │
│  │  - Voice file upload/validation    │                │
│  │  - Personality traits management   │                │
│  │  - Role assignment (host/guest)    │                │
│  └────────────────────────────────────┘                │
└─────────────────────────────────────────────────────────┘
         │                          │
         ▼                          ▼
  ┌─────────────┐          ┌─────────────┐
  │  DD-04: RSS │          │  DD-08: TTS │
  │  Fetching   │          │  Audio Gen  │
  └─────────────┘          └─────────────┘
```

### 1.5 Key Decisions

| Decision | Rationale |
|----------|-----------|
| Simple CRUD operations | Admin utility APIs, no complex business logic needed |
| Pagination for listings | Support large numbers of RSS sources and casters |
| Active/inactive flag | Soft delete pattern, preserve historical data |
| Voice file upload | Enable self-service caster creation with voice cloning |
| Manual fetch trigger | Allow admins to force RSS fetch on-demand |
| Personality traits as JSON | Flexible schema for future trait additions |

---

## 2. Goals and Success Criteria

### 2.1 Functional Goals

1. **RSS Source Management**
   - ✅ Create RSS source with URL and fetch interval validation
   - ✅ Read RSS source details
   - ✅ Update RSS source configuration
   - ✅ Delete (soft delete via is_active flag)
   - ✅ List RSS sources with pagination and filtering
   - ✅ Trigger manual RSS fetch

2. **Caster Management**
   - ✅ Create caster with voice file upload
   - ✅ Read caster details including personality traits
   - ✅ Update caster configuration
   - ✅ Delete (soft delete via is_active flag)
   - ✅ List casters with filtering (role, language, active)
   - ✅ Manage personality traits and expertise areas

### 2.2 Non-Functional Goals

1. **Performance**
   - List operations <500ms for 1000 records
   - Create/Update operations <200ms
   - Voice file upload <5 seconds for 10MB file

2. **Usability**
   - Validation errors with clear messages
   - Pagination with configurable page size
   - Filter support for common use cases

3. **Security**
   - Authentication required (JWT)
   - RBAC: system_admin and podcast_owner only
   - Voice file validation (format, size limits)
   - URL validation to prevent SSRF

### 2.3 Success Criteria

**Must Have**:
- [ ] RSS source CRUD endpoints functional
- [ ] Caster CRUD endpoints functional
- [ ] Pagination working (page, page_size, total_count)
- [ ] Filtering working (active status, role, language)
- [ ] Voice file upload with validation
- [ ] Manual RSS fetch triggering
- [ ] All tests passing (80%+ coverage)

**Should Have**:
- [ ] URL validation to prevent invalid RSS URLs
- [ ] Fetch interval validation (15-1440 minutes)
- [ ] Voice file format validation (WAV only)
- [ ] Personality traits JSON schema validation

**Could Have**:
- [ ] Bulk RSS source creation
- [ ] Caster voice sample preview endpoint
- [ ] RSS source health status

**Won't Have (This Phase)**:
- [ ] RSS source analytics dashboard
- [ ] Caster usage statistics
- [ ] Advanced personality trait editor

---

## 3. Database Schema Validation

### 3.1 Required Tables

All required tables exist in DD-01 database schema. No new tables or migrations needed.

#### 3.1.1 `rss_sources` Table

**Fields**:

| Field | Type | Purpose |
|-------|------|---------|
| rss_id | INTEGER (PK) | Unique RSS source identifier |
| rss_name | VARCHAR(200) | Display name for RSS feed |
| rss_areas | TEXT[] | Expertise areas (e.g., ["technology", "AI"]) |
| feed_url | TEXT | RSS feed URL |
| fetch_interval_minutes | INTEGER | Fetch frequency (15-1440 minutes) |
| created_date | TIMESTAMP | Creation timestamp |
| last_fetched_date | TIMESTAMP | Last successful fetch |
| is_active | BOOLEAN | Active status (soft delete) |

**Constraints**:
- `fetch_interval_minutes` range: 15-1440 (15 minutes to 24 hours)
- `feed_url` must be valid URL
- `is_active` default: true

#### 3.1.2 `casters` Table

**Fields**:

| Field | Type | Purpose |
|-------|------|---------|
| caster_id | INTEGER (PK) | Unique caster identifier |
| caster_name | VARCHAR(100) | Caster display name |
| caster_bio | TEXT | Biography |
| role | VARCHAR(20) | 'host' or 'guest' |
| personality_traits | TEXT | JSON personality traits |
| expertise_areas | TEXT[] | Areas of expertise |
| voice_file | VARCHAR(255) | Voice sample filename |
| language_code | VARCHAR(10) | Language (e.g., 'en', 'fr') |
| is_active | BOOLEAN | Active status (soft delete) |
| created_date | TIMESTAMP | Creation timestamp |

**Constraints**:
- `role` CHECK: IN ('host', 'guest')
- `language_code` format: ISO 639-1 (2-letter code)
- `voice_file` must exist in storage
- `is_active` default: true

### 3.2 Schema Compliance

✅ **All required fields exist** - No schema changes needed
✅ **Constraints support validation** - CHECK constraints for role, fetch interval
✅ **Soft delete pattern** - `is_active` flag for preserving historical data
✅ **Indexing for performance** - Indexes on is_active, role, language_code

**No database migrations required for DD-09**.

---

## 4. Test-First Design (TDD)

### 4.1 TDD Principles

Before implementing any API endpoint:

1. **Write tests FIRST** - Define expected API behavior
2. **Run tests** - They should FAIL (red phase)
3. **Implement endpoint** - Make tests pass (green phase)
4. **Refactor** - Clean up code while keeping tests green
5. **Repeat** - Next endpoint

### 4.2 Test Categories

#### 4.2.1 RSS Source API Tests (12 tests)

```python
# tests/integration/test_rss_source_api.py

@pytest.mark.asyncio
async def test_create_rss_source(client, admin_token):
    """Test creating RSS source with valid data"""
    response = await client.post(
        "/api/v1/rss-sources",
        json={
            "rss_name": "TechCrunch",
            "feed_url": "https://techcrunch.com/feed/",
            "rss_areas": ["technology", "startups"],
            "fetch_interval_minutes": 60
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 201
    data = response.json()
    assert data["rss_name"] == "TechCrunch"
    assert data["feed_url"] == "https://techcrunch.com/feed/"
    assert data["is_active"] is True

@pytest.mark.asyncio
async def test_create_rss_source_invalid_url(client, admin_token):
    """Test creating RSS source with invalid URL"""
    response = await client.post(
        "/api/v1/rss-sources",
        json={
            "rss_name": "Invalid",
            "feed_url": "not-a-url",
            "fetch_interval_minutes": 60
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 422
    assert "feed_url" in response.json()["detail"]

@pytest.mark.asyncio
async def test_create_rss_source_invalid_interval(client, admin_token):
    """Test creating RSS source with invalid fetch interval"""
    response = await client.post(
        "/api/v1/rss-sources",
        json={
            "rss_name": "Test",
            "feed_url": "https://example.com/feed",
            "fetch_interval_minutes": 5  # Too short (min 15)
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 422

@pytest.mark.asyncio
async def test_get_rss_source(client, admin_token, sample_rss_source):
    """Test retrieving RSS source by ID"""
    response = await client.get(
        f"/api/v1/rss-sources/{sample_rss_source.rss_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["rss_id"] == sample_rss_source.rss_id
    assert data["rss_name"] == sample_rss_source.rss_name

@pytest.mark.asyncio
async def test_update_rss_source(client, admin_token, sample_rss_source):
    """Test updating RSS source"""
    response = await client.put(
        f"/api/v1/rss-sources/{sample_rss_source.rss_id}",
        json={
            "rss_name": "Updated Name",
            "fetch_interval_minutes": 120
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["rss_name"] == "Updated Name"
    assert data["fetch_interval_minutes"] == 120

@pytest.mark.asyncio
async def test_delete_rss_source(client, admin_token, sample_rss_source):
    """Test deleting RSS source (soft delete)"""
    response = await client.delete(
        f"/api/v1/rss-sources/{sample_rss_source.rss_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 204

    # Verify soft delete
    response = await client.get(
        f"/api/v1/rss-sources/{sample_rss_source.rss_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    assert response.json()["is_active"] is False

@pytest.mark.asyncio
async def test_list_rss_sources_pagination(client, admin_token):
    """Test listing RSS sources with pagination"""
    # Create 25 RSS sources
    for i in range(25):
        await create_rss_source(name=f"RSS {i}")

    # Page 1
    response = await client.get(
        "/api/v1/rss-sources?page=1&page_size=10",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 10
    assert data["total_count"] == 25
    assert data["page"] == 1
    assert data["page_size"] == 10

@pytest.mark.asyncio
async def test_list_rss_sources_filter_active(client, admin_token):
    """Test filtering RSS sources by active status"""
    active_rss = await create_rss_source(is_active=True)
    inactive_rss = await create_rss_source(is_active=False)

    response = await client.get(
        "/api/v1/rss-sources?is_active=true",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    rss_ids = [item["rss_id"] for item in data["items"]]
    assert active_rss.rss_id in rss_ids
    assert inactive_rss.rss_id not in rss_ids

@pytest.mark.asyncio
async def test_trigger_rss_fetch(client, admin_token, sample_rss_source):
    """Test triggering manual RSS fetch"""
    response = await client.post(
        f"/api/v1/rss-sources/{sample_rss_source.rss_id}/fetch",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 202
    data = response.json()
    assert "job_id" in data

@pytest.mark.asyncio
async def test_rss_source_unauthorized(client):
    """Test RSS source access without authentication"""
    response = await client.get("/api/v1/rss-sources")

    assert response.status_code == 401

@pytest.mark.asyncio
async def test_rss_source_forbidden_viewer(client, viewer_token):
    """Test RSS source creation by viewer (should be forbidden)"""
    response = await client.post(
        "/api/v1/rss-sources",
        json={
            "rss_name": "Test",
            "feed_url": "https://example.com/feed"
        },
        headers={"Authorization": f"Bearer {viewer_token}"}
    )

    assert response.status_code == 403

@pytest.mark.asyncio
async def test_get_nonexistent_rss_source(client, admin_token):
    """Test retrieving non-existent RSS source"""
    response = await client.get(
        "/api/v1/rss-sources/99999",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 404
```

#### 4.2.2 Caster API Tests (14 tests)

```python
# tests/integration/test_caster_api.py

@pytest.mark.asyncio
async def test_create_caster(client, admin_token):
    """Test creating caster with voice file"""
    # Upload voice file first
    voice_file = ("host_voice.wav", open("tests/fixtures/voice.wav", "rb"), "audio/wav")

    response = await client.post(
        "/api/v1/casters",
        data={
            "caster_name": "John Doe",
            "caster_bio": "Technology journalist",
            "role": "host",
            "language_code": "en",
            "expertise_areas": ["technology", "AI"]
        },
        files={"voice_file": voice_file},
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 201
    data = response.json()
    assert data["caster_name"] == "John Doe"
    assert data["role"] == "host"
    assert data["voice_file"] is not None

@pytest.mark.asyncio
async def test_create_caster_invalid_role(client, admin_token):
    """Test creating caster with invalid role"""
    response = await client.post(
        "/api/v1/casters",
        json={
            "caster_name": "Test",
            "role": "invalid_role",  # Not 'host' or 'guest'
            "voice_file": "voice.wav"
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 422

@pytest.mark.asyncio
async def test_create_caster_with_personality_traits(client, admin_token):
    """Test creating caster with personality traits"""
    personality = {
        "humor": 8,
        "enthusiasm": 7,
        "technical_depth": 9,
        "formality": 5
    }

    response = await client.post(
        "/api/v1/casters",
        json={
            "caster_name": "Jane Smith",
            "role": "guest",
            "voice_file": "guest_voice.wav",
            "personality_traits": personality
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 201
    data = response.json()
    assert data["personality_traits"] == personality

@pytest.mark.asyncio
async def test_get_caster(client, admin_token, sample_caster):
    """Test retrieving caster by ID"""
    response = await client.get(
        f"/api/v1/casters/{sample_caster.caster_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["caster_id"] == sample_caster.caster_id
    assert data["caster_name"] == sample_caster.caster_name

@pytest.mark.asyncio
async def test_update_caster(client, admin_token, sample_caster):
    """Test updating caster"""
    response = await client.put(
        f"/api/v1/casters/{sample_caster.caster_id}",
        json={
            "caster_name": "Updated Name",
            "caster_bio": "Updated bio"
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["caster_name"] == "Updated Name"
    assert data["caster_bio"] == "Updated bio"

@pytest.mark.asyncio
async def test_update_caster_voice_file(client, admin_token, sample_caster):
    """Test updating caster voice file"""
    new_voice_file = ("new_voice.wav", open("tests/fixtures/new_voice.wav", "rb"), "audio/wav")

    response = await client.put(
        f"/api/v1/casters/{sample_caster.caster_id}",
        files={"voice_file": new_voice_file},
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["voice_file"] != sample_caster.voice_file

@pytest.mark.asyncio
async def test_delete_caster(client, admin_token, sample_caster):
    """Test deleting caster (soft delete)"""
    response = await client.delete(
        f"/api/v1/casters/{sample_caster.caster_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 204

    # Verify soft delete
    response = await client.get(
        f"/api/v1/casters/{sample_caster.caster_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    assert response.json()["is_active"] is False

@pytest.mark.asyncio
async def test_list_casters_pagination(client, admin_token):
    """Test listing casters with pagination"""
    # Create 30 casters
    for i in range(30):
        await create_caster(name=f"Caster {i}")

    response = await client.get(
        "/api/v1/casters?page=1&page_size=20",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 20
    assert data["total_count"] == 30

@pytest.mark.asyncio
async def test_list_casters_filter_role(client, admin_token):
    """Test filtering casters by role"""
    host = await create_caster(role="host")
    guest = await create_caster(role="guest")

    response = await client.get(
        "/api/v1/casters?role=host",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    caster_ids = [item["caster_id"] for item in data["items"]]
    assert host.caster_id in caster_ids
    assert guest.caster_id not in caster_ids

@pytest.mark.asyncio
async def test_list_casters_filter_language(client, admin_token):
    """Test filtering casters by language"""
    en_caster = await create_caster(language_code="en")
    fr_caster = await create_caster(language_code="fr")

    response = await client.get(
        "/api/v1/casters?language_code=en",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    caster_ids = [item["caster_id"] for item in data["items"]]
    assert en_caster.caster_id in caster_ids
    assert fr_caster.caster_id not in caster_ids

@pytest.mark.asyncio
async def test_list_casters_filter_active(client, admin_token):
    """Test filtering casters by active status"""
    active_caster = await create_caster(is_active=True)
    inactive_caster = await create_caster(is_active=False)

    response = await client.get(
        "/api/v1/casters?is_active=true",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    caster_ids = [item["caster_id"] for item in data["items"]]
    assert active_caster.caster_id in caster_ids
    assert inactive_caster.caster_id not in caster_ids

@pytest.mark.asyncio
async def test_voice_file_upload_invalid_format(client, admin_token):
    """Test voice file upload with invalid format"""
    invalid_file = ("audio.mp3", b"fake mp3 content", "audio/mp3")

    response = await client.post(
        "/api/v1/casters",
        data={
            "caster_name": "Test",
            "role": "host"
        },
        files={"voice_file": invalid_file},
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 422
    assert "WAV" in response.json()["detail"]

@pytest.mark.asyncio
async def test_voice_file_upload_too_large(client, admin_token):
    """Test voice file upload exceeding size limit"""
    large_file = ("huge.wav", b"x" * (20 * 1024 * 1024), "audio/wav")  # 20MB

    response = await client.post(
        "/api/v1/casters",
        data={
            "caster_name": "Test",
            "role": "host"
        },
        files={"voice_file": large_file},
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 422
    assert "10MB" in response.json()["detail"]

@pytest.mark.asyncio
async def test_caster_unauthorized(client):
    """Test caster access without authentication"""
    response = await client.get("/api/v1/casters")

    assert response.status_code == 401
```

### 4.3 Test Coverage Requirements

- **API Tests**: 80%+ coverage for all endpoints
- **Validation Tests**: All input validation rules tested
- **Security Tests**: Authentication and authorization checks
- **Error Handling Tests**: 404, 422, 403 scenarios

---

## 5. Detailed Implementation Design

### 5.1 RSS Source Service

**File**: `backend/services/rss_source_service.py`

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional
import structlog
from validators import url as url_validator

from backend.models import RSSSource
from backend.tasks.rss_tasks import execute_rss_fetch

logger = structlog.get_logger()

class RSSSourceService:
    """
    Service for RSS source management

    Features:
    - CRUD operations with validation
    - URL validation
    - Fetch interval constraints (15-1440 minutes)
    - Soft delete (is_active flag)
    - Manual fetch triggering
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_rss_source(
        self,
        rss_name: str,
        feed_url: str,
        rss_areas: Optional[List[str]] = None,
        fetch_interval_minutes: int = 60
    ) -> RSSSource:
        """
        Create RSS source with validation

        Args:
            rss_name: Display name
            feed_url: RSS feed URL
            rss_areas: Expertise areas
            fetch_interval_minutes: Fetch frequency (15-1440)

        Returns:
            Created RSS source

        Raises:
            ValueError: Invalid URL or fetch interval
        """
        # Validate URL
        if not url_validator(feed_url):
            raise ValueError(f"Invalid URL: {feed_url}")

        # Validate fetch interval
        if not (15 <= fetch_interval_minutes <= 1440):
            raise ValueError("Fetch interval must be between 15 and 1440 minutes")

        rss_source = RSSSource(
            rss_name=rss_name,
            feed_url=feed_url,
            rss_areas=rss_areas or [],
            fetch_interval_minutes=fetch_interval_minutes,
            is_active=True
        )

        self.session.add(rss_source)
        await self.session.commit()
        await self.session.refresh(rss_source)

        logger.info(
            "rss_source_created",
            rss_id=rss_source.rss_id,
            rss_name=rss_name,
            feed_url=feed_url
        )

        return rss_source

    async def get_rss_source(self, rss_id: int) -> Optional[RSSSource]:
        """Get RSS source by ID"""
        return await self.session.get(RSSSource, rss_id)

    async def update_rss_source(
        self,
        rss_id: int,
        **updates
    ) -> RSSSource:
        """
        Update RSS source

        Args:
            rss_id: RSS source ID
            **updates: Fields to update

        Returns:
            Updated RSS source

        Raises:
            ValueError: Invalid update values
        """
        rss_source = await self.session.get(RSSSource, rss_id)
        if not rss_source:
            raise ValueError(f"RSS source {rss_id} not found")

        # Validate URL if updating
        if "feed_url" in updates:
            if not url_validator(updates["feed_url"]):
                raise ValueError(f"Invalid URL: {updates['feed_url']}")

        # Validate fetch interval if updating
        if "fetch_interval_minutes" in updates:
            interval = updates["fetch_interval_minutes"]
            if not (15 <= interval <= 1440):
                raise ValueError("Fetch interval must be between 15 and 1440 minutes")

        # Apply updates
        for key, value in updates.items():
            if hasattr(rss_source, key):
                setattr(rss_source, key, value)

        await self.session.commit()
        await self.session.refresh(rss_source)

        logger.info(
            "rss_source_updated",
            rss_id=rss_id,
            updates=list(updates.keys())
        )

        return rss_source

    async def delete_rss_source(self, rss_id: int) -> None:
        """
        Delete RSS source (soft delete)

        Sets is_active = False
        """
        rss_source = await self.session.get(RSSSource, rss_id)
        if not rss_source:
            raise ValueError(f"RSS source {rss_id} not found")

        rss_source.is_active = False
        await self.session.commit()

        logger.info("rss_source_deleted", rss_id=rss_id)

    async def list_rss_sources(
        self,
        page: int = 1,
        page_size: int = 20,
        is_active: Optional[bool] = None
    ) -> tuple[List[RSSSource], int]:
        """
        List RSS sources with pagination

        Args:
            page: Page number (1-indexed)
            page_size: Items per page
            is_active: Filter by active status

        Returns:
            (list of RSS sources, total count)
        """
        query = select(RSSSource)

        # Apply filters
        if is_active is not None:
            query = query.where(RSSSource.is_active == is_active)

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        result = await self.session.execute(count_query)
        total_count = result.scalar()

        # Paginate
        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size)

        result = await self.session.execute(query)
        rss_sources = list(result.scalars().all())

        return rss_sources, total_count

    async def trigger_fetch(self, rss_id: int) -> str:
        """
        Trigger manual RSS fetch

        Args:
            rss_id: RSS source ID

        Returns:
            Job ID for background task

        Raises:
            ValueError: RSS source not found or inactive
        """
        rss_source = await self.session.get(RSSSource, rss_id)
        if not rss_source:
            raise ValueError(f"RSS source {rss_id} not found")

        if not rss_source.is_active:
            raise ValueError(f"RSS source {rss_id} is inactive")

        # Queue background task
        job_id = f"manual_fetch_{rss_id}_{int(time.time())}"
        await execute_rss_fetch({"rss_id": rss_id, "job_id": job_id})

        logger.info("manual_fetch_triggered", rss_id=rss_id, job_id=job_id)

        return job_id
```

### 5.2 Caster Service

**File**: `backend/services/caster_service.py`

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Optional
import structlog
from fastapi import UploadFile

from backend.models import Caster
from backend.services.voice_file_service import VoiceFileService

logger = structlog.get_logger()

class CasterService:
    """
    Service for caster management

    Features:
    - CRUD operations with voice file upload
    - Personality traits management (JSON)
    - Role validation (host/guest)
    - Language code validation
    - Soft delete (is_active flag)
    """

    def __init__(
        self,
        session: AsyncSession,
        voice_service: Optional[VoiceFileService] = None
    ):
        self.session = session
        self.voice_service = voice_service or VoiceFileService()

    async def create_caster(
        self,
        caster_name: str,
        caster_bio: str,
        role: str,
        voice_file: UploadFile,
        language_code: str = "en",
        personality_traits: Optional[dict] = None,
        expertise_areas: Optional[List[str]] = None
    ) -> Caster:
        """
        Create caster with voice file upload

        Args:
            caster_name: Caster name
            caster_bio: Biography
            role: 'host' or 'guest'
            voice_file: Voice sample WAV file
            language_code: Language (ISO 639-1)
            personality_traits: Personality JSON
            expertise_areas: Areas of expertise

        Returns:
            Created caster

        Raises:
            ValueError: Invalid role, voice file, or language code
        """
        # Validate role
        if role not in ("host", "guest"):
            raise ValueError(f"Invalid role: {role}. Must be 'host' or 'guest'")

        # Validate and upload voice file
        voice_filename = await self.voice_service.upload_voice_file(
            voice_file,
            caster_name
        )

        # Validate language code (simple check)
        if len(language_code) != 2:
            raise ValueError(f"Invalid language code: {language_code}. Must be 2-letter ISO code")

        caster = Caster(
            caster_name=caster_name,
            caster_bio=caster_bio,
            role=role,
            voice_file=voice_filename,
            language_code=language_code,
            personality_traits=personality_traits,
            expertise_areas=expertise_areas or [],
            is_active=True
        )

        self.session.add(caster)
        await self.session.commit()
        await self.session.refresh(caster)

        logger.info(
            "caster_created",
            caster_id=caster.caster_id,
            caster_name=caster_name,
            role=role
        )

        return caster

    async def get_caster(self, caster_id: int) -> Optional[Caster]:
        """Get caster by ID"""
        return await self.session.get(Caster, caster_id)

    async def update_caster(
        self,
        caster_id: int,
        voice_file: Optional[UploadFile] = None,
        **updates
    ) -> Caster:
        """
        Update caster

        Args:
            caster_id: Caster ID
            voice_file: Optional new voice file
            **updates: Fields to update

        Returns:
            Updated caster

        Raises:
            ValueError: Invalid update values
        """
        caster = await self.session.get(Caster, caster_id)
        if not caster:
            raise ValueError(f"Caster {caster_id} not found")

        # Validate role if updating
        if "role" in updates:
            if updates["role"] not in ("host", "guest"):
                raise ValueError(f"Invalid role: {updates['role']}")

        # Update voice file if provided
        if voice_file:
            new_voice_filename = await self.voice_service.upload_voice_file(
                voice_file,
                caster.caster_name
            )
            updates["voice_file"] = new_voice_filename

        # Apply updates
        for key, value in updates.items():
            if hasattr(caster, key):
                setattr(caster, key, value)

        await self.session.commit()
        await self.session.refresh(caster)

        logger.info(
            "caster_updated",
            caster_id=caster_id,
            updates=list(updates.keys())
        )

        return caster

    async def delete_caster(self, caster_id: int) -> None:
        """
        Delete caster (soft delete)

        Sets is_active = False
        """
        caster = await self.session.get(Caster, caster_id)
        if not caster:
            raise ValueError(f"Caster {caster_id} not found")

        caster.is_active = False
        await self.session.commit()

        logger.info("caster_deleted", caster_id=caster_id)

    async def list_casters(
        self,
        page: int = 1,
        page_size: int = 20,
        role: Optional[str] = None,
        language_code: Optional[str] = None,
        is_active: Optional[bool] = None
    ) -> tuple[List[Caster], int]:
        """
        List casters with pagination and filtering

        Args:
            page: Page number (1-indexed)
            page_size: Items per page
            role: Filter by role ('host' or 'guest')
            language_code: Filter by language
            is_active: Filter by active status

        Returns:
            (list of casters, total count)
        """
        query = select(Caster)

        # Apply filters
        if role is not None:
            query = query.where(Caster.role == role)
        if language_code is not None:
            query = query.where(Caster.language_code == language_code)
        if is_active is not None:
            query = query.where(Caster.is_active == is_active)

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        result = await self.session.execute(count_query)
        total_count = result.scalar()

        # Paginate
        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size)

        result = await self.session.execute(query)
        casters = list(result.scalars().all())

        return casters, total_count
```

### 5.3 Voice File Service

**File**: `backend/services/voice_file_service.py`

```python
import os
from fastapi import UploadFile
import structlog

logger = structlog.get_logger()

class VoiceFileService:
    """
    Service for voice file upload and validation

    Features:
    - WAV file format validation
    - File size limit (10MB)
    - Secure filename generation
    - S3 upload
    """

    def __init__(
        self,
        max_file_size_mb: int = 10,
        voice_files_bucket: str = "podcast-voice-files"
    ):
        self.max_file_size_mb = max_file_size_mb
        self.voice_files_bucket = voice_files_bucket

    async def upload_voice_file(
        self,
        file: UploadFile,
        caster_name: str
    ) -> str:
        """
        Upload and validate voice file

        Args:
            file: Uploaded WAV file
            caster_name: Caster name for filename

        Returns:
            Stored filename in S3

        Raises:
            ValueError: Invalid file format or size
        """
        # Validate file format
        if not file.content_type == "audio/wav":
            raise ValueError("Voice file must be WAV format")

        # Read file content
        content = await file.read()
        file_size_mb = len(content) / (1024 * 1024)

        # Validate file size
        if file_size_mb > self.max_file_size_mb:
            raise ValueError(f"Voice file exceeds {self.max_file_size_mb}MB limit")

        # Generate secure filename
        sanitized_name = caster_name.replace(" ", "_").lower()
        timestamp = int(time.time())
        filename = f"voices/{sanitized_name}_{timestamp}.wav"

        # Upload to S3
        # Implementation: Use boto3 to upload to S3
        # s3_client.put_object(Bucket=self.voice_files_bucket, Key=filename, Body=content)

        logger.info(
            "voice_file_uploaded",
            filename=filename,
            size_mb=file_size_mb
        )

        return filename
```

---

## 6. API Design

### 6.1 RSS Source Endpoints

#### 6.1.1 Create RSS Source

```http
POST /api/v1/rss-sources
```

**Authentication**: Required (JWT)
**Authorization**: system_admin, podcast_owner

**Request**:
```json
{
  "rss_name": "TechCrunch",
  "feed_url": "https://techcrunch.com/feed/",
  "rss_areas": ["technology", "startups"],
  "fetch_interval_minutes": 60
}
```

**Response** (201 Created):
```json
{
  "rss_id": 1,
  "rss_name": "TechCrunch",
  "feed_url": "https://techcrunch.com/feed/",
  "rss_areas": ["technology", "startups"],
  "fetch_interval_minutes": 60,
  "is_active": true,
  "created_date": "2025-10-25T10:00:00Z",
  "last_fetched_date": null
}
```

#### 6.1.2 Get RSS Source

```http
GET /api/v1/rss-sources/{rss_id}
```

**Response** (200 OK):
```json
{
  "rss_id": 1,
  "rss_name": "TechCrunch",
  "feed_url": "https://techcrunch.com/feed/",
  "rss_areas": ["technology", "startups"],
  "fetch_interval_minutes": 60,
  "is_active": true,
  "created_date": "2025-10-25T10:00:00Z",
  "last_fetched_date": "2025-10-25T11:00:00Z"
}
```

#### 6.1.3 Update RSS Source

```http
PUT /api/v1/rss-sources/{rss_id}
```

**Request**:
```json
{
  "rss_name": "Updated Name",
  "fetch_interval_minutes": 120
}
```

**Response** (200 OK): Updated RSS source object

#### 6.1.4 Delete RSS Source

```http
DELETE /api/v1/rss-sources/{rss_id}
```

**Response** (204 No Content)

**Note**: Soft delete - sets `is_active = false`

#### 6.1.5 List RSS Sources

```http
GET /api/v1/rss-sources?page=1&page_size=20&is_active=true
```

**Query Parameters**:
- `page` (optional): Page number, default 1
- `page_size` (optional): Items per page, default 20, max 100
- `is_active` (optional): Filter by active status

**Response** (200 OK):
```json
{
  "items": [
    {
      "rss_id": 1,
      "rss_name": "TechCrunch",
      "feed_url": "https://techcrunch.com/feed/",
      "is_active": true
    }
  ],
  "total_count": 50,
  "page": 1,
  "page_size": 20,
  "total_pages": 3
}
```

#### 6.1.6 Trigger Manual Fetch

```http
POST /api/v1/rss-sources/{rss_id}/fetch
```

**Response** (202 Accepted):
```json
{
  "job_id": "manual_fetch_1_1729860000",
  "status": "queued"
}
```

### 6.2 Caster Endpoints

#### 6.2.1 Create Caster

```http
POST /api/v1/casters
```

**Authentication**: Required (JWT)
**Authorization**: system_admin, podcast_owner

**Request** (multipart/form-data):
```
caster_name: "John Doe"
caster_bio: "Technology journalist with 10 years experience"
role: "host"
language_code: "en"
expertise_areas: ["technology", "AI"]
personality_traits: {"humor": 8, "enthusiasm": 7, "technical_depth": 9}
voice_file: <binary WAV file>
```

**Response** (201 Created):
```json
{
  "caster_id": 1,
  "caster_name": "John Doe",
  "caster_bio": "Technology journalist with 10 years experience",
  "role": "host",
  "language_code": "en",
  "expertise_areas": ["technology", "AI"],
  "personality_traits": {
    "humor": 8,
    "enthusiasm": 7,
    "technical_depth": 9
  },
  "voice_file": "voices/john_doe_1729860000.wav",
  "is_active": true,
  "created_date": "2025-10-25T10:00:00Z"
}
```

#### 6.2.2 Get Caster

```http
GET /api/v1/casters/{caster_id}
```

**Response** (200 OK): Caster object

#### 6.2.3 Update Caster

```http
PUT /api/v1/casters/{caster_id}
```

**Request** (multipart/form-data - all fields optional):
```
caster_name: "Updated Name"
caster_bio: "Updated bio"
voice_file: <binary WAV file>  # Optional
```

**Response** (200 OK): Updated caster object

#### 6.2.4 Delete Caster

```http
DELETE /api/v1/casters/{caster_id}
```

**Response** (204 No Content)

**Note**: Soft delete - sets `is_active = false`

#### 6.2.5 List Casters

```http
GET /api/v1/casters?page=1&page_size=20&role=host&language_code=en&is_active=true
```

**Query Parameters**:
- `page` (optional): Page number, default 1
- `page_size` (optional): Items per page, default 20, max 100
- `role` (optional): Filter by role ('host' or 'guest')
- `language_code` (optional): Filter by language
- `is_active` (optional): Filter by active status

**Response** (200 OK):
```json
{
  "items": [
    {
      "caster_id": 1,
      "caster_name": "John Doe",
      "role": "host",
      "language_code": "en",
      "is_active": true
    }
  ],
  "total_count": 30,
  "page": 1,
  "page_size": 20,
  "total_pages": 2
}
```

---

## 7. Observability & Monitoring

### 7.1 Structured Logging

```python
# RSS Source Operations
logger.info(
    "rss_source_created",
    rss_id=1,
    rss_name="TechCrunch",
    feed_url="https://techcrunch.com/feed/"
)

logger.info(
    "manual_fetch_triggered",
    rss_id=1,
    job_id="manual_fetch_1_1729860000"
)

# Caster Operations
logger.info(
    "caster_created",
    caster_id=1,
    caster_name="John Doe",
    role="host"
)

logger.info(
    "voice_file_uploaded",
    filename="voices/john_doe_1729860000.wav",
    size_mb=2.5
)
```

### 7.2 Prometheus Metrics

```python
from prometheus_client import Counter, Histogram

# RSS Source Metrics
rss_source_operations_total = Counter(
    "rss_source_operations_total",
    "Total RSS source operations",
    ["operation", "status"]
)

manual_fetch_total = Counter(
    "manual_fetch_total",
    "Total manual RSS fetches triggered"
)

# Caster Metrics
caster_operations_total = Counter(
    "caster_operations_total",
    "Total caster operations",
    ["operation", "status"]
)

voice_file_upload_bytes = Histogram(
    "voice_file_upload_bytes",
    "Voice file upload sizes"
)
```

---

## 8. AI-First Development Practices

### 8.1 TDD Workflow

1. **Write tests FIRST**: API endpoint tests
2. **Run tests (RED)**: Tests fail
3. **Implement**: Service and endpoint code
4. **Run tests (GREEN)**: Tests pass
5. **Refactor**: Clean up code
6. **Commit**: Save working state

### 8.2 Quality Gates

**Stage 1-2 (Automated)**:
- Linting: ruff, black
- Type checking: mypy
- Tests: pytest with 80%+ coverage
- Security: bandit

**Stage 3 (AI Code Review)**:
- Input validation completeness
- URL validation security (SSRF prevention)
- File upload security

**Stage 4 (Human Approval - Low Risk)**:
- Admin utility endpoints
- Low risk profile

---

## 9. Dependencies

### 9.1 External Dependencies

**Required**:
- **DD-02**: Authentication (JWT) and RBAC
- **DD-01**: Database models (rss_sources, casters)
- **DD-04**: RSS fetching (for manual trigger)

### 9.2 Python Dependencies

```toml
[tool.poetry.dependencies]
python = "^3.11"
fastapi = "^0.104.0"
sqlalchemy = "^2.0.0"
validators = "^0.22.0"  # URL validation
boto3 = "^1.29.0"        # S3 voice file storage
```

### 9.3 Blocks

None - these are admin utility endpoints that don't block other features.

---

## 10. Risks and Mitigation

### 10.1 Technical Risks

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| SSRF via feed_url | High | Low | URL validation, whitelist schemes (http/https only) |
| Large voice file uploads | Medium | Medium | File size limit (10MB), format validation |
| Invalid personality traits JSON | Low | Medium | JSON schema validation |

### 10.2 Mitigation Strategies

**URL Security**:
- Validate URL format
- Whitelist http/https schemes only
- Prevent file://, ftp://, etc.
- Consider domain whitelist for RSS sources

**File Upload Security**:
- Validate WAV format (check headers)
- Limit file size to 10MB
- Sanitize filenames
- Virus scanning (optional)

**Input Validation**:
- Fetch interval: 15-1440 minutes
- Role: 'host' or 'guest' only
- Language code: 2-letter ISO codes
- Personality traits: JSON schema validation

---

## 11. Testing Strategy

### 11.1 Unit Tests (80%+ Coverage)

**Services to Test**:
- RSSSourceService: CRUD, validation, pagination
- CasterService: CRUD, voice upload, filtering
- VoiceFileService: Upload, validation

### 11.2 Integration Tests

**API Endpoints**:
- All RSS source endpoints (12 tests)
- All caster endpoints (14 tests)
- Authentication/authorization checks
- Pagination and filtering

### 11.3 Security Tests

**Input Validation**:
- Invalid URLs (SSRF prevention)
- Invalid fetch intervals
- Invalid roles
- Invalid file formats

---

## 12. Migration and Rollout

### 12.1 Deployment

**Single Phase Deployment**:
- Deploy all endpoints together
- Low risk (admin utility APIs)
- Enable for system_admin and podcast_owner roles

### 12.2 Rollout Strategy

**Immediate Availability**:
- No gradual rollout needed
- Admin endpoints available immediately
- Feature flag: `enable_management_apis = true`

---

## 13. Future Enhancements

### 13.1 Phase 2 Features

**Bulk Operations**:
- Bulk RSS source import from CSV
- Bulk caster creation

**Analytics**:
- RSS source health monitoring
- Caster usage statistics (episodes)
- Voice sample quality scoring

**Advanced UI**:
- Personality trait visual editor
- Voice sample preview/playback
- RSS source health dashboard

---

## 14. Success Metrics

### 14.1 Functional Metrics

| Metric | Target | Measurement |
|--------|--------|-------------|
| API endpoint success rate | >99% | `operations_total{status='success'} / operations_total` |
| Voice file upload success rate | >95% | `voice_upload_total{status='success'} / voice_upload_total` |

### 14.2 Performance Metrics

| Metric | Target | Measurement |
|--------|--------|-------------|
| List operations latency | <500ms | `histogram_quantile(0.95, api_latency_seconds{operation='list'})` |
| Create operations latency | <200ms | `histogram_quantile(0.95, api_latency_seconds{operation='create'})` |
| Voice upload latency | <5s | `histogram_quantile(0.95, voice_upload_duration_seconds)` |

---

## 15. Security Considerations

### 15.1 Authentication & Authorization

**Required**:
- JWT authentication for all endpoints
- RBAC: system_admin and podcast_owner only
- Viewer role: forbidden (403)

### 15.2 Input Validation

**URL Security**:
- Validate URL format
- Whitelist http/https schemes
- Prevent SSRF attacks

**File Upload Security**:
- Validate WAV format
- Limit file size (10MB)
- Sanitize filenames
- Store in S3 with private access

### 15.3 Data Security

**Soft Delete**:
- Preserve historical data
- Use is_active flag
- No hard deletes

---

## 16. Documentation

### 16.1 API Documentation

**OpenAPI Specification**:
- All endpoints documented
- Request/response schemas
- Error codes and examples

### 16.2 User Documentation

**Admin Guide**:
- Creating RSS sources
- Managing casters
- Uploading voice files
- Triggering manual fetches

---

**Document Status**: COMPLETE
**Implementation Ready**: YES
**Review Required**: AI Code Review (Stage 3), Human Approval (Stage 4 - Low Risk)
**Estimated Implementation Time**: 16 hours (see DD-09 Implementation Prompt)
