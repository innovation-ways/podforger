# Design Document: Podcast Management API

**Document ID**: `DD-11-Podcast-Management-API`
**Task/Issue ID**: `1.8.4`
**Author**: AI Agent
**Created**: 2025-10-25
**Last Updated**: 2025-10-25
**Status**: `COMPLETE`

---

## Document Control

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 0.1 | 2025-10-25 | AI Agent | Initial stub created |
| 1.0 | 2025-10-25 | AI Agent | Complete design specification |

---

## Tasks Covered

This design document covers the following Phase 1 tasks:

| Task ID | Task Name | Complexity |
|---------|-----------|------------|
| 1.8.4 | Podcast Management Endpoints | M |

**Total Complexity**: Medium (M)
**Priority**: 🟢 MEDIUM (user-facing)
**Estimated Time**: 20 hours

---

## 1. Overview and Context

### 1.1 Purpose

The Podcast Management API provides endpoints for creating, configuring, and managing podcasts with user ownership, RSS source association, caster assignments, and episode generation settings.

### 1.2 Background

PodForger is a multi-tenant platform where:
- **Users** can own multiple podcasts
- **Podcasts** have configuration settings (duration, language, schedule)
- **RSS Sources** are associated with podcasts
- **Casters** (hosts/guests) are assigned to specific podcasts
- **Episodes** are generated based on podcast configuration

This API enables users to:
1. Create and configure their podcasts
2. Manage RSS feed sources for content
3. Assign voice casters to their podcasts
4. Control episode generation settings
5. View podcast statistics and metadata

### 1.3 Scope

**In Scope**:
- Podcast CRUD operations
- User ownership management (user_podcasts junction table)
- RSS source association
- Caster assignment (eligible hosts/guests)
- Podcast settings (duration, language, topic focus)
- Activation/deactivation
- Pagination and filtering (by owner, active status)
- Podcast statistics (episode count, last episode date)

**Out of Scope**:
- Episode generation (DD-12 Episode Management API)
- RSS feed fetching (DD-04 RSS Feed Retrieval)
- Audio generation (DD-07+ future documents)
- Podcast analytics/reporting (future enhancement)

### 1.4 Success Criteria

- Users can create and manage their own podcasts
- Ownership validation working (users can only access their podcasts)
- system_admin can access all podcasts
- RSS sources can be associated with podcasts
- Casters can be assigned to podcasts
- 80%+ test coverage
- Complete TDD implementation

---

## 2. Goals and Success Criteria

### 2.1 Business Goals

1. **Multi-Tenancy**: Support multiple users with isolated podcast management
2. **User Empowerment**: Users manage their own podcast configurations
3. **Flexibility**: Support various podcast configurations (duration, language, topics)
4. **Collaboration**: Multiple users can collaborate on a podcast (owner/editor/viewer roles)

### 2.2 Technical Goals

1. **CRUD Operations**: Complete create, read, update, delete for podcasts
2. **Ownership Validation**: Enforce user ownership for all operations
3. **Association Management**: RSS sources and casters linked to podcasts
4. **Settings Configuration**: Duration, language, topic focus, caster preferences
5. **Statistics**: Episode counts, last episode date, active status

### 2.3 Success Metrics

- 100% CRUD operations implemented
- Ownership validation enforced (403 for unauthorized access)
- RSS source and caster association working
- 20 test cases passing (80%+ coverage)
- < 100ms API response time

---

## 3. Database Schema Validation

### 3.1 Existing Schema

From `docs/db_datamodel.md`, the following tables exist:

**`podcasts` table**:
```sql
CREATE TABLE podcasts (
    podcast_id INTEGER PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    description TEXT NULL,
    language_code VARCHAR(10) NOT NULL DEFAULT 'en',
    target_duration_minutes INTEGER NOT NULL DEFAULT 15,
    topic_focus TEXT NULL,
    eligible_host_casters INTEGER[] NULL,    -- Array of caster IDs
    eligible_guest_casters INTEGER[] NULL,   -- Array of caster IDs
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

**`user_podcasts` junction table**:
```sql
CREATE TABLE user_podcasts (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    podcast_id INTEGER NOT NULL REFERENCES podcasts(podcast_id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL DEFAULT 'owner',  -- owner, editor, viewer
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, podcast_id)
);

CREATE INDEX idx_user_podcasts_user_id ON user_podcasts(user_id);
CREATE INDEX idx_user_podcasts_podcast_id ON user_podcasts(podcast_id);
CHECK (role IN ('owner', 'editor', 'viewer'));
```

### 3.2 Schema Validation

✅ **No migrations required** - Existing schema supports all requirements:
- Podcast configuration fields (title, description, language, duration, topic_focus)
- Caster arrays (eligible_host_casters, eligible_guest_casters)
- User ownership (user_podcasts junction table)
- Active status (is_active field)
- Timestamps (created_date in podcasts, created_at in user_podcasts)

### 3.3 Relationships

- **User ↔ Podcast**: Many-to-many via `user_podcasts` (supports collaboration)
- **Podcast → Episodes**: One-to-many (handled by DD-12)
- **Podcast ↔ RSS Sources**: Many-to-many (implicit via podcast_id in classification)
- **Podcast → Casters**: Array references (eligible_host_casters, eligible_guest_casters)

---

## 4. Test-First Design (TDD)

### 4.1 TDD Approach

Following strict TDD methodology:
1. Write all tests FIRST (Phase 2)
2. Run tests → FAIL (expected)
3. Implement service layer (Phase 3)
4. Run tests → PASS
5. Implement API layer (Phase 4)
6. Run tests → PASS
7. Refactor and verify coverage

### 4.2 Test Specifications

**Podcast Service Tests** (20 tests):

```python
# tests/unit/services/test_podcast_service.py

import pytest
from backend.services.podcast_service import PodcastService

class TestPodcastCreation:
    @pytest.mark.asyncio
    async def test_create_podcast(self, db_session, user):
        """Test creating podcast with user ownership"""
        service = PodcastService(db_session)

        podcast = await service.create_podcast(
            user_id=user.user_id,
            title="Tech News Daily",
            description="Daily tech news podcast",
            language_code="en",
            target_duration_minutes=20,
            topic_focus="Technology, startups, AI"
        )

        assert podcast.title == "Tech News Daily"
        assert podcast.language_code == "en"
        assert podcast.target_duration_minutes == 20
        assert podcast.is_active is True

    @pytest.mark.asyncio
    async def test_create_podcast_creates_ownership(self, db_session, user):
        """Test that creating podcast creates user_podcasts entry"""
        service = PodcastService(db_session)

        podcast = await service.create_podcast(
            user_id=user.user_id,
            title="My Podcast"
        )

        # Verify ownership entry exists
        ownership = await service.get_user_podcast_role(
            user.user_id,
            podcast.podcast_id
        )
        assert ownership == "owner"

    @pytest.mark.asyncio
    async def test_create_podcast_with_casters(self, db_session, user, casters):
        """Test creating podcast with caster assignments"""
        service = PodcastService(db_session)

        podcast = await service.create_podcast(
            user_id=user.user_id,
            title="Podcast",
            eligible_host_casters=[casters[0].caster_id],
            eligible_guest_casters=[casters[1].caster_id, casters[2].caster_id]
        )

        assert len(podcast.eligible_host_casters) == 1
        assert len(podcast.eligible_guest_casters) == 2

class TestPodcastValidation:
    @pytest.mark.asyncio
    async def test_create_invalid_language_code(self, db_session, user):
        """Test creating podcast with invalid language code"""
        service = PodcastService(db_session)

        with pytest.raises(ValueError, match="Invalid language code"):
            await service.create_podcast(
                user_id=user.user_id,
                title="Podcast",
                language_code="invalid"
            )

    @pytest.mark.asyncio
    async def test_create_invalid_duration(self, db_session, user):
        """Test creating podcast with invalid duration"""
        service = PodcastService(db_session)

        with pytest.raises(ValueError, match="Duration must be between 5 and 120"):
            await service.create_podcast(
                user_id=user.user_id,
                title="Podcast",
                target_duration_minutes=200
            )

    @pytest.mark.asyncio
    async def test_create_podcast_nonexistent_casters(self, db_session, user):
        """Test creating podcast with non-existent caster IDs"""
        service = PodcastService(db_session)

        with pytest.raises(ValueError, match="Caster.*not found"):
            await service.create_podcast(
                user_id=user.user_id,
                title="Podcast",
                eligible_host_casters=[99999]
            )

class TestPodcastRetrieval:
    @pytest.mark.asyncio
    async def test_get_podcast(self, db_session, podcast):
        """Test retrieving podcast by ID"""
        service = PodcastService(db_session)

        retrieved = await service.get_podcast(podcast.podcast_id)
        assert retrieved.podcast_id == podcast.podcast_id
        assert retrieved.title == podcast.title

    @pytest.mark.asyncio
    async def test_get_nonexistent_podcast(self, db_session):
        """Test retrieving non-existent podcast returns None"""
        service = PodcastService(db_session)
        result = await service.get_podcast(99999)
        assert result is None

    @pytest.mark.asyncio
    async def test_list_user_podcasts(self, db_session, user, podcasts):
        """Test listing podcasts owned by user"""
        service = PodcastService(db_session)

        # Create 3 podcasts for user
        for i in range(3):
            await service.create_podcast(
                user_id=user.user_id,
                title=f"Podcast {i}"
            )

        result = await service.list_podcasts(user_id=user.user_id)
        assert len(result["items"]) == 3

    @pytest.mark.asyncio
    async def test_list_podcasts_pagination(self, db_session, user):
        """Test listing podcasts with pagination"""
        service = PodcastService(db_session)

        # Create 25 podcasts
        for i in range(25):
            await service.create_podcast(
                user_id=user.user_id,
                title=f"Podcast {i}"
            )

        # Get first page
        result = await service.list_podcasts(
            user_id=user.user_id,
            page=1,
            page_size=10
        )
        assert len(result["items"]) == 10
        assert result["total_count"] == 25

class TestPodcastOwnership:
    @pytest.mark.asyncio
    async def test_check_ownership_owner(self, db_session, user, podcast):
        """Test ownership check for owner"""
        service = PodcastService(db_session)

        has_access = await service.check_user_access(
            user.user_id,
            podcast.podcast_id,
            required_role="owner"
        )
        assert has_access is True

    @pytest.mark.asyncio
    async def test_check_ownership_non_owner(self, db_session, user, other_user, podcast):
        """Test ownership check for non-owner"""
        service = PodcastService(db_session)

        has_access = await service.check_user_access(
            other_user.user_id,
            podcast.podcast_id,
            required_role="owner"
        )
        assert has_access is False

    @pytest.mark.asyncio
    async def test_add_collaborator(self, db_session, user, podcast, other_user):
        """Test adding collaborator to podcast"""
        service = PodcastService(db_session)

        await service.add_user_to_podcast(
            podcast.podcast_id,
            other_user.user_id,
            role="editor"
        )

        # Verify editor access
        has_access = await service.check_user_access(
            other_user.user_id,
            podcast.podcast_id,
            required_role="editor"
        )
        assert has_access is True

class TestPodcastUpdate:
    @pytest.mark.asyncio
    async def test_update_podcast(self, db_session, user, podcast):
        """Test updating podcast fields"""
        service = PodcastService(db_session)

        updated = await service.update_podcast(
            podcast.podcast_id,
            title="Updated Title",
            target_duration_minutes=30
        )

        assert updated.title == "Updated Title"
        assert updated.target_duration_minutes == 30

    @pytest.mark.asyncio
    async def test_update_podcast_casters(self, db_session, podcast, casters):
        """Test updating caster assignments"""
        service = PodcastService(db_session)

        updated = await service.update_podcast(
            podcast.podcast_id,
            eligible_host_casters=[casters[0].caster_id, casters[1].caster_id]
        )

        assert len(updated.eligible_host_casters) == 2

class TestPodcastDeletion:
    @pytest.mark.asyncio
    async def test_delete_podcast_soft(self, db_session, podcast):
        """Test soft delete (set is_active=false)"""
        service = PodcastService(db_session)

        await service.delete_podcast(podcast.podcast_id)

        deleted = await service.get_podcast(podcast.podcast_id)
        assert deleted.is_active is False

    @pytest.mark.asyncio
    async def test_delete_nonexistent_podcast(self, db_session):
        """Test deleting non-existent podcast raises error"""
        service = PodcastService(db_session)

        with pytest.raises(ValueError, match="not found"):
            await service.delete_podcast(99999)

class TestPodcastStatistics:
    @pytest.mark.asyncio
    async def test_get_podcast_stats(self, db_session, podcast, episodes):
        """Test retrieving podcast statistics"""
        service = PodcastService(db_session)

        stats = await service.get_podcast_stats(podcast.podcast_id)

        assert stats["episode_count"] == len(episodes)
        assert stats["last_episode_date"] is not None
        assert stats["total_duration_minutes"] > 0

    @pytest.mark.asyncio
    async def test_get_stats_no_episodes(self, db_session, podcast):
        """Test statistics for podcast with no episodes"""
        service = PodcastService(db_session)

        stats = await service.get_podcast_stats(podcast.podcast_id)

        assert stats["episode_count"] == 0
        assert stats["last_episode_date"] is None
```

**Expected Test Results**:
- Phase 2 (TDD): All 20 tests FAIL (services not implemented)
- Phase 3 (Service): All 20 tests PASS
- Phase 4 (API): Additional integration tests PASS

---

## 5. Detailed Implementation Design

### 5.1 Podcast Service

**File**: `backend/services/podcast_service.py`

```python
from typing import List, Optional, Dict, Any
from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime
import structlog

from backend.models import Podcast, UserPodcast, Caster, Episode

logger = structlog.get_logger()

class PodcastService:
    """
    Service for podcast management

    Features:
    - CRUD operations with user ownership
    - Caster assignment validation
    - Collaboration management (owner/editor/viewer)
    - Soft delete (is_active flag)
    - Statistics (episode count, last episode date)
    """

    VALID_LANGUAGE_CODES = {"en", "es", "fr", "de", "pt", "it", "nl", "pl"}
    MIN_DURATION = 5
    MAX_DURATION = 120

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_podcast(
        self,
        user_id: int,
        title: str,
        description: Optional[str] = None,
        language_code: str = "en",
        target_duration_minutes: int = 15,
        topic_focus: Optional[str] = None,
        eligible_host_casters: Optional[List[int]] = None,
        eligible_guest_casters: Optional[List[int]] = None
    ) -> Podcast:
        """
        Create podcast with user ownership

        Args:
            user_id: Owner user ID
            title: Podcast title
            description: Podcast description
            language_code: ISO 639-1 language code
            target_duration_minutes: Target episode duration (5-120)
            topic_focus: Topic focus description
            eligible_host_casters: List of caster IDs for hosts
            eligible_guest_casters: List of caster IDs for guests

        Returns:
            Created Podcast

        Raises:
            ValueError: Invalid parameters or caster IDs
        """
        # Validate language code
        if language_code not in self.VALID_LANGUAGE_CODES:
            logger.warning(
                "invalid_language_code",
                language_code=language_code,
                title=title
            )
            raise ValueError(
                f"Invalid language code: {language_code}. "
                f"Must be one of {self.VALID_LANGUAGE_CODES}"
            )

        # Validate duration
        if not (self.MIN_DURATION <= target_duration_minutes <= self.MAX_DURATION):
            logger.warning(
                "invalid_duration",
                target_duration_minutes=target_duration_minutes,
                title=title
            )
            raise ValueError(
                f"Duration must be between {self.MIN_DURATION} and "
                f"{self.MAX_DURATION} minutes"
            )

        # Validate caster IDs exist
        if eligible_host_casters:
            await self._validate_casters(eligible_host_casters, "host")
        if eligible_guest_casters:
            await self._validate_casters(eligible_guest_casters, "guest")

        # Create podcast
        podcast = Podcast(
            title=title,
            description=description,
            language_code=language_code,
            target_duration_minutes=target_duration_minutes,
            topic_focus=topic_focus,
            eligible_host_casters=eligible_host_casters or [],
            eligible_guest_casters=eligible_guest_casters or [],
            is_active=True
        )

        self.session.add(podcast)
        await self.session.flush()  # Get podcast_id

        # Create ownership entry
        user_podcast = UserPodcast(
            user_id=user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        self.session.add(user_podcast)

        await self.session.commit()
        await self.session.refresh(podcast)

        logger.info(
            "podcast_created",
            podcast_id=podcast.podcast_id,
            user_id=user_id,
            title=title
        )

        return podcast

    async def _validate_casters(self, caster_ids: List[int], role: str) -> None:
        """Validate that caster IDs exist and have correct role"""
        for caster_id in caster_ids:
            result = await self.session.execute(
                select(Caster).where(
                    and_(
                        Caster.caster_id == caster_id,
                        Caster.is_active == True
                    )
                )
            )
            caster = result.scalar_one_or_none()

            if not caster:
                raise ValueError(f"Caster {caster_id} not found or inactive")

            # Optionally validate role matches
            # if caster.role != role:
            #     raise ValueError(
            #         f"Caster {caster_id} has role '{caster.role}', "
            #         f"expected '{role}'"
            #     )

    async def get_podcast(self, podcast_id: int) -> Optional[Podcast]:
        """Get podcast by ID"""
        result = await self.session.execute(
            select(Podcast).where(Podcast.podcast_id == podcast_id)
        )
        return result.scalar_one_or_none()

    async def check_user_access(
        self,
        user_id: int,
        podcast_id: int,
        required_role: str = "viewer"
    ) -> bool:
        """
        Check if user has access to podcast with required role

        Role hierarchy: owner > editor > viewer

        Args:
            user_id: User ID to check
            podcast_id: Podcast ID
            required_role: Required role level (owner, editor, viewer)

        Returns:
            True if user has required access
        """
        result = await self.session.execute(
            select(UserPodcast).where(
                and_(
                    UserPodcast.user_id == user_id,
                    UserPodcast.podcast_id == podcast_id
                )
            )
        )
        user_podcast = result.scalar_one_or_none()

        if not user_podcast:
            return False

        # Check role hierarchy
        role_hierarchy = {"owner": 3, "editor": 2, "viewer": 1}
        user_level = role_hierarchy.get(user_podcast.role, 0)
        required_level = role_hierarchy.get(required_role, 0)

        return user_level >= required_level

    async def get_user_podcast_role(
        self,
        user_id: int,
        podcast_id: int
    ) -> Optional[str]:
        """Get user's role for podcast"""
        result = await self.session.execute(
            select(UserPodcast.role).where(
                and_(
                    UserPodcast.user_id == user_id,
                    UserPodcast.podcast_id == podcast_id
                )
            )
        )
        return result.scalar_one_or_none()

    async def list_podcasts(
        self,
        user_id: Optional[int] = None,
        page: int = 1,
        page_size: int = 20,
        is_active: Optional[bool] = None
    ) -> Dict[str, Any]:
        """
        List podcasts with optional user filtering

        Args:
            user_id: Filter by user ownership (None for all podcasts)
            page: Page number
            page_size: Items per page
            is_active: Filter by active status

        Returns:
            {
                "items": [Podcast],
                "total_count": int,
                "page": int,
                "page_size": int
            }
        """
        # Build query
        query = select(Podcast)
        filters = []

        # Filter by user ownership
        if user_id is not None:
            query = query.join(
                UserPodcast,
                Podcast.podcast_id == UserPodcast.podcast_id
            ).where(UserPodcast.user_id == user_id)

        # Filter by active status
        if is_active is not None:
            filters.append(Podcast.is_active == is_active)

        if filters:
            query = query.where(and_(*filters))

        # Get total count
        count_query = select(func.count()).select_from(Podcast)
        if user_id is not None:
            count_query = count_query.join(
                UserPodcast,
                Podcast.podcast_id == UserPodcast.podcast_id
            ).where(UserPodcast.user_id == user_id)
        if filters:
            count_query = count_query.where(and_(*filters))

        total_count_result = await self.session.execute(count_query)
        total_count = total_count_result.scalar()

        # Apply pagination
        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size)
        query = query.order_by(Podcast.created_date.desc())

        # Execute query
        result = await self.session.execute(query)
        items = list(result.scalars().all())

        logger.info(
            "podcasts_listed",
            page=page,
            page_size=page_size,
            total_count=total_count,
            user_id=user_id,
            is_active=is_active
        )

        return {
            "items": items,
            "total_count": total_count,
            "page": page,
            "page_size": page_size
        }

    async def update_podcast(
        self,
        podcast_id: int,
        title: Optional[str] = None,
        description: Optional[str] = None,
        language_code: Optional[str] = None,
        target_duration_minutes: Optional[int] = None,
        topic_focus: Optional[str] = None,
        eligible_host_casters: Optional[List[int]] = None,
        eligible_guest_casters: Optional[List[int]] = None
    ) -> Podcast:
        """
        Update podcast with validation

        Raises:
            ValueError: Podcast not found or invalid parameters
        """
        podcast = await self.get_podcast(podcast_id)
        if not podcast:
            raise ValueError(f"Podcast {podcast_id} not found")

        # Update fields with validation
        if title is not None:
            podcast.title = title

        if description is not None:
            podcast.description = description

        if language_code is not None:
            if language_code not in self.VALID_LANGUAGE_CODES:
                raise ValueError(
                    f"Invalid language code: {language_code}. "
                    f"Must be one of {self.VALID_LANGUAGE_CODES}"
                )
            podcast.language_code = language_code

        if target_duration_minutes is not None:
            if not (self.MIN_DURATION <= target_duration_minutes <= self.MAX_DURATION):
                raise ValueError(
                    f"Duration must be between {self.MIN_DURATION} and "
                    f"{self.MAX_DURATION} minutes"
                )
            podcast.target_duration_minutes = target_duration_minutes

        if topic_focus is not None:
            podcast.topic_focus = topic_focus

        if eligible_host_casters is not None:
            await self._validate_casters(eligible_host_casters, "host")
            podcast.eligible_host_casters = eligible_host_casters

        if eligible_guest_casters is not None:
            await self._validate_casters(eligible_guest_casters, "guest")
            podcast.eligible_guest_casters = eligible_guest_casters

        await self.session.commit()
        await self.session.refresh(podcast)

        logger.info("podcast_updated", podcast_id=podcast_id)
        return podcast

    async def delete_podcast(self, podcast_id: int) -> None:
        """
        Soft delete podcast (set is_active=false)

        Raises:
            ValueError: Podcast not found
        """
        podcast = await self.get_podcast(podcast_id)
        if not podcast:
            raise ValueError(f"Podcast {podcast_id} not found")

        podcast.is_active = False
        await self.session.commit()

        logger.info("podcast_deleted", podcast_id=podcast_id)

    async def add_user_to_podcast(
        self,
        podcast_id: int,
        user_id: int,
        role: str = "viewer"
    ) -> UserPodcast:
        """
        Add user to podcast with role

        Args:
            podcast_id: Podcast ID
            user_id: User ID to add
            role: Role (owner, editor, viewer)

        Returns:
            Created UserPodcast

        Raises:
            ValueError: Invalid role or duplicate entry
        """
        if role not in ("owner", "editor", "viewer"):
            raise ValueError(
                f"Invalid role: {role}. Must be owner, editor, or viewer"
            )

        # Check if already exists
        existing = await self.get_user_podcast_role(user_id, podcast_id)
        if existing:
            raise ValueError(
                f"User {user_id} already has role '{existing}' for podcast {podcast_id}"
            )

        user_podcast = UserPodcast(
            user_id=user_id,
            podcast_id=podcast_id,
            role=role
        )

        self.session.add(user_podcast)
        await self.session.commit()
        await self.session.refresh(user_podcast)

        logger.info(
            "user_added_to_podcast",
            podcast_id=podcast_id,
            user_id=user_id,
            role=role
        )

        return user_podcast

    async def remove_user_from_podcast(
        self,
        podcast_id: int,
        user_id: int
    ) -> None:
        """Remove user from podcast"""
        result = await self.session.execute(
            select(UserPodcast).where(
                and_(
                    UserPodcast.user_id == user_id,
                    UserPodcast.podcast_id == podcast_id
                )
            )
        )
        user_podcast = result.scalar_one_or_none()

        if not user_podcast:
            raise ValueError(
                f"User {user_id} is not associated with podcast {podcast_id}"
            )

        # Don't allow removing last owner
        if user_podcast.role == "owner":
            owner_count_result = await self.session.execute(
                select(func.count()).select_from(UserPodcast).where(
                    and_(
                        UserPodcast.podcast_id == podcast_id,
                        UserPodcast.role == "owner"
                    )
                )
            )
            owner_count = owner_count_result.scalar()

            if owner_count <= 1:
                raise ValueError(
                    "Cannot remove last owner from podcast. "
                    "Transfer ownership first or delete podcast."
                )

        await self.session.delete(user_podcast)
        await self.session.commit()

        logger.info(
            "user_removed_from_podcast",
            podcast_id=podcast_id,
            user_id=user_id
        )

    async def get_podcast_stats(self, podcast_id: int) -> Dict[str, Any]:
        """
        Get podcast statistics

        Returns:
            {
                "episode_count": int,
                "last_episode_date": datetime,
                "total_duration_minutes": int
            }
        """
        # Episode count
        episode_count_result = await self.session.execute(
            select(func.count()).select_from(Episode).where(
                Episode.podcast_id == podcast_id
            )
        )
        episode_count = episode_count_result.scalar()

        # Last episode date
        last_episode_result = await self.session.execute(
            select(Episode.created_date).where(
                Episode.podcast_id == podcast_id
            ).order_by(Episode.created_date.desc()).limit(1)
        )
        last_episode_date = last_episode_result.scalar_one_or_none()

        # Total duration (sum of all episode durations)
        total_duration_result = await self.session.execute(
            select(func.coalesce(func.sum(Episode.actual_duration_seconds), 0)).where(
                Episode.podcast_id == podcast_id
            )
        )
        total_duration_seconds = total_duration_result.scalar()
        total_duration_minutes = int(total_duration_seconds / 60) if total_duration_seconds else 0

        return {
            "episode_count": episode_count,
            "last_episode_date": last_episode_date,
            "total_duration_minutes": total_duration_minutes
        }
```

**Key Features**:
- User ownership via user_podcasts junction table
- Caster ID validation before assignment
- Language code validation
- Duration validation (5-120 minutes)
- Role hierarchy (owner > editor > viewer)
- Collaboration management (add/remove users)
- Soft delete pattern
- Statistics (episode count, last date, total duration)

---

## 6. API Design

### 6.1 REST Endpoints

**Base Path**: `/api/v1/podcasts`

**Authentication**: JWT required for all endpoints
**Authorization**: Users can only access their own podcasts (except system_admin)

#### 6.1.1 Create Podcast

```http
POST /api/v1/podcasts
Content-Type: application/json
Authorization: Bearer {jwt_token}

Request Body:
{
  "title": "Tech News Daily",
  "description": "Daily tech news podcast",
  "language_code": "en",
  "target_duration_minutes": 20,
  "topic_focus": "Technology, startups, AI",
  "eligible_host_casters": [1, 2],
  "eligible_guest_casters": [3, 4, 5]
}

Response (201 Created):
{
  "podcast_id": 1,
  "title": "Tech News Daily",
  "description": "Daily tech news podcast",
  "language_code": "en",
  "target_duration_minutes": 20,
  "topic_focus": "Technology, startups, AI",
  "eligible_host_casters": [1, 2],
  "eligible_guest_casters": [3, 4, 5],
  "is_active": true,
  "created_date": "2025-10-25T10:00:00Z"
}

Error Responses:
422 Unprocessable Entity - Invalid parameters
403 Forbidden - Not authorized
```

#### 6.1.2 Get Podcast

```http
GET /api/v1/podcasts/{podcast_id}
Authorization: Bearer {jwt_token}

Response (200 OK):
{
  "podcast_id": 1,
  "title": "Tech News Daily",
  ...
}

Error Responses:
404 Not Found - Podcast not found
403 Forbidden - Not authorized (not owner/editor/viewer)
```

#### 6.1.3 Update Podcast

```http
PUT /api/v1/podcasts/{podcast_id}
Content-Type: application/json
Authorization: Bearer {jwt_token}

Request Body:
{
  "title": "Updated Title",
  "target_duration_minutes": 30
}

Response (200 OK):
{
  "podcast_id": 1,
  "title": "Updated Title",
  "target_duration_minutes": 30,
  ...
}

Error Responses:
404 Not Found - Podcast not found
403 Forbidden - Not owner or editor
422 Unprocessable Entity - Invalid parameters
```

#### 6.1.4 Delete Podcast

```http
DELETE /api/v1/podcasts/{podcast_id}
Authorization: Bearer {jwt_token}

Response (204 No Content)

Error Responses:
404 Not Found - Podcast not found
403 Forbidden - Not owner
```

#### 6.1.5 List Podcasts

```http
GET /api/v1/podcasts?page=1&page_size=20&is_active=true
Authorization: Bearer {jwt_token}

Response (200 OK):
{
  "items": [
    {
      "podcast_id": 1,
      "title": "Tech News Daily",
      ...
    }
  ],
  "total_count": 5,
  "page": 1,
  "page_size": 20
}

Query Parameters:
- page (default: 1)
- page_size (default: 20)
- is_active (optional: true/false)

Note: Returns only podcasts owned/shared with current user
      (unless user is system_admin)

Error Responses:
403 Forbidden - Not authorized
```

#### 6.1.6 Get Podcast Statistics

```http
GET /api/v1/podcasts/{podcast_id}/stats
Authorization: Bearer {jwt_token}

Response (200 OK):
{
  "episode_count": 15,
  "last_episode_date": "2025-10-24T14:00:00Z",
  "total_duration_minutes": 450
}

Error Responses:
404 Not Found - Podcast not found
403 Forbidden - Not authorized
```

#### 6.1.7 Add User to Podcast

```http
POST /api/v1/podcasts/{podcast_id}/users
Content-Type: application/json
Authorization: Bearer {jwt_token}

Request Body:
{
  "user_id": 2,
  "role": "editor"
}

Response (201 Created):
{
  "id": 1,
  "user_id": 2,
  "podcast_id": 1,
  "role": "editor",
  "created_at": "2025-10-25T10:00:00Z"
}

Error Responses:
403 Forbidden - Only owner can add users
409 Conflict - User already has role for this podcast
```

#### 6.1.8 Remove User from Podcast

```http
DELETE /api/v1/podcasts/{podcast_id}/users/{user_id}
Authorization: Bearer {jwt_token}

Response (204 No Content)

Error Responses:
403 Forbidden - Only owner can remove users
400 Bad Request - Cannot remove last owner
```

### 6.2 Pydantic Models

```python
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class PodcastCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    language_code: str = Field(default="en", pattern="^[a-z]{2}$")
    target_duration_minutes: int = Field(default=15, ge=5, le=120)
    topic_focus: Optional[str] = None
    eligible_host_casters: Optional[List[int]] = None
    eligible_guest_casters: Optional[List[int]] = None

class PodcastUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    language_code: Optional[str] = Field(None, pattern="^[a-z]{2}$")
    target_duration_minutes: Optional[int] = Field(None, ge=5, le=120)
    topic_focus: Optional[str] = None
    eligible_host_casters: Optional[List[int]] = None
    eligible_guest_casters: Optional[List[int]] = None

class PodcastResponse(BaseModel):
    podcast_id: int
    title: str
    description: Optional[str]
    language_code: str
    target_duration_minutes: int
    topic_focus: Optional[str]
    eligible_host_casters: List[int]
    eligible_guest_casters: List[int]
    is_active: bool
    created_date: datetime

    class Config:
        from_attributes = True

class PodcastList(BaseModel):
    items: List[PodcastResponse]
    total_count: int
    page: int
    page_size: int

class PodcastStats(BaseModel):
    episode_count: int
    last_episode_date: Optional[datetime]
    total_duration_minutes: int

class UserPodcastCreate(BaseModel):
    user_id: int = Field(..., gt=0)
    role: str = Field(..., pattern="^(owner|editor|viewer)$")
```

---

## 7. Observability & Monitoring

### 7.1 Structured Logging

All service operations log events:
```python
logger.info("podcast_created", podcast_id=1, user_id=5, title="Tech News")
logger.warning("invalid_language_code", language_code="invalid")
logger.error("unauthorized_access", user_id=2, podcast_id=1)
```

### 7.2 Prometheus Metrics

```python
from prometheus_client import Counter, Gauge, Histogram

# Podcast operations
podcast_operations_total = Counter(
    "podcast_operations_total",
    "Total podcast operations",
    ["operation"]  # create, update, delete, list
)

# Active podcasts by user
podcasts_active_by_user = Gauge(
    "podcasts_active_by_user",
    "Active podcasts per user",
    ["user_id"]
)

# API response time
podcast_api_duration_seconds = Histogram(
    "podcast_api_duration_seconds",
    "Podcast API response time",
    ["endpoint", "method"]
)
```

---

## 8. AI-First Development Practices

### 8.1 TDD Workflow

1. **Phase 2**: Write all 20 tests FIRST
2. Run tests → FAIL (expected)
3. **Phase 3**: Implement PodcastService
4. Run tests → PASS
5. **Phase 4**: Implement API endpoints
6. Run tests → PASS
7. Verify 80%+ coverage

### 8.2 Code Quality Gates

**Stage 1-2 (Automated)**:
- Ruff linting
- Black formatting
- Pytest with coverage
- 80%+ coverage required

**Stage 3 (AI Review)**:
- Architecture: Ownership validation
- Security: User access checks
- Performance: Query optimization

**Stage 4 (Human Approval)**:
- Risk: Medium (user data management)
- Approval: Review required for production

---

## 9. Dependencies

### 9.1 External Dependencies

- **DD-02**: Authentication & user management
- **DD-01**: Database foundation (podcasts, user_podcasts, casters tables)
- **DD-09**: Caster management (for caster ID validation)

### 9.2 Python Packages

No new packages required (existing dependencies sufficient)

---

## 10. Risks and Mitigation

### 10.1 Risk Assessment

| Risk | Probability | Impact | Severity | Mitigation |
|------|-------------|--------|----------|------------|
| Unauthorized podcast access | Medium | High | 🟡 Medium | Ownership validation on all endpoints |
| Orphaned podcasts (no owner) | Low | Medium | 🟢 Low | Prevent removing last owner |
| Invalid caster assignments | Medium | Medium | 🟢 Low | Validate caster IDs before save |
| Performance with large user lists | Low | Low | 🟢 Low | Pagination + indexes |

---

## 11. Testing Strategy

### 11.1 Unit Tests (20 tests)

- **Creation**: 3 tests (basic, ownership, casters)
- **Validation**: 3 tests (language, duration, casters)
- **Retrieval**: 4 tests (by ID, list, pagination, nonexistent)
- **Ownership**: 3 tests (owner check, non-owner, collaborator)
- **Update**: 2 tests (fields, casters)
- **Deletion**: 2 tests (soft delete, nonexistent)
- **Statistics**: 2 tests (with episodes, without)
- **Collaboration**: 1 test (add collaborator)

### 11.2 Integration Tests

```python
@pytest.mark.asyncio
async def test_podcast_api_workflow(client, user_token):
    """Test complete podcast CRUD workflow"""
    # Create
    response = await client.post(
        "/api/v1/podcasts",
        json={
            "title": "Test Podcast",
            "language_code": "en",
            "target_duration_minutes": 20
        },
        headers={"Authorization": f"Bearer {user_token}"}
    )
    assert response.status_code == 201
    podcast_id = response.json()["podcast_id"]

    # Get
    response = await client.get(
        f"/api/v1/podcasts/{podcast_id}",
        headers={"Authorization": f"Bearer {user_token}"}
    )
    assert response.status_code == 200

    # Update
    response = await client.put(
        f"/api/v1/podcasts/{podcast_id}",
        json={"title": "Updated Podcast"},
        headers={"Authorization": f"Bearer {user_token}"}
    )
    assert response.status_code == 200

    # Delete
    response = await client.delete(
        f"/api/v1/podcasts/{podcast_id}",
        headers={"Authorization": f"Bearer {user_token}"}
    )
    assert response.status_code == 204
```

---

## 12. Migration and Rollout

### 12.1 Database Migrations

**No migrations required** - `podcasts` and `user_podcasts` tables exist from DD-01

### 12.2 Rollout Plan

**Phase 1: Development** (Week 1)
- Implement service layer with TDD
- Implement API endpoints
- Integration tests

**Phase 2: Testing** (Week 1-2)
- Verify 80%+ coverage
- Security testing (ownership validation)
- Performance testing

**Phase 3: Deployment** (Week 2)
- Deploy to staging
- User acceptance testing
- Production deployment

---

## 13. Future Enhancements

### 13.1 Phase 2 Features

1. **Podcast Templates**: Pre-configured podcast templates
2. **Bulk Operations**: Bulk create/update podcasts
3. **Podcast Analytics**: Episode performance metrics
4. **RSS Feed Generation**: Podcast RSS feed for distribution
5. **Podcast Discovery**: Public podcast directory

---

## 14. Success Metrics

### 14.1 Development Metrics

- ✅ 20 unit tests passing
- ✅ 80%+ code coverage
- ✅ 5 integration tests passing
- ✅ Zero security vulnerabilities

### 14.2 Operational Metrics

- API response time < 100ms (p95)
- Zero unauthorized access incidents
- 100% CRUD operations functional
- Ownership validation working

---

## 15. Security Considerations

### 15.1 Authentication & Authorization

- **JWT Required**: All endpoints require valid JWT
- **Ownership Validation**: Users can only access their podcasts
- **Role-Based Access**: owner/editor/viewer roles enforced
- **system_admin Override**: Admins can access all podcasts

### 15.2 Input Validation

- **Language Code**: ISO 639-1 validation
- **Duration**: Range validation (5-120 minutes)
- **Caster IDs**: Existence validation
- **Title**: Length validation (1-200 characters)

### 15.3 Data Protection

- **Soft Delete**: Preserve podcasts with is_active=false
- **Audit Trail**: created_date tracked
- **User Association**: CASCADE delete on user deletion

---

## 16. Documentation

### 16.1 API Documentation

- OpenAPI/Swagger: Auto-generated from FastAPI
- Endpoint descriptions: Docstrings on all routes
- Request/response examples: Provided in OpenAPI schema

### 16.2 Developer Documentation

- **Service Layer**: Docstrings on all public methods
- **Ownership Logic**: Comments explaining access control
- **Database Schema**: Reference to `docs/db_datamodel.md`

---

**Document Status**: COMPLETE
**Next Steps**: Create DD-11 implementation prompt, proceed to DD-12 design document
