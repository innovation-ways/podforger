# Casters API - Backend Pydantic Updates

**Generated**: 2025-11-14
**Contract**: `api-contracts/v1/casters-api.yaml`
**Purpose**: Enable camelCase field name support in backend responses

---

## Overview

This document provides step-by-step instructions for updating backend Pydantic models to support **camelCase** field names in API responses while maintaining backward compatibility with existing **snake_case** internal code.

**Key Strategy**: Use Pydantic `Field(alias="...")` to accept/return camelCase while keeping internal snake_case.

---

## Files to Update

1. `backend/app/api/v1/casters.py` - CasterResponse, CasterList
2. `backend/app/schemas/caster_reference.py` - CasterReferenceSummary, CasterReferenceStatistics, CasterReferenceListResponse
3. `backend/app/schemas/caster.py` - CasterCreateRequest, CasterUpdateRequest

---

## Update 1: CasterResponse (Main Casters API)

### File: `backend/app/api/v1/casters.py`

**Location**: Lines 29-47

### Current Implementation

```python
class CasterResponse(BaseModel):
    """Response schema for caster."""

    caster_id: int
    caster_name: str
    caster_bio: str
    role: str
    voice_file: Optional[str] = None
    voice_provider: Optional[str] = None
    voice_filename: Optional[str] = None
    voice_speed: int
    voice_pitch: int
    language_code: str
    personality_traits: Optional[str] = None
    expertise_areas: Optional[list[str]] = None
    is_active: bool
    created_date: datetime

    model_config = ConfigDict(from_attributes=True)
```

### Required Changes

```python
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional

class CasterResponse(BaseModel):
    """Response schema for caster with camelCase field names."""

    caster_id: int = Field(..., alias="casterId")
    caster_name: str = Field(..., alias="casterName")
    caster_bio: str = Field(..., alias="casterBio")
    role: str
    voice_file: Optional[str] = Field(None, alias="voiceFile")
    voice_provider: Optional[str] = Field(None, alias="voiceProvider")
    voice_filename: Optional[str] = Field(None, alias="voiceFilename")
    voice_speed: int = Field(..., alias="voiceSpeed")
    voice_pitch: int = Field(..., alias="voicePitch")
    language_code: str = Field(..., alias="languageCode")
    personality_traits: Optional[str] = Field(None, alias="personalityTraits")
    expertise_areas: Optional[list[str]] = Field(None, alias="expertiseAreas")
    is_active: bool = Field(..., alias="isActive")
    created_date: datetime = Field(..., alias="createdDate")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True  # CRITICAL: Enables both snake_case and camelCase
    )
```

### Changes Summary

- **14 fields** updated with `Field(alias="camelCase")`
- Added `populate_by_name=True` to `model_config`
- Maintains internal snake_case for database model compatibility
- Returns camelCase in JSON responses

### Testing

```python
# Test camelCase output
from app.models.caster import Caster
from app.api.v1.casters import CasterResponse

caster = Caster(
    caster_id=1,
    caster_name="Alex Thompson",
    caster_bio="Tech journalist",
    role="host",
    voice_speed=100,
    voice_pitch=100,
    language_code="en",
    is_active=True,
    created_date=datetime.now()
)

response = CasterResponse.model_validate(caster)
json_output = response.model_dump(by_alias=True)  # Use by_alias=True for camelCase

assert "casterId" in json_output
assert "casterName" in json_output
assert json_output["casterId"] == 1
assert json_output["casterName"] == "Alex Thompson"
```

---

## Update 2: CasterList (Pagination Response)

### File: `backend/app/api/v1/casters.py`

**Location**: Lines 50-56

### Current Implementation

```python
class CasterList(BaseModel):
    """Response schema for paginated caster list."""

    items: list[CasterResponse]
    total_count: int
    page: int
    page_size: int
```

### Required Changes

```python
from pydantic import BaseModel, Field, ConfigDict

class CasterList(BaseModel):
    """Response schema for paginated caster list with camelCase."""

    items: list[CasterResponse]
    total_count: int = Field(..., alias="totalCount")
    page: int
    page_size: int = Field(..., alias="pageSize")

    model_config = ConfigDict(populate_by_name=True)
```

### Changes Summary

- **2 fields** updated with aliases: `total_count` → `totalCount`, `page_size` → `pageSize`
- `page` keeps same name in both cases

---

## Update 3: CasterReferenceSummary (Public References)

### File: `backend/app/schemas/caster_reference.py`

**Location**: Lines 12-31

### Current Implementation

```python
class CasterReferenceSummary(BaseModel):
    """Schema for caster reference in list view."""

    caster_ref_id: int
    caster_name: str
    voice_provider: str
    voice_model: str | None
    voice_filename: str | None
    personality_traits: str | None
    speaking_style: str | None
    bio: str | None
    gender: str | None
    age_range: str | None
    accent: str | None
    language: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
```

### Required Changes

```python
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict

class CasterReferenceSummary(BaseModel):
    """Schema for caster reference in list view with camelCase."""

    caster_ref_id: int = Field(..., alias="casterRefId")
    caster_name: str = Field(..., alias="casterName")
    voice_provider: str = Field(..., alias="voiceProvider")
    voice_model: str | None = Field(None, alias="voiceModel")
    voice_filename: str | None = Field(None, alias="voiceFilename")
    personality_traits: str | None = Field(None, alias="personalityTraits")
    speaking_style: str | None = Field(None, alias="speakingStyle")
    bio: str | None
    gender: str | None
    age_range: str | None = Field(None, alias="ageRange")
    accent: str | None
    language: str
    is_active: bool = Field(..., alias="isActive")
    created_at: datetime = Field(..., alias="createdAt")
    updated_at: datetime = Field(..., alias="updatedAt")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True
    )
```

### Changes Summary

- **11 fields** updated with camelCase aliases
- **4 fields** unchanged: `bio`, `gender`, `accent`, `language`

---

## Update 4: CasterReferenceListResponse

### File: `backend/app/schemas/caster_reference.py`

**Location**: Lines 34-39

### Current Implementation

```python
class CasterReferenceListResponse(BaseModel):
    """Schema for paginated caster reference list."""

    items: list[CasterReferenceSummary]
    total: int
```

### Required Changes

**No changes needed** - `items` and `total` are already lowercase and don't need conversion.

```python
class CasterReferenceListResponse(BaseModel):
    """Schema for paginated caster reference list."""

    items: list[CasterReferenceSummary]
    total: int

    # Optional: Add for consistency
    model_config = ConfigDict(populate_by_name=True)
```

---

## Update 5: CasterReferenceStatistics

### File: `backend/app/schemas/caster_reference.py`

**Location**: Lines 41-48

### Current Implementation

```python
class CasterReferenceStatistics(BaseModel):
    """Schema for caster reference statistics."""

    total_casters: int = Field(..., description="Total number of caster references")
    active_casters: int = Field(..., description="Number of active casters")
    languages: list[str] = Field(..., description="Available languages")
    voice_providers: list[str] = Field(..., description="Available voice providers")
```

### Required Changes

```python
from pydantic import BaseModel, Field, ConfigDict

class CasterReferenceStatistics(BaseModel):
    """Schema for caster reference statistics with camelCase."""

    total_casters: int = Field(..., alias="totalCasters", description="Total number of caster references")
    active_casters: int = Field(..., alias="activeCasters", description="Number of active casters")
    languages: list[str] = Field(..., description="Available languages")
    voice_providers: list[str] = Field(..., alias="voiceProviders", description="Available voice providers")

    model_config = ConfigDict(populate_by_name=True)
```

### Changes Summary

- **3 fields** updated with camelCase aliases
- `languages` unchanged (no conversion needed)

---

## Update 6: CasterCreateRequest (Admin API)

### File: `backend/app/schemas/caster.py`

**Location**: Lines 27-31

### Current Implementation

```python
class CasterCreateRequest(CasterBase):
    """Schema for creating a new caster."""

    podcast_id: int = Field(..., description="Podcast ID this caster belongs to")
```

### Required Changes

```python
class CasterCreateRequest(CasterBase):
    """Schema for creating a new caster with camelCase support."""

    podcast_id: int = Field(..., alias="podcastId", description="Podcast ID this caster belongs to")

    model_config = ConfigDict(populate_by_name=True)
```

**Also update CasterBase** (Lines 11-25):

```python
class CasterBase(BaseModel):
    """Base schema with common caster fields (camelCase support)."""

    caster_name: str = Field(..., min_length=1, max_length=200, alias="casterName")
    caster_bio: str = Field(..., min_length=1, alias="casterBio")
    role: str = Field(..., pattern="^(host|guest)$")
    personality_traits: Optional[str] = Field(None, alias="personalityTraits")
    expertise_areas: Optional[list[str]] = Field(None, alias="expertiseAreas")
    voice_provider: str = Field(..., min_length=1, max_length=50, alias="voiceProvider")
    voice_filename: str = Field(..., min_length=1, max_length=200, alias="voiceFilename")
    voice_speed: int = Field(default=100, ge=50, le=200, alias="voiceSpeed")
    voice_pitch: int = Field(default=100, ge=50, le=200, alias="voicePitch")
    language_code: str = Field(default="en", min_length=2, max_length=10, alias="languageCode")
    is_active: bool = Field(default=True, alias="isActive")

    model_config = ConfigDict(populate_by_name=True)
```

---

## Update 7: CasterUpdateRequest (Admin API)

### File: `backend/app/schemas/caster.py`

**Location**: Lines 33-63

### Current Implementation

```python
class CasterUpdateRequest(BaseModel):
    """Schema for updating a caster. All fields optional."""

    caster_name: Optional[str] = Field(None, min_length=1, max_length=200)
    caster_bio: Optional[str] = Field(None, min_length=1)
    role: Optional[str] = Field(None, pattern="^(host|guest)$")
    personality_traits: Optional[str] = None
    expertise_areas: Optional[list[str]] = None
    voice_provider: Optional[str] = Field(None, min_length=1, max_length=50)
    voice_filename: Optional[str] = Field(None, min_length=1, max_length=200)
    voice_speed: Optional[int] = Field(None, ge=50, le=200)
    voice_pitch: Optional[int] = Field(None, ge=50, le=200)
    language_code: Optional[str] = Field(None, min_length=2, max_length=10)
    is_active: Optional[bool] = None
    podcast_id: Optional[int] = None

    model_config = ConfigDict(...)
```

### Required Changes

```python
class CasterUpdateRequest(BaseModel):
    """Schema for updating a caster with camelCase support. All fields optional."""

    caster_name: Optional[str] = Field(None, min_length=1, max_length=200, alias="casterName")
    caster_bio: Optional[str] = Field(None, min_length=1, alias="casterBio")
    role: Optional[str] = Field(None, pattern="^(host|guest)$")
    personality_traits: Optional[str] = Field(None, alias="personalityTraits")
    expertise_areas: Optional[list[str]] = Field(None, alias="expertiseAreas")
    voice_provider: Optional[str] = Field(None, min_length=1, max_length=50, alias="voiceProvider")
    voice_filename: Optional[str] = Field(None, min_length=1, max_length=200, alias="voiceFilename")
    voice_speed: Optional[int] = Field(None, ge=50, le=200, alias="voiceSpeed")
    voice_pitch: Optional[int] = Field(None, ge=50, le=200, alias="voicePitch")
    language_code: Optional[str] = Field(None, min_length=2, max_length=10, alias="languageCode")
    is_active: Optional[bool] = Field(None, alias="isActive")
    podcast_id: Optional[int] = Field(None, alias="podcastId")

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "isActive": False,
                "voicePitch": 85
            }
        }
    )
```

---

## Update 8: FastAPI Response Serialization

### Important: Update All Endpoint Returns

**CRITICAL**: When returning Pydantic models from FastAPI endpoints, use `by_alias=True` to ensure camelCase output.

### Option 1: Configure globally in FastAPI app

```python
# backend/app/main.py or app/core/app.py

from fastapi import FastAPI
from fastapi.encoders import jsonable_encoder

app = FastAPI()

# Configure Pydantic to use aliases by default
from pydantic import ConfigDict
ConfigDict.model_dump_by_alias = True  # Global setting
```

### Option 2: Update response_model_by_alias in router

```python
# backend/app/api/v1/casters.py

router = APIRouter(prefix="/api/v1/casters", tags=["casters"])

@router.get(
    "/{caster_id}",
    response_model=CasterResponse,
    response_model_by_alias=True,  # ← Add this
    summary="Get caster",
)
async def get_caster(...) -> CasterResponse:
    # ...
```

### Option 3: Explicitly dump with aliases in return

```python
@router.get("/{caster_id}", response_model=CasterResponse)
async def get_caster(...):
    caster = await caster_service.get_caster(caster_id)
    if not caster:
        raise HTTPException(status_code=404, ...)

    # Explicitly convert to dict with aliases
    return CasterResponse.model_validate(caster).model_dump(by_alias=True)
```

**Recommendation**: Use **Option 2** for explicit control per endpoint.

---

## Complete File Changes

### File 1: `backend/app/api/v1/casters.py`

**Search for**: `class CasterResponse(BaseModel):`

**Replace entire class** with updated version (see Update 1 above)

**Search for**: `class CasterList(BaseModel):`

**Replace entire class** with updated version (see Update 2 above)

**Search for**: All `@router` decorators

**Add**: `response_model_by_alias=True` parameter to all decorators returning CasterResponse or CasterList

Example:
```python
@router.get(
    "/{caster_id}",
    response_model=CasterResponse,
    response_model_by_alias=True,  # ← Add this line
    summary="Get caster",
)
```

### File 2: `backend/app/schemas/caster_reference.py`

**Search for**: `class CasterReferenceSummary(BaseModel):`

**Replace entire class** with updated version (see Update 3)

**Search for**: `class CasterReferenceStatistics(BaseModel):`

**Replace entire class** with updated version (see Update 5)

### File 3: `backend/app/schemas/caster.py`

**Search for**: `class CasterBase(BaseModel):`

**Replace entire class** with updated version (see Update 6)

**Search for**: `class CasterUpdateRequest(BaseModel):`

**Replace entire class** with updated version (see Update 7)

---

## Testing Checklist

### Unit Tests

Create/update tests in `backend/tests/unit/schemas/`:

```python
# test_caster_schemas.py

def test_caster_response_camelcase_serialization():
    """Test CasterResponse serializes to camelCase."""
    from backend.app.api.v1.casters import CasterResponse
    from datetime import datetime

    response = CasterResponse(
        caster_id=1,
        caster_name="Alex Thompson",
        caster_bio="Tech journalist",
        role="host",
        voice_speed=100,
        voice_pitch=100,
        language_code="en",
        is_active=True,
        created_date=datetime.now()
    )

    # Serialize with aliases (camelCase)
    json_data = response.model_dump(by_alias=True)

    # Verify camelCase output
    assert "casterId" in json_data
    assert "casterName" in json_data
    assert "casterBio" in json_data
    assert "voiceSpeed" in json_data
    assert "voicePitch" in json_data
    assert "languageCode" in json_data
    assert "isActive" in json_data
    assert "createdDate" in json_data

    # Verify values
    assert json_data["casterId"] == 1
    assert json_data["casterName"] == "Alex Thompson"


def test_caster_create_request_accepts_camelcase():
    """Test CasterCreateRequest accepts camelCase input."""
    from backend.app.schemas.caster import CasterCreateRequest

    # Client sends camelCase
    request_data = {
        "casterName": "Sarah Johnson",
        "casterBio": "Climate scientist",
        "role": "guest",
        "voiceProvider": "edge-tts",
        "voiceFilename": "sarah.wav",
        "voiceSpeed": 100,
        "voicePitch": 100,
        "languageCode": "en",
        "isActive": True,
        "podcastId": 42
    }

    # Pydantic should accept and convert
    request = CasterCreateRequest.model_validate(request_data)

    # Internal representation uses snake_case
    assert request.caster_name == "Sarah Johnson"
    assert request.voice_provider == "edge-tts"
    assert request.podcast_id == 42


def test_backward_compatibility_snake_case():
    """Test that snake_case input still works (backward compatibility)."""
    from backend.app.schemas.caster import CasterCreateRequest

    # Old client sends snake_case
    request_data = {
        "caster_name": "Sarah Johnson",
        "caster_bio": "Climate scientist",
        "role": "guest",
        "voice_provider": "edge-tts",
        "voice_filename": "sarah.wav",
        "voice_speed": 100,
        "voice_pitch": 100,
        "language_code": "en",
        "is_active": True,
        "podcast_id": 42
    }

    # Should still work (populate_by_name=True)
    request = CasterCreateRequest.model_validate(request_data)
    assert request.caster_name == "Sarah Johnson"
```

### Integration Tests

Update integration tests in `backend/tests/integration/api/`:

```python
# test_casters_api.py

async def test_list_casters_returns_camelcase(client, auth_headers):
    """Test GET /api/v1/casters returns camelCase."""
    response = await client.get("/api/v1/casters", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()

    # Check pagination fields are camelCase
    assert "items" in data
    assert "totalCount" in data  # Not total_count
    assert "page" in data
    assert "pageSize" in data     # Not page_size

    # Check item fields are camelCase
    if data["items"]:
        item = data["items"][0]
        assert "casterId" in item      # Not caster_id
        assert "casterName" in item    # Not caster_name
        assert "casterBio" in item     # Not caster_bio
        assert "voiceSpeed" in item    # Not voice_speed
        assert "isActive" in item      # Not is_active


async def test_create_caster_accepts_camelcase(client, admin_headers):
    """Test POST /api/v1/admin/casters accepts camelCase."""
    request_data = {
        "casterName": "Test Caster",
        "casterBio": "Test bio",
        "role": "host",
        "voiceProvider": "edge-tts",
        "voiceFilename": "test.wav",
        "voiceSpeed": 100,
        "voicePitch": 100,
        "languageCode": "en",
        "isActive": True,
        "podcastId": 1
    }

    response = await client.post(
        "/api/v1/admin/casters",
        json=request_data,
        headers=admin_headers
    )

    assert response.status_code == 201
    data = response.json()

    # Response should also be camelCase
    assert data["casterName"] == "Test Caster"
    assert data["voiceProvider"] == "edge-tts"
```

---

## Migration Steps

### Step 1: Update Schema Files

```bash
# 1. Edit backend/app/schemas/caster_reference.py
# - Update CasterReferenceSummary (11 fields)
# - Update CasterReferenceStatistics (3 fields)

# 2. Edit backend/app/schemas/caster.py
# - Update CasterBase (10 fields)
# - Update CasterCreateRequest (1 field)
# - Update CasterUpdateRequest (11 fields)

# 3. Edit backend/app/api/v1/casters.py
# - Update CasterResponse (14 fields)
# - Update CasterList (2 fields)
```

### Step 2: Add response_model_by_alias to Endpoints

```bash
# Edit all router decorators in:
# - backend/app/api/v1/casters.py
# - backend/app/api/v1/caster_references.py
# - backend/app/api/v1/admin/casters.py

# Add response_model_by_alias=True to each @router decorator
```

### Step 3: Run Tests

```bash
# Run unit tests
pytest backend/tests/unit/schemas/ -v

# Run integration tests
pytest backend/tests/integration/api/test_casters*.py -v

# Check coverage
pytest --cov=backend/app/schemas --cov=backend/app/api/v1 --cov-report=html
```

### Step 4: Manual API Testing

```bash
# Start backend
cd backend
uvicorn app.main:app --reload

# Test GET endpoint returns camelCase
curl http://localhost:8000/api/v1/casters | jq '.items[0] | keys'
# Should show: ["casterId", "casterName", "casterBio", ...]

# Test POST accepts camelCase
curl -X POST http://localhost:8000/api/v1/admin/casters \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "casterName": "Test Caster",
    "casterBio": "Bio",
    "role": "host",
    "voiceProvider": "edge-tts",
    "voiceFilename": "test.wav",
    "podcastId": 1
  }'
```

### Step 5: Validate Contract Compliance

```bash
# Validate OpenAPI contract still passes
openapi-spec-validator api-contracts/v1/casters-api.yaml

# Generate sample responses and verify camelCase
# (Use Swagger UI at http://localhost:8000/docs)
```

---

## Rollback Plan

If issues arise, rollback is simple:

1. **Revert schema changes**: Remove `Field(alias="...")` and `populate_by_name=True`
2. **Revert endpoint changes**: Remove `response_model_by_alias=True`
3. **Redeploy**: Backend returns to snake_case output

**No database changes required** - this is purely a serialization change.

---

## Summary

### Total Changes

- **3 files** to update
- **6 Pydantic models** to modify
- **~50 fields** to add aliases
- **~15 endpoints** to add `response_model_by_alias=True`

### Time Estimate

- Schema updates: 1 hour
- Endpoint updates: 30 minutes
- Testing: 1-2 hours
- **Total**: 2.5-3.5 hours

### Benefits

✅ Frontend receives camelCase as expected
✅ Contract compliance achieved
✅ Backward compatibility maintained (accepts both snake_case and camelCase)
✅ Internal code unchanged (still uses snake_case)
✅ Type safety improved (generated types match actual responses)

---

## Next Steps

After completing backend updates:

1. ✅ Validate contract: `openapi-spec-validator api-contracts/v1/casters-api.yaml`
2. ✅ Generate TypeScript types: `npx openapi-typescript api-contracts/v1/casters-api.yaml`
3. ✅ Update frontend to use generated types
4. ✅ Run full integration test suite
5. ✅ Deploy to staging for validation
6. ✅ Deploy to production

---

**Document End**

*This update plan ensures seamless transition to camelCase API responses while maintaining internal code consistency and backward compatibility.*
