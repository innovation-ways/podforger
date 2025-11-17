# F058 Backend Implementation - Schema Analysis Report

**Date**: 2025-11-12
**Status**: ⚠️ BLOCKED - Schema Discrepancies Found
**Agent**: Claude Code

---

## Executive Summary

Implementation of F058 Backend - Enhanced Podcast View API is **BLOCKED** due to critical discrepancies between design requirements and actual database schema. The design document specifies "NO database schema changes required" but several required fields do not exist in the current schema.

---

## Critical Schema Discrepancies

### 1. Episode Soft Delete (BLOCKER)

**Design Requirement**: Soft delete episodes using `is_active=false`

**Actual Schema** (`backend/app/models/episode.py`):
```python
class Episode(Base):
    episode_id = Column(Integer, primary_key=True)
    podcast_id = Column(Integer, ForeignKey(...))
    status = Column(String(20), nullable=False, server_default="pending")
    # ... other fields ...
    # ❌ NO is_active field
    # ❌ NO archived_at field
```

**Status Values** (from `EpisodeStatus` enum):
- `pending`, `script_generation`, `audio_generation`, `completed`, `failed`
- `generating_content`, `generating_topics`, `writing_script`, `generating_audio`
- `processing_audio`, `concatenating_audio`
- ❌ NO `archived` status

**Impact**: Cannot implement `DELETE /api/v1/episodes/{episode_id}` endpoint with soft delete

**Proposed Solutions**:
1. **Option A** (Requires migration): Add `is_active` and `archived_at` fields to `episodes` table
2. **Option B** (Workaround): Use `status='failed'` as proxy for "archived" (semantically incorrect)
3. **Option C** (Hard delete): Perform actual DELETE (contradicts soft delete requirement)
4. **Option D** (Skip endpoint): Do not implement episode deletion

**Recommendation**: **Option A** - Add minimal migration for `is_active` and `archived_at` fields

---

### 2. Caster Voice Sample Fallback (CLARIFICATION NEEDED)

**Design Requirement**: Stream voice sample with fallback logic:
1. Try `caster.voice_sample`
2. Fall back to `caster_ref.voice_sample` if NULL

**Actual Schema**:

**Caster model** (`backend/app/models/caster.py`):
```python
class Caster(Base):
    caster_id = Column(Integer, primary_key=True)
    caster_ref_id = Column(Integer, ForeignKey("casters_ref.caster_ref_id"))
    voice_filename = Column(String(200), nullable=False)  # File reference
    avatar = Column(LargeBinary, nullable=True)  # Binary data
    # ❌ NO voice_sample field (BYTEA)
```

**CasterRef model** (`backend/app/models/caster_ref.py`):
```python
class CasterRef(Base):
    caster_ref_id = Column(Integer, primary_key=True)
    voice_sample = Column(LargeBinary, nullable=True)  # ✅ EXISTS
    voice_sample_content_type = Column(String(50), nullable=True)
```

**Impact**: Cannot implement two-level fallback as designed

**Actual Fallback Logic**:
- Caster has `voice_filename` (file path, not binary data)
- CasterRef has `voice_sample` (binary BYTEA storage)
- Only one source of binary voice data exists (CasterRef)

**Proposed Implementation**:
```python
async def get_voice_sample(caster_id: int):
    caster = await get_caster(caster_id)

    # Load associated caster_ref if exists
    if caster.caster_ref_id:
        caster_ref = await get_caster_ref(caster.caster_ref_id)
        if caster_ref and caster_ref.voice_sample:
            return stream_audio(
                caster_ref.voice_sample,
                caster_ref.voice_sample_content_type
            )

    # No voice sample available
    raise HTTPException(404, "Voice sample not available")
```

**Recommendation**: Implement single-source fallback (CasterRef only)

---

### 3. Content Area Maximum Validation

**Design Requirement**: Validate maximum 5 content areas per podcast (configurable)

**Current Schema** (`podcast_content_areas` junction table):
- No explicit constraint on maximum content areas
- Must be enforced at application level

**Implementation**: ✅ Can be implemented via service-layer validation

---

### 4. Podcast Schedule Validation

**Design Requirement**: Validate `publication_schedule` JSONB based on `episode_frequency`

**Examples**:
```json
// episode_frequency='daily'
{
  "time_of_day": "09:00"  // HH:MM format required
}

// episode_frequency='weekly'
{
  "day_of_week": "monday",  // Required
  "time_of_day": "09:00"
}

// episode_frequency='manual'
{} // All fields cleared
```

**Current Schema**: `publication_schedule JSONB` exists ✅

**Implementation**: ✅ Can be implemented via Pydantic schema validation

---

## Endpoints Implementation Status

| # | Endpoint | Method | Blocked? | Reason |
|---|----------|--------|----------|--------|
| 1 | `/api/v1/podcasts/{id}` (enhanced) | GET | ✅ No | All fields exist |
| 2 | `/api/v1/podcasts/{id}` | PUT | ✅ No | Can validate publication_schedule |
| 3 | `/api/v1/podcasts/{id}/cover` | POST | ✅ No | `cover_image` BYTEA exists |
| 4 | `/api/v1/podcasts/{id}/cover` | GET | ✅ No | Same as above |
| 5 | `/api/v1/casters/{id}/voice-sample` | GET | ⚠️ Partial | Modified fallback logic |
| 6 | `/api/v1/episodes/{id}/segments` | GET | ✅ No | Relationships exist |
| 7 | `/api/v1/segments/{id}/audio` | GET | ✅ No | `audio_file_path` exists |
| 8 | `/api/v1/episodes/{id}/metadata` | PATCH | ✅ No | Fields exist |
| 9 | `/api/v1/episodes/{id}/share` | POST | ✅ No | Can generate token |
| 10 | `/api/v1/podcasts/{id}` | DELETE | ✅ No | `is_active` exists |
| 11 | `/api/v1/episodes/{id}` | DELETE | ❌ YES | **BLOCKED - NO is_active field** |

**Summary**:
- **Implementable**: 10 of 11 endpoints
- **Blocked**: 1 endpoint (episode deletion)
- **Modified**: 1 endpoint (voice sample fallback logic)

---

## Required Database Changes (Minimal)

To unblock implementation, the following minimal schema changes are needed:

### Migration: Add Episode Soft Delete Support

```sql
-- Add is_active and archived_at to episodes table
ALTER TABLE episodes
  ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT true,
  ADD COLUMN archived_at TIMESTAMP WITH TIME ZONE;

-- Add index for filtering active episodes
CREATE INDEX idx_episodes_is_active ON episodes(is_active);
```

**Impact**:
- Enables soft delete for episodes
- Maintains data for historical/audit purposes
- Consistent with podcast archiving pattern

---

## Recommended Implementation Path

### Phase 1: Implement 10 Non-Blocked Endpoints (Est: 16 hours)

1. **Cover Image Endpoints** (2 hours):
   - `POST /api/v1/podcasts/{id}/cover` - Upload with validation
   - `GET /api/v1/podcasts/{id}/cover` - Stream binary data

2. **Enhanced Podcast Detail** (2 hours):
   - `GET /api/v1/podcasts/{id}` - Eager load casters, content_areas, stats

3. **Podcast Update** (2 hours):
   - `PUT /api/v1/podcasts/{id}` - Validate publication_schedule, content_areas

4. **Caster Voice Sample** (1 hour):
   - `GET /api/v1/casters/{id}/voice-sample` - CasterRef fallback only

5. **Episode Segments** (2 hours):
   - `GET /api/v1/episodes/{id}/segments` - List with audio paths
   - `GET /api/v1/segments/{id}/audio` - Stream segment audio

6. **Episode Metadata & Sharing** (2 hours):
   - `PATCH /api/v1/episodes/{id}/metadata` - Update title, description
   - `POST /api/v1/episodes/{id}/share` - Generate JWT share token

7. **Podcast Archiving** (1 hour):
   - `DELETE /api/v1/podcasts/{id}` - Soft delete (is_active=false)

8. **Tests & Coverage** (4 hours):
   - Unit tests for all services (90%+ coverage target)
   - Integration tests for API endpoints

### Phase 2: Schema Migration & Episode Archiving (Est: 2 hours)

1. Create Alembic migration for `episodes.is_active` and `archived_at`
2. Implement `DELETE /api/v1/episodes/{id}` endpoint
3. Add tests for episode archiving

### Phase 3: Documentation & Delivery (Est: 2 hours)

1. Update `docs/api-design.md` with all 11 endpoints
2. Generate implementation report with:
   - Coverage metrics (90%+ service, 85%+ overall)
   - Linting results (ruff, mypy)
   - Security scan results (bandit)
   - Test results (100% pass rate)

**Total Estimate**: 20 hours

---

## Decision Required

**Question for Product Owner / Tech Lead**:

Given the schema discrepancies, should we:

1. ✅ **RECOMMENDED**: Proceed with minimal migration (add `episodes.is_active` and `archived_at`)
   - **Pros**: Implements all 11 endpoints, consistent pattern with podcasts
   - **Cons**: Violates "NO schema changes" requirement (2 fields only)

2. ❌ **NOT RECOMMENDED**: Skip episode archiving endpoint
   - **Pros**: No schema changes
   - **Cons**: Incomplete feature, 10/11 endpoints only

3. ❌ **NOT RECOMMENDED**: Use `status='failed'` workaround
   - **Pros**: No schema changes
   - **Cons**: Semantically incorrect, confuses failed vs archived

**Awaiting decision to proceed with implementation.**

---

## References

- Design Doc: `docs/design/F058-Backend-Enhanced-Podcast-View.md`
- Database Schema: `docs/db_datamodel.md`
- Models:
  - `backend/app/models/podcast.py` (Podcast model)
  - `backend/app/models/episode.py` (Episode model)
  - `backend/app/models/caster.py` (Caster model)
  - `backend/app/models/caster_ref.py` (CasterRef model)
