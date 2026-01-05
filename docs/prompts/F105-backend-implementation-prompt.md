# F105 Backend Implementation Prompt

**Feature**: Caster Profile Picture Refactor - Backend Implementation
**Design Document**: `docs/design/DD-F105-Caster-Profile-Picture-Refactor.md`
**Workflow**: Workflow A - Full Pipeline

---

## Context

You are implementing the backend changes for F105 - Caster Profile Picture Refactor. This feature:
1. Adds a `profile_pic` column to store filenames for caster profile pictures
2. Removes unused binary columns (`avatar`, `avatar_content_type`, `voice_sample`, `voice_sample_content_type`)
3. Updates API endpoints to redirect to static files instead of serving binary data

**Read the design document completely before starting implementation.**

---

## TDD Requirements

**CRITICAL**: Follow strict RED-GREEN-REFACTOR cycle:

1. **RED Phase**: Write failing tests first
2. **GREEN Phase**: Write minimal code to make tests pass
3. **REFACTOR Phase**: Clean up and optimize

Test coverage must be ≥ 85% for all new/modified code.

---

## Implementation Steps

### Step 1: Create Alembic Migration

**File**: `backend/alembic/versions/2026_01_05_1000_f105_caster_profile_pic_refactor.py`

Create migration that:
1. Adds `profile_pic VARCHAR(255)` to `casters` table
2. Adds `profile_pic VARCHAR(255)` to `casters_ref` table
3. Drops `avatar`, `avatar_content_type` from `casters` table
4. Drops `avatar`, `avatar_content_type`, `voice_sample`, `voice_sample_content_type` from `casters_ref` table
5. Drops associated CHECK constraints
6. Implements full downgrade function

**Test**: Run `alembic upgrade head` and `alembic downgrade -1` to verify migration works both directions.

---

### Step 2: Update Model - Caster

**File**: `backend/app/models/caster.py`

Changes:
1. **REMOVE** these column definitions:
   - `avatar: Mapped[bytes | None]`
   - `avatar_content_type: Mapped[str | None]`

2. **ADD** new column:
   ```python
   profile_pic: Mapped[str | None] = mapped_column(String(255), nullable=True)
   ```

3. **ADD** property:
   ```python
   @property
   def has_profile_pic(self) -> bool:
       """Check if caster has a profile picture filename set."""
       return self.profile_pic is not None and len(self.profile_pic) > 0
   ```

---

### Step 3: Update Model - CasterRef

**File**: `backend/app/models/caster_ref.py`

Changes:
1. **REMOVE** these column definitions:
   - `avatar: Mapped[bytes | None]`
   - `avatar_content_type: Mapped[str | None]`
   - `voice_sample: Mapped[bytes | None]`
   - `voice_sample_content_type: Mapped[str | None]`

2. **ADD** new column:
   ```python
   profile_pic: Mapped[str | None] = mapped_column(String(255), nullable=True)
   ```

3. **UPDATE** `has_avatar` property to check `profile_pic`:
   ```python
   @property
   def has_avatar(self) -> bool:
       """Check if caster has a profile picture (for API compatibility)."""
       return self.profile_pic is not None and len(self.profile_pic) > 0

   # Alias for clarity
   @property
   def has_profile_pic(self) -> bool:
       """Alias for has_avatar - checks if profile_pic is set."""
       return self.has_avatar
   ```

4. **UPDATE** `has_voice_sample` property to check file existence:
   ```python
   @property
   def has_voice_sample(self) -> bool:
       """Check if voice sample file exists on disk."""
       from app.services.caster_reference_service import has_voice_sample_file
       return self.voice_filename is not None and has_voice_sample_file(self.voice_filename)
   ```

---

### Step 4: Update Schemas

**File**: `backend/app/schemas/caster.py`

Changes:
1. **ADD** `profilePic` field to `CasterResponse`:
   ```python
   profilePic: str | None = None
   ```

2. **ADD** `profilePic` field to `CasterReferenceResponse`:
   ```python
   profilePic: str | None = None
   ```

3. **REMOVE** any `avatar` or `avatarContentType` fields if they exist

---

### Step 5: Update Caster Reference Service

**File**: `backend/app/services/caster_reference_service.py`

Changes:

1. **UPDATE** `get_caster_avatar` function:
   ```python
   async def get_caster_avatar(db: AsyncSession, caster_ref_id: int) -> str | None:
       """
       Get caster profile picture filename.

       Args:
           db: Database session
           caster_ref_id: Caster reference ID

       Returns:
           Profile picture filename or None if not set

       Raises:
           ValueError: If caster not found
       """
       caster = await get_caster_ref_by_id(db, caster_ref_id)
       if not caster:
           raise ValueError(f"Caster reference {caster_ref_id} not found")
       return caster.profile_pic
   ```

2. **UPDATE** `get_caster_voice_sample` function to read from file:
   ```python
   async def get_caster_voice_sample(db: AsyncSession, caster_ref_id: int) -> tuple[bytes, str]:
       """
       Get caster voice sample from file system.

       Args:
           db: Database session
           caster_ref_id: Caster reference ID

       Returns:
           Tuple of (voice_sample_bytes, content_type)

       Raises:
           ValueError: If caster not found or voice sample not available
       """
       caster = await get_caster_ref_by_id(db, caster_ref_id)
       if not caster:
           raise ValueError(f"Caster reference {caster_ref_id} not found")

       if not caster.voice_filename:
           raise ValueError(f"Caster reference {caster_ref_id} has no voice filename")

       voice_path = get_voice_sample_path(caster.voice_filename)
       if voice_path is None:
           raise ValueError(f"Voice sample file not found for {caster.voice_filename}")

       with open(voice_path, 'rb') as f:
           content = f.read()

       # Determine content type from extension
       ext = voice_path.suffix.lower()
       content_types = {'.wav': 'audio/wav', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg'}
       content_type = content_types.get(ext, 'audio/wav')

       return content, content_type
   ```

3. **UPDATE** `build_caster_response` function:
   ```python
   def build_caster_response(caster: CasterRef, base_url: str) -> CasterReferenceResponse:
       """Build CasterReferenceResponse from CasterRef model."""
       avatar_url = None
       if caster.has_avatar:  # Now checks profile_pic
           avatar_url = f"{base_url}/casters/references/{caster.caster_ref_id}/avatar"

       voice_sample_url = None
       if caster.has_voice_sample:  # Now checks voice_filename + file exists
           voice_sample_url = f"{base_url}/casters/references/{caster.caster_ref_id}/voice-sample"

       personality_traits_str = _extract_personality_traits(caster.personality_traits)

       return CasterReferenceResponse(
           casterRefId=caster.caster_ref_id,
           contentAreaSlug=caster.content_area_slug,
           casterName=caster.caster_name,
           casterBio=caster.caster_bio,
           personalityTraits=personality_traits_str,
           expertiseAreas=caster.expertise_areas,
           voiceFilename=caster.voice_filename,
           languageCode=caster.language_code,
           isActive=caster.is_active,
           hasAvatar=caster.has_avatar,
           hasVoiceSample=caster.has_voice_sample,
           avatarUrl=avatar_url,
           voiceSampleUrl=voice_sample_url,
           profilePic=caster.profile_pic,  # NEW FIELD
       )
   ```

---

### Step 6: Update Casters API

**File**: `backend/app/api/v1/casters.py`

Changes:

1. **UPDATE** `get_caster_avatar` endpoint to redirect:
   ```python
   from fastapi.responses import RedirectResponse

   @router.get("/{caster_id}/avatar")
   async def get_caster_avatar(
       caster_id: int,
       db: AsyncSession = Depends(get_db),
   ) -> RedirectResponse:
       """
       Redirect to caster avatar image.

       Priority:
       1. Caster's own profile_pic
       2. Caster reference's profile_pic
       3. Default avatar
       """
       from sqlalchemy import select
       from sqlalchemy.orm import selectinload

       result = await db.execute(
           select(Caster)
           .options(selectinload(Caster.caster_ref))
           .where(Caster.caster_id == caster_id)
       )
       caster = result.scalar_one_or_none()

       if not caster:
           raise HTTPException(404, "Caster not found")

       # Check caster's own profile_pic first
       if caster.profile_pic:
           return RedirectResponse(
               url=f"/assets/caster_pics/{caster.profile_pic}",
               status_code=307,
               headers={"Cache-Control": "public, max-age=86400"}
           )

       # Fall back to caster reference profile_pic
       if caster.caster_ref and caster.caster_ref.profile_pic:
           return RedirectResponse(
               url=f"/assets/caster_pics/{caster.caster_ref.profile_pic}",
               status_code=307,
               headers={"Cache-Control": "public, max-age=86400"}
           )

       # Default fallback
       return RedirectResponse(
           url="/assets/default_caster_logo.png",
           status_code=307,
           headers={"Cache-Control": "public, max-age=604800"}
       )
   ```

---

### Step 7: Update Podcast Wizard API

**File**: `backend/app/api/v1/podcast_wizard.py`

Changes:

1. **UPDATE** `get_caster_avatar` endpoint to redirect:
   ```python
   @router.get("/casters/references/{caster_ref_id}/avatar")
   async def get_caster_avatar(
       caster_ref_id: int,
       db: AsyncSession = Depends(get_db)
   ) -> RedirectResponse:
       """Redirect to caster reference avatar image (PUBLIC endpoint)."""
       from app.services.caster_reference_service import get_caster_ref_by_id

       caster = await get_caster_ref_by_id(db, caster_ref_id)
       if not caster:
           raise HTTPException(404, f"Caster reference {caster_ref_id} not found")

       if caster.profile_pic:
           return RedirectResponse(
               url=f"/assets/caster_pics/{caster.profile_pic}",
               status_code=307,
               headers={"Cache-Control": "public, max-age=86400"}
           )

       # Default fallback
       return RedirectResponse(
           url="/assets/default_caster_logo.png",
           status_code=307,
           headers={"Cache-Control": "public, max-age=604800"}
       )
   ```

2. **UPDATE** `get_caster_voice_sample` endpoint to serve from file:
   ```python
   @router.get("/casters/references/{caster_ref_id}/voice-sample")
   async def get_caster_voice_sample(
       caster_ref_id: int,
       db: AsyncSession = Depends(get_db)
   ) -> StreamingResponse:
       """Stream caster voice sample audio from file (PUBLIC endpoint)."""
       from io import BytesIO

       try:
           sample_bytes, content_type = await get_caster_voice_sample_bytes(db, caster_ref_id)
       except ValueError as e:
           raise HTTPException(404, str(e)) from e

       return StreamingResponse(
           BytesIO(sample_bytes),
           media_type=content_type,
           headers={"Cache-Control": "public, max-age=86400"},
       )
   ```

---

### Step 8: Update Tests

#### Unit Tests to Update

**Files**:
- `backend/tests/unit/services/test_caster_reference_service.py`
- `backend/tests/unit/services/test_caster_service.py`
- `backend/tests/unit/schemas/test_caster_schema.py`

**Key Test Cases**:
1. Test `build_caster_response` includes `profilePic` field
2. Test `has_avatar` property checks `profile_pic` (not binary)
3. Test `has_voice_sample` checks file existence
4. Test `get_caster_voice_sample` reads from file system
5. Test schemas have `profilePic` field
6. Test schemas do NOT have `avatar`, `avatarContentType` fields

#### Integration Tests to Update

**Files**:
- `backend/tests/integration/api/test_casters_user_api.py`
- `backend/tests/integration/models/test_caster_ref_model.py`
- `backend/tests/integration/models/test_caster_model_updates.py`
- `backend/tests/integration/services/test_caster_reference_service_int.py`

**Key Test Cases**:
1. Test avatar endpoint returns 307 redirect
2. Test redirect URL is correct based on profile_pic
3. Test fallback to default avatar
4. Test caster model has `profile_pic` column
5. Test caster model does NOT have `avatar` column

---

## Files Summary

### Files to Create
- `backend/alembic/versions/2026_01_05_1000_f105_caster_profile_pic_refactor.py`

### Files to Modify
- `backend/app/models/caster.py`
- `backend/app/models/caster_ref.py`
- `backend/app/schemas/caster.py`
- `backend/app/services/caster_reference_service.py`
- `backend/app/api/v1/casters.py`
- `backend/app/api/v1/podcast_wizard.py`
- `backend/tests/unit/services/test_caster_reference_service.py`
- `backend/tests/unit/services/test_caster_service.py`
- `backend/tests/unit/schemas/test_caster_schema.py`
- `backend/tests/integration/api/test_casters_user_api.py`
- `backend/tests/integration/models/test_caster_ref_model.py`
- `backend/tests/integration/models/test_caster_model_updates.py`

---

## Quality Checks

Before completing, ensure:

1. **Migration Tests**:
   ```bash
   alembic upgrade head
   alembic downgrade -1
   alembic upgrade head
   ```

2. **Unit Tests**:
   ```bash
   pytest backend/tests/unit/services/test_caster_reference_service.py -v
   pytest backend/tests/unit/services/test_caster_service.py -v
   pytest backend/tests/unit/schemas/test_caster_schema.py -v
   ```

3. **Integration Tests**:
   ```bash
   pytest backend/tests/integration/api/test_casters_user_api.py -v
   pytest backend/tests/integration/models/test_caster_ref_model.py -v
   ```

4. **Linting**:
   ```bash
   ruff check backend/
   mypy backend/
   ```

5. **Coverage**:
   ```bash
   pytest --cov=backend/app --cov-report=term-missing backend/tests/
   # Ensure coverage ≥ 85%
   ```

---

## Output Requirements

Generate an implementation report at `docs/reports/F105-backend-implementation-report.md` containing:
1. List of files created/modified
2. Summary of changes made
3. Test coverage results
4. Any issues encountered and resolutions
5. Verification that all quality checks pass

---

**Document End**
