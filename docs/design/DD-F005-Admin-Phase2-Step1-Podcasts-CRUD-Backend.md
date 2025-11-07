# DD-F005 Admin Phase 2 Step 1: Podcasts CRUD Backend

**Document ID**: `DD-F005-Admin-Phase2-Step1-Podcasts-CRUD-Backend`
**Feature**: Podcasts Full CRUD Backend API
**Phase**: 2 (CRUD Operations)
**Step**: 1 (Podcasts Backend)
**Developer**: DEV02
**Created**: 2025-11-07
**Status**: APPROVED

---

## 1. Overview

### Purpose
Upgrade the Podcasts admin resource from read-only to full CRUD, enabling administrators to create, update, delete, duplicate, and bulk manage podcasts through REST API endpoints.

### Scope
- POST /admin/podcasts - Create new podcast
- PUT /admin/podcasts/{id} - Update existing podcast
- DELETE /admin/podcasts/{id} - Archive podcast (soft delete)
- POST /admin/podcasts/{id}/duplicate - Duplicate podcast with relations
- DELETE /admin/podcasts (bulk) - Bulk archive podcasts
- PUT /admin/podcasts (bulk) - Bulk update podcast status

### Out of Scope
- Frontend implementation (covered in Phase2-Step2-Podcasts-CRUD-Frontend)
- User-facing podcast creation wizard (DD-F004 already implemented)
- RSS source management within podcasts
- Episode generation triggers

---

## 2. Goals

### Primary Goals
1. **Create Podcasts**: Admins can create podcasts for any user
2. **Update Podcasts**: Full edit capability including status changes
3. **Archive Podcasts**: Soft delete with archived_at timestamp
4. **Duplicate Podcasts**: Clone with all casters, content areas, RSS sources
5. **Bulk Operations**: Efficient multi-podcast operations

### Success Criteria
- ✅ All 6 CRUD endpoints operational
- ✅ Podcast wizard validation rules enforced
- ✅ Relations (casters, content areas, RSS sources) managed correctly
- ✅ Audit logging for all operations
- ✅ 20+ backend tests passing with 80%+ coverage
- ✅ Scheduled tasks updated when episode frequency changes

---

## 3. Database Schema Validation

### Existing Tables (No Changes Required)

**podcasts** (DD-F004):
```sql
id, user_id, title, description, language, cover_image, status,
target_duration_minutes, segment_mix, episode_frequency,
publication_schedule, archived_at, created_at, updated_at
```

**podcast_casters** (junction table):
```sql
podcast_id, caster_id, is_host
```

**podcast_content_areas** (junction table):
```sql
podcast_id, content_area_id
```

**podcast_rss_sources** (junction table):
```sql
podcast_id, rss_source_id
```

**No migrations needed** - all schemas exist from DD-F004.

---

## 4. Test-Driven Development (TDD)

### Test Plan (20 Tests Total)

#### Create Podcast (5 tests)
```python
class TestCreatePodcast:
    async def test_create_podcast_success(self, admin_user, db_session):
        """Should create podcast with all relations"""

    async def test_create_podcast_validates_wizard_rules(self, admin_user, db_session):
        """Should enforce segment mix validation (4 rules)"""

    async def test_create_podcast_requires_admin(self, regular_user, db_session):
        """Should reject non-admin users with 403"""

    async def test_create_podcast_creates_audit_log(self, admin_user, db_session):
        """Should log podcast creation in audit_logs"""

    async def test_create_podcast_invalid_user_id(self, admin_user, db_session):
        """Should reject if user_id doesn't exist"""
```

#### Update Podcast (5 tests)
```python
class TestUpdatePodcast:
    async def test_update_podcast_success(self, admin_user, db_session):
        """Should update podcast fields"""

    async def test_update_podcast_relations(self, admin_user, db_session):
        """Should update casters, content areas, RSS sources"""

    async def test_update_podcast_frequency_updates_schedules(self, admin_user, db_session):
        """Should update scheduled_tasks when episode_frequency changes"""

    async def test_update_podcast_validates_wizard_rules(self, admin_user, db_session):
        """Should enforce validation on update"""

    async def test_update_podcast_not_found(self, admin_user, db_session):
        """Should return 404 if podcast doesn't exist"""
```

#### Delete Podcast (3 tests)
```python
class TestDeletePodcast:
    async def test_delete_podcast_archives(self, admin_user, db_session):
        """Should set archived_at, not hard delete"""

    async def test_delete_podcast_removes_schedules(self, admin_user, db_session):
        """Should delete associated scheduled_tasks"""

    async def test_delete_podcast_creates_audit_log(self, admin_user, db_session):
        """Should log deletion in audit_logs"""
```

#### Duplicate Podcast (4 tests)
```python
class TestDuplicatePodcast:
    async def test_duplicate_podcast_success(self, admin_user, db_session):
        """Should create copy with new ID"""

    async def test_duplicate_podcast_copies_relations(self, admin_user, db_session):
        """Should copy all casters, content areas, RSS sources"""

    async def test_duplicate_podcast_creates_schedules(self, admin_user, db_session):
        """Should create new scheduled_tasks for duplicate"""

    async def test_duplicate_podcast_modifies_title(self, admin_user, db_session):
        """Should append ' (Copy)' to title"""
```

#### Bulk Operations (3 tests)
```python
class TestBulkOperations:
    async def test_bulk_delete_podcasts(self, admin_user, db_session):
        """Should archive multiple podcasts"""

    async def test_bulk_update_podcasts_status(self, admin_user, db_session):
        """Should update status for multiple podcasts"""

    async def test_bulk_operations_create_audit_logs(self, admin_user, db_session):
        """Should log each operation"""
```

---

## 5. Implementation Design

### API Endpoints

#### 5.1 Create Podcast
```python
@router.post("/admin/podcasts")
async def create_podcast(
    request: PodcastCreateRequest,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> PodcastResponse:
    """
    Create new podcast with full configuration.
    
    Validates wizard rules and creates associated relations.
    """
    # Validate user exists
    user = await session.get(User, request.user_id)
    if not user:
        raise HTTPException(404, "User not found")
    
    # Create podcast
    podcast = Podcast(
        user_id=request.user_id,
        title=request.title,
        description=request.description,
        language=request.language,
        cover_image=request.cover_image_data,  # Binary data
        target_duration_minutes=request.target_duration_minutes,
        segment_mix=request.segment_mix,
        episode_frequency=request.episode_frequency,
        publication_schedule=request.publication_schedule,
        status="active"
    )
    session.add(podcast)
    await session.flush()
    
    # Add casters
    for caster_id in request.host_caster_ids:
        session.add(PodcastCaster(podcast_id=podcast.id, caster_id=caster_id, is_host=True))
    for caster_id in request.guest_caster_ids:
        session.add(PodcastCaster(podcast_id=podcast.id, caster_id=caster_id, is_host=False))
    
    # Add content areas
    for ca_id in request.content_area_ids:
        session.add(PodcastContentArea(podcast_id=podcast.id, content_area_id=ca_id))
    
    # Add RSS sources (if provided)
    for rss_id in request.rss_source_ids or []:
        session.add(PodcastRssSource(podcast_id=podcast.id, rss_source_id=rss_id))
    
    # Create scheduled tasks (DD-F004 EpisodeSchedulingService)
    from app.services.episode_scheduling_service import EpisodeSchedulingService
    scheduling_service = EpisodeSchedulingService(session)
    await scheduling_service.create_schedules_for_podcast(podcast)
    
    # Audit log
    session.add(AuditLog(
        user_id=admin.id,
        action_type="create_podcast",
        resource_type="podcast",
        resource_id=podcast.id,
        details={"title": podcast.title}
    ))
    
    await session.commit()
    
    logger.info("podcast_created", podcast_id=podcast.id, admin_id=admin.id)
    return PodcastResponse.from_orm(podcast)
```

#### 5.2 Update Podcast
```python
@router.put("/admin/podcasts/{podcast_id}")
async def update_podcast(
    podcast_id: int,
    request: PodcastUpdateRequest,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> PodcastResponse:
    """Update existing podcast with optional relations update."""
    
    podcast = await session.get(Podcast, podcast_id)
    if not podcast:
        raise HTTPException(404, "Podcast not found")
    
    # Track if frequency changed (for schedule updates)
    frequency_changed = (
        request.episode_frequency is not None and
        request.episode_frequency != podcast.episode_frequency
    )
    
    # Update fields (only non-None values)
    if request.title is not None:
        podcast.title = request.title
    if request.description is not None:
        podcast.description = request.description
    # ... update other fields
    
    # Update relations if provided
    if request.host_caster_ids is not None:
        # Delete existing, add new
        await session.execute(
            delete(PodcastCaster).where(
                PodcastCaster.podcast_id == podcast_id,
                PodcastCaster.is_host == True
            )
        )
        for caster_id in request.host_caster_ids:
            session.add(PodcastCaster(podcast_id=podcast_id, caster_id=caster_id, is_host=True))
    
    # Update scheduled tasks if frequency changed
    if frequency_changed:
        scheduling_service = EpisodeSchedulingService(session)
        await scheduling_service.update_schedules_for_podcast(podcast)
    
    # Audit log
    session.add(AuditLog(
        user_id=admin.id,
        action_type="update_podcast",
        resource_type="podcast",
        resource_id=podcast.id,
        details={"changes": request.dict(exclude_none=True)}
    ))
    
    await session.commit()
    
    logger.info("podcast_updated", podcast_id=podcast.id, admin_id=admin.id)
    return PodcastResponse.from_orm(podcast)
```

#### 5.3 Delete Podcast (Soft Delete)
```python
@router.delete("/admin/podcasts/{podcast_id}")
async def delete_podcast(
    podcast_id: int,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> dict:
    """Archive podcast (soft delete) and remove scheduled tasks."""
    
    podcast = await session.get(Podcast, podcast_id)
    if not podcast:
        raise HTTPException(404, "Podcast not found")
    
    # Soft delete
    podcast.archived_at = datetime.utcnow()
    
    # Delete scheduled tasks
    await session.execute(
        delete(ScheduledTask).where(
            ScheduledTask.task_type == "episode_generation",
            ScheduledTask.payload["podcast_id"].astext == str(podcast_id)
        )
    )
    
    # Audit log
    session.add(AuditLog(
        user_id=admin.id,
        action_type="delete_podcast",
        resource_type="podcast",
        resource_id=podcast.id,
        details={"title": podcast.title}
    ))
    
    await session.commit()
    
    logger.info("podcast_archived", podcast_id=podcast.id, admin_id=admin.id)
    return {"success": True, "message": "Podcast archived"}
```

#### 5.4 Duplicate Podcast
```python
@router.post("/admin/podcasts/{podcast_id}/duplicate")
async def duplicate_podcast(
    podcast_id: int,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> PodcastResponse:
    """Create duplicate podcast with all relations."""
    
    # Load original with all relations
    query = (
        select(Podcast)
        .options(
            selectinload(Podcast.casters),
            selectinload(Podcast.content_areas),
            selectinload(Podcast.rss_sources)
        )
        .where(Podcast.id == podcast_id)
    )
    result = await session.execute(query)
    original = result.scalar_one_or_none()
    
    if not original:
        raise HTTPException(404, "Podcast not found")
    
    # Create duplicate
    duplicate = Podcast(
        user_id=original.user_id,
        title=f"{original.title} (Copy)",
        description=original.description,
        language=original.language,
        cover_image=original.cover_image,
        target_duration_minutes=original.target_duration_minutes,
        segment_mix=original.segment_mix,
        episode_frequency=original.episode_frequency,
        publication_schedule=original.publication_schedule,
        status="active"
    )
    session.add(duplicate)
    await session.flush()
    
    # Copy relations
    for pc in original.casters:
        session.add(PodcastCaster(
            podcast_id=duplicate.id,
            caster_id=pc.caster_id,
            is_host=pc.is_host
        ))
    
    for pca in original.content_areas:
        session.add(PodcastContentArea(
            podcast_id=duplicate.id,
            content_area_id=pca.content_area_id
        ))
    
    for prs in original.rss_sources:
        session.add(PodcastRssSource(
            podcast_id=duplicate.id,
            rss_source_id=prs.rss_source_id
        ))
    
    # Create scheduled tasks
    scheduling_service = EpisodeSchedulingService(session)
    await scheduling_service.create_schedules_for_podcast(duplicate)
    
    # Audit log
    session.add(AuditLog(
        user_id=admin.id,
        action_type="duplicate_podcast",
        resource_type="podcast",
        resource_id=duplicate.id,
        details={"original_id": original.id, "title": duplicate.title}
    ))
    
    await session.commit()
    
    logger.info("podcast_duplicated", original_id=original.id, duplicate_id=duplicate.id)
    return PodcastResponse.from_orm(duplicate)
```

#### 5.5 Bulk Delete
```python
@router.delete("/admin/podcasts")
async def bulk_delete_podcasts(
    ids: list[int] = Query(..., alias="ids"),
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> dict:
    """Bulk archive podcasts."""
    
    # Update archived_at
    result = await session.execute(
        update(Podcast)
        .where(Podcast.id.in_(ids))
        .values(archived_at=datetime.utcnow())
    )
    
    # Delete scheduled tasks
    await session.execute(
        delete(ScheduledTask).where(
            ScheduledTask.task_type == "episode_generation",
            ScheduledTask.payload["podcast_id"].astext.in_([str(id) for id in ids])
        )
    )
    
    # Audit logs
    for podcast_id in ids:
        session.add(AuditLog(
            user_id=admin.id,
            action_type="bulk_delete_podcast",
            resource_type="podcast",
            resource_id=podcast_id,
            details={"bulk_count": len(ids)}
        ))
    
    await session.commit()
    
    logger.info("podcasts_bulk_archived", count=len(ids), admin_id=admin.id)
    return {"success": True, "archived": result.rowcount}
```

#### 5.6 Bulk Update
```python
@router.put("/admin/podcasts")
async def bulk_update_podcasts(
    request: BulkUpdateRequest,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> dict:
    """Bulk update podcast status."""
    
    result = await session.execute(
        update(Podcast)
        .where(Podcast.id.in_(request.ids))
        .values(status=request.status)
    )
    
    # Audit logs
    for podcast_id in request.ids:
        session.add(AuditLog(
            user_id=admin.id,
            action_type="bulk_update_podcast",
            resource_type="podcast",
            resource_id=podcast_id,
            details={"status": request.status, "bulk_count": len(request.ids)}
        ))
    
    await session.commit()
    
    logger.info("podcasts_bulk_updated", count=len(request.ids), status=request.status)
    return {"success": True, "updated": result.rowcount}
```

---

## 6. Pydantic Schemas

```python
# app/schemas/admin/podcast_admin.py

from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import datetime

class PodcastCreateRequest(BaseModel):
    user_id: int
    title: str = Field(..., min_length=1, max_length=200)
    description: str
    language: str = Field(..., min_length=2, max_length=10)
    cover_image_data: Optional[bytes]
    target_duration_minutes: int = Field(..., ge=5, le=180)
    segment_mix: dict
    episode_frequency: str
    publication_schedule: dict
    host_caster_ids: list[int]
    guest_caster_ids: list[int] = []
    content_area_ids: list[int]
    rss_source_ids: Optional[list[int]]
    
    @validator("segment_mix")
    def validate_segment_mix(cls, v):
        # Implement 4-rule validation from DD-F004
        # 1. Intro and outro mandatory
        # 2. At least one of news or topics
        # 3. Intermission requires both news and topics
        # 4. Content duration + overhead <= total duration
        pass

class PodcastUpdateRequest(BaseModel):
    title: Optional[str]
    description: Optional[str]
    status: Optional[str]
    episode_frequency: Optional[str]
    publication_schedule: Optional[dict]
    host_caster_ids: Optional[list[int]]
    guest_caster_ids: Optional[list[int]]
    content_area_ids: Optional[list[int]]
    rss_source_ids: Optional[list[int]]

class BulkUpdateRequest(BaseModel):
    ids: list[int]
    status: str

class PodcastResponse(BaseModel):
    id: int
    user_id: int
    title: str
    description: str
    status: str
    created_at: datetime
    updated_at: datetime
    archived_at: Optional[datetime]
    
    class Config:
        from_attributes = True
```

---

## 7-16. [Standard sections abbreviated for token efficiency]

### Implementation Checklist

- [ ] Create schemas in `app/schemas/admin/podcast_admin.py`
- [ ] Implement 6 endpoints in `app/api/v1/admin/podcasts.py`
- [ ] Write 20 unit tests
- [ ] Test scheduled task integration
- [ ] Verify audit logging
- [ ] Run linting and type checks
- [ ] Achieve 80%+ coverage

**Time Estimate**: 6-8 hours

---

**End of Podcasts CRUD Backend Design Document**
