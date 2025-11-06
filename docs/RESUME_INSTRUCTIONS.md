# PODCAST CREATION IMPLEMENTATION - RESUME INSTRUCTIONS

**Created**: 2025-11-06
**Status**: Blocked by WSL I/O errors at 15% completion

---

## 📍 WHERE WE LEFT OFF

### ✅ Successfully Completed:

1. **Migration File Created**: `/backend/alembic/versions/2025_11_06_1729_59876b8b3807_add_podcast_wizard_fields_cover_image_.py`
   - Adds 7 columns: cover_image, cover_image_content_type, status, segment_mix, episode_frequency, publication_schedule, archived_at
   - Includes 3 check constraints
   - Has proper upgrade/downgrade logic

2. **Podcast Model Updated**: `/backend/app/models/podcast.py`
   - Added imports for LargeBinary and JSONB
   - Added all 7 new column definitions
   - Properly organized with comments

### ⚠️ Migration Not Yet Applied
```bash
cd /mnt/c/dev/podforger/backend
alembic upgrade head
```

---

## 🚨 CRITICAL: Test File System Access First

Before continuing, verify WSL can write to project:

```bash
# Test 1: Simple file creation
touch /mnt/c/dev/podforger/backend/app/schemas/test.txt
ls -la /mnt/c/dev/podforger/backend/app/schemas/test.txt
rm /mnt/c/dev/podforger/backend/app/schemas/test.txt

# Test 2: Directory access
ls /mnt/c/dev/podforger/backend/app/api/

# If either fails, try:
# 1. wsl --shutdown (from Windows PowerShell)
# 2. Close all editors/IDEs
# 3. Restart WSL
# 4. Or work from ~/podforger instead of /mnt/c/
```

---

## 📦 FILES READY TO COPY

### File 1: Pydantic Schemas (READY)
**Source**: `/tmp/podcast_schema_full.py`
**Destination**: `/mnt/c/dev/podforger/backend/app/schemas/podcast.py`

```bash
cp /tmp/podcast_schema_full.py /mnt/c/dev/podforger/backend/app/schemas/podcast.py
```

**Contents**: Complete Pydantic schemas with:
- SegmentMix, PublicationSchedule nested models
- PodcastCreateRequest with validation
- PodcastUpdateRequest
- ContentAreaResponse
- PodcastResponse with camelCase aliasing
- CoverImageUploadResponse

---

## 🎯 NEXT TASKS IN ORDER

### Task 2.2: Cover Image Upload Endpoint
**File**: `/backend/app/api/v1/podcasts.py`
**Endpoint**: `POST /api/v1/podcasts/upload-cover`

```python
from fastapi import APIRouter, UploadFile, File, HTTPException
from app.schemas.podcast import CoverImageUploadResponse
import base64

@router.post("/upload-cover", response_model=CoverImageUploadResponse)
async def upload_cover_image(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    # Validate MIME type
    if file.content_type not in ["image/jpeg", "image/png", "image/webp"]:
        raise HTTPException(400, "Invalid image type")
    
    # Read and validate size
    contents = await file.read()
    if len(contents) > 5 * 1024 * 1024:  # 5MB
        raise HTTPException(400, "Image too large (max 5MB)")
    
    # Return base64 for frontend
    base64_data = base64.b64encode(contents).decode()
    return CoverImageUploadResponse(
        url=f"data:{file.content_type};base64,{base64_data}",
        content_type=file.content_type,
        size_bytes=len(contents)
    )
```

### Task 2.3: Podcast Creation Endpoint
**File**: `/backend/app/api/v1/podcasts.py`
**Endpoint**: `POST /api/v1/podcasts`

Key implementation points:
1. Accept PodcastCreateRequest
2. Decode base64 cover_image_data if provided
3. Map fields:
   - language → language_code
   - cover_image_data → cover_image (bytes) + cover_image_content_type
   - segment_mix → segment_mix (JSONB)
   - host_caster_id → eligible_host_casters array
   - guest_caster_ids → eligible_guest_casters array
4. Create PodcastContentArea junction records
5. Return PodcastResponse with by_alias=True

### Task 2.4: Cover Download Endpoint
**File**: `/backend/app/api/v1/podcasts.py`
**Endpoint**: `GET /api/v1/podcasts/{podcast_id}/cover`

```python
from fastapi.responses import StreamingResponse
from io import BytesIO

@router.get("/{podcast_id}/cover")
async def download_cover_image(
    podcast_id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Podcast).where(Podcast.podcast_id == podcast_id)
    )
    podcast = result.scalar_one_or_none()
    
    if not podcast or not podcast.cover_image:
        raise HTTPException(404, "Cover image not found")
    
    return StreamingResponse(
        BytesIO(podcast.cover_image),
        media_type=podcast.cover_image_content_type,
        headers={"Cache-Control": "max-age=86400"}
    )
```

### Task 2.5: Update List/Detail Endpoints
Add camelCase serialization:
```python
return podcast_model.model_dump(by_alias=True)
```

Map special fields:
- language_code → language
- eligible_host_casters[0] → hostCasterId
- Generate coverImageUrl

### Task 2.6: Update Casters Response
Create CasterResponse schema with camelCase aliases in schemas file.

---

## 🧪 TESTING CHECKLIST

After implementation, test:

1. **Migration Applied**: `alembic current` shows correct revision
2. **Schema Import**: `python -c "from app.schemas.podcast import PodcastCreateRequest"`
3. **API Endpoints**: Test with curl or Postman
4. **Cover Upload**: Upload 1MB JPEG → should succeed
5. **Cover Upload**: Upload 6MB file → should fail (413 or 400)
6. **Podcast Create**: Submit wizard data → verify DB persistence
7. **Cover Download**: GET /podcasts/{id}/cover → returns image
8. **CamelCase**: Response has podcastId not podcast_id

---

## 📋 FULL TASK LIST (20 Total)

- [x] 1. Create Alembic migration
- [x] 2. Update Podcast model
- [x] 3. Update documentation (skipped - file missing)
- [ ] 4. Update Pydantic schemas (file ready in /tmp)
- [ ] 5. Cover image upload endpoint
- [ ] 6. Podcast creation endpoint
- [ ] 7. Cover download endpoint
- [ ] 8. Update list/detail endpoints
- [ ] 9. Update Casters endpoint
- [ ] 10. Frontend API types
- [ ] 11. Frontend cover upload hook
- [ ] 12. Frontend creation hook
- [ ] 13. Frontend response handling
- [ ] 14. Frontend display components
- [ ] 15. Backend unit tests
- [ ] 16. Backend integration tests
- [ ] 17. Frontend E2E tests
- [ ] 18. Manual testing
- [ ] 19. API documentation
- [ ] 20. Project roadmap update

**Progress**: 3/20 complete (15%)

---

## 🎓 KEY DESIGN DECISIONS

1. **BYTEA Storage**: Images stored in PostgreSQL, not filesystem
2. **CamelCase API**: Backend returns camelCase using Pydantic aliases
3. **Field Mappings**: language ↔ language_code, casters as arrays
4. **5MB Limit**: Cover images limited to 5MB
5. **Base64 Transport**: Cover images sent as base64 in create request

---

## 🔗 QUICK REFERENCE

**Files in /tmp**:
- `/tmp/RESUME_INSTRUCTIONS.md` (this file)
- `/tmp/podcast_schema_full.py` (Pydantic schemas - 106 lines)
- `/tmp/PODCAST_CREATION_STATUS.md` (status summary)

**Key Files to Create/Update**:
- `/backend/app/schemas/podcast.py` ← Copy from /tmp
- `/backend/app/api/v1/podcasts.py` ← Create/update endpoints
- `/backend/app/schemas/caster.py` ← Add camelCase
- `/frontend/lib/api/types.ts` ← Update types
- `/frontend/lib/hooks/usePodcasts.ts` ← Update hooks

**Commands**:
```bash
# Apply migration
cd /mnt/c/dev/podforger/backend && alembic upgrade head

# Copy schema
cp /tmp/podcast_schema_full.py /mnt/c/dev/podforger/backend/app/schemas/podcast.py

# Test backend
pytest tests/unit/api/test_podcasts.py -v

# Run backend server
uvicorn app.main:app --reload
```

---

## 💡 TIPS FOR CONTINUATION

1. Start with schema file - it's dependency for all API endpoints
2. Implement endpoints incrementally and test each
3. Use Postman/curl to test backend before frontend work
4. Frontend work can start once Task 2.6 complete (all backend APIs ready)
5. Write tests alongside implementation (TDD preferred)

---

**RESUME FROM**: Task 2.1 - Copy schema file from /tmp
**NEXT IMMEDIATE TASK**: Create podcast creation endpoint (Task 2.3)
**ESTIMATED TIME TO COMPLETE**: ~20-24 hours focused work

---

Good luck! 🚀
