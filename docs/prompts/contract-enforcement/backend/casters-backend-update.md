# AI Agent Prompt: Update Backend Pydantic Models for Casters API Contract Enforcement

**Contract**: `api-contracts/v1/casters-api.yaml`
**Generated Types**: `frontend/src/types/api/casters.generated.ts` (created by type-gen script)
**Reference**: `docs/reports/contract-extraction/casters-backend-updates.md`

---

## ⚠️ PREREQUISITES - READ THIS FIRST

**CRITICAL**: Before starting this task:

1. ✅ **Read the Contract**:
   - Location: `api-contracts/v1/casters-api.yaml`
   - Total endpoints: 13 (5 main + 3 references + 5 admin)
   - Total schemas: 8
   - Field naming: camelCase (enforced by contract)

2. ✅ **Understand Dual Naming Support**:
   - Backend currently uses **snake_case** only
   - Contract specifies **camelCase**
   - Frontend expects **camelCase**
   - Backend MUST accept BOTH during transition
   - Use Pydantic v2 Field(alias=...) for backward compatibility

3. ✅ **TypeScript Types Will Be Generated**:
   - Type generation script validates contract
   - Generated types use camelCase exclusively
   - Frontend will import and use generated types
   - Backend responses must match generated type structure

**If any prerequisite is NOT met, STOP and complete prerequisites first.**

---

## Executive Summary

**Objective**: Update Casters API Pydantic models to support camelCase field names via Pydantic Field aliases while maintaining backward compatibility with existing snake_case usage.

**Scope**:
- **3 backend files** to update
- **7 Pydantic models** requiring changes
- **~40 fields** needing camelCase aliases
- **Moderate complexity** - Standard CRUD operations with file uploads

**Impact**:
- 🔴 **CRITICAL**: CasterResponse (14 fields) - Used in all caster endpoints
- 🟠 **HIGH**: CasterCreateRequest, CasterUpdateRequest - Main CRUD operations
- 🟠 **HIGH**: CasterReferenceSummary (14 fields) - Public browsing endpoint
- 🟡 **MEDIUM**: Wrapper schemas (CasterList, etc.)
- 🟡 **MEDIUM**: Statistics schema

**Estimated Effort**: 1-1.5 hours
**Testing Required**: Unit tests + integration tests + contract validation

---

## Files to Update (3 files)

### File 1: `backend/app/api/v1/casters.py` (Priority: 🔴 CRITICAL)

**Why This File**: Contains CasterResponse and CasterList schemas used by main Casters API endpoints

**Models in This File**:
1. **CasterResponse** - 14 fields (all need serialization_alias)
2. **CasterList** - 2 fields (1 needs serialization_alias)

**Current Location**: Lines ~29-52 (CasterResponse)
**Estimated Changes**: 16 lines (14 Field updates + 1 ConfigDict update)

### File 2: `backend/app/schemas/caster.py` (Priority: 🟠 HIGH)

**Why This File**: Contains request schemas for caster creation and updates

**Models in This File**:
1. **CasterBase** - Base schema with 11 common fields
2. **CasterCreateRequest** - Inherits from CasterBase + 1 field (podcast_id)
3. **CasterUpdateRequest** - 12 optional fields for partial updates

**Current Location**: Lines 11-64
**Estimated Changes**: 24 lines (12 Field updates in CasterBase + 12 in CasterUpdateRequest + 2 ConfigDict updates)

### File 3: `backend/app/schemas/caster_reference.py` (Priority: 🟠 HIGH)

**Why This File**: Contains schemas for public caster reference browsing

**Models in This File**:
1. **CasterReferenceSummary** - 14 fields (all need serialization_alias)
2. **CasterReferenceListResponse** - Wrapper (minimal changes)
3. **CasterReferenceStatistics** - 4 fields (all need serialization_alias)

**Current Location**: Lines 12-48
**Estimated Changes**: 19 lines (14 + 4 Field updates + 1 ConfigDict update)

---

## Critical Field Name Changes Reference

### Caster Core Fields (14 fields - CasterResponse)

```python
# 🔴 CRITICAL - Used in all caster endpoints
caster_id → casterId
caster_name → casterName
caster_bio → casterBio
# role - already camelCase ✅

# Voice configuration (7 fields)
voice_file → voiceFile
voice_provider → voiceProvider
voice_filename → voiceFilename
voice_speed → voiceSpeed
voice_pitch → voicePitch

# Metadata (5 fields)
language_code → languageCode
personality_traits → personalityTraits
expertise_areas → expertiseAreas
is_active → isActive
created_date → createdDate
```

### Request Fields (CasterCreateRequest, CasterUpdateRequest)

```python
# From CasterBase (11 fields)
caster_name → casterName
caster_bio → casterBio
# role - already camelCase ✅
personality_traits → personalityTraits
expertise_areas → expertiseAreas
voice_provider → voiceProvider
voice_filename → voiceFilename
voice_speed → voiceSpeed
voice_pitch → voicePitch
language_code → languageCode
is_active → isActive

# Additional in CasterCreateRequest (1 field)
podcast_id → podcastId
```

### Caster Reference Fields (14 fields - CasterReferenceSummary)

```python
# Reference-specific fields
caster_ref_id → casterRefId
caster_name → casterName
voice_provider → voiceProvider
voice_model → voiceModel
voice_filename → voiceFilename
personality_traits → personalityTraits
speaking_style → speakingStyle
# bio - already camelCase ✅
# gender - already camelCase ✅
age_range → ageRange
# accent - already camelCase ✅
# language - already camelCase ✅
is_active → isActive
created_at → createdAt
updated_at → updatedAt
```

### Statistics Fields (4 fields - CasterReferenceStatistics)

```python
total_casters → totalCasters
active_casters → activeCasters
# languages - already camelCase ✅
voice_providers → voiceProviders
```

### Pagination/List Fields (CasterList)

```python
# items - already camelCase ✅
total_count → totalCount
# page - already camelCase ✅
page_size → pageSize
```

---

## Detailed Implementation Guide

### File 1: `backend/app/api/v1/casters.py` - CRITICAL

**Current State** (Lines ~29-47):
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

**Target State** (with serialization_alias):
```python
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime

class CasterResponse(BaseModel):
    """
    Response schema for caster.

    Returns caster data with camelCase field names for frontend compatibility.
    Backend ORM uses snake_case, Pydantic serializes to camelCase.
    """

    # ✅ Add serialization_alias to all snake_case fields
    caster_id: int = Field(..., serialization_alias="casterId")
    caster_name: str = Field(..., serialization_alias="casterName")
    caster_bio: str = Field(..., serialization_alias="casterBio")
    role: str  # ✅ Already camelCase
    voice_file: Optional[str] = Field(None, serialization_alias="voiceFile")
    voice_provider: Optional[str] = Field(None, serialization_alias="voiceProvider")
    voice_filename: Optional[str] = Field(None, serialization_alias="voiceFilename")
    voice_speed: int = Field(..., serialization_alias="voiceSpeed")
    voice_pitch: int = Field(..., serialization_alias="voicePitch")
    language_code: str = Field(..., serialization_alias="languageCode")
    personality_traits: Optional[str] = Field(None, serialization_alias="personalityTraits")
    expertise_areas: Optional[list[str]] = Field(None, serialization_alias="expertiseAreas")
    is_active: bool = Field(..., serialization_alias="isActive")
    created_date: datetime = Field(..., serialization_alias="createdDate")

    model_config = ConfigDict(from_attributes=True)
```

**Critical Notes**:
- ✅ **Response Schema**: Use `serialization_alias` (NOT `alias`)
- ✅ **DO NOT add populate_by_name**: Response schemas should NOT accept input
- ✅ **Field(..., serialization_alias=...)**: Required fields use `...`
- ✅ **Field(None, serialization_alias=...)**: Optional fields use `None` default
- ✅ **ConfigDict(from_attributes=True)**: Required for ORM mapping

---

### File 1 (continued): CasterList Schema

**Current State** (Lines ~50-55):
```python
class CasterList(BaseModel):
    """Response schema for paginated caster list."""

    items: list[CasterResponse]
    total_count: int
    page: int
    page_size: int
```

**Target State**:
```python
class CasterList(BaseModel):
    """Response schema for paginated caster list."""

    items: list[CasterResponse]  # ✅ Already camelCase
    total_count: int = Field(..., serialization_alias="totalCount")
    page: int  # ✅ Already camelCase
    page_size: int = Field(..., serialization_alias="pageSize")
```

**Changes**:
- Add `serialization_alias="totalCount"` to `total_count`
- Add `serialization_alias="pageSize"` to `page_size`

---

### File 2: `backend/app/schemas/caster.py` - HIGH PRIORITY

**Model 2.1: CasterBase** (Lines 11-24)

**Current State**:
```python
class CasterBase(BaseModel):
    """Base schema with common caster fields."""

    caster_name: str = Field(..., min_length=1, max_length=200, description="Caster display name")
    caster_bio: str = Field(..., min_length=1, description="Caster biography")
    role: str = Field(..., pattern="^(host|guest)$", description="Role: 'host' or 'guest'")
    personality_traits: Optional[str] = Field(None, description="Personality description")
    expertise_areas: Optional[list[str]] = Field(None, description="Array of expertise areas")
    voice_provider: str = Field(..., min_length=1, max_length=50, description="Voice provider")
    voice_filename: str = Field(..., min_length=1, max_length=200, description="Voice filename")
    voice_speed: int = Field(default=100, ge=50, le=200, description="Voice speed (50-200, 100=normal)")
    voice_pitch: int = Field(default=100, ge=50, le=200, description="Voice pitch (50-200, 100=normal)")
    language_code: str = Field(default="en", min_length=2, max_length=10, description="Language code")
    is_active: bool = Field(default=True, description="Active status")
```

**Target State** (with alias for requests):
```python
class CasterBase(BaseModel):
    """Base schema with common caster fields."""

    # ✅ Add alias to accept camelCase from frontend
    caster_name: str = Field(
        ...,
        alias="casterName",
        min_length=1,
        max_length=200,
        description="Caster display name"
    )
    caster_bio: str = Field(
        ...,
        alias="casterBio",
        min_length=1,
        description="Caster biography"
    )
    role: str = Field(..., pattern="^(host|guest)$", description="Role: 'host' or 'guest'")
    personality_traits: Optional[str] = Field(
        None,
        alias="personalityTraits",
        description="Personality description"
    )
    expertise_areas: Optional[list[str]] = Field(
        None,
        alias="expertiseAreas",
        description="Array of expertise areas"
    )
    voice_provider: str = Field(
        ...,
        alias="voiceProvider",
        min_length=1,
        max_length=50,
        description="Voice provider"
    )
    voice_filename: str = Field(
        ...,
        alias="voiceFilename",
        min_length=1,
        max_length=200,
        description="Voice filename"
    )
    voice_speed: int = Field(
        default=100,
        alias="voiceSpeed",
        ge=50,
        le=200,
        description="Voice speed (50-200, 100=normal)"
    )
    voice_pitch: int = Field(
        default=100,
        alias="voicePitch",
        ge=50,
        le=200,
        description="Voice pitch (50-200, 100=normal)"
    )
    language_code: str = Field(
        default="en",
        alias="languageCode",
        min_length=2,
        max_length=10,
        description="Language code"
    )
    is_active: bool = Field(default=True, alias="isActive", description="Active status")
```

**Critical Notes**:
- ✅ **Base Schema**: Used by both CasterCreateRequest and others
- ✅ **alias** (not serialization_alias): These are request schemas
- ✅ **Preserve all validation rules**: min_length, max_length, ge, le, pattern
- ✅ **Preserve descriptions**: Keep all field descriptions

---

**Model 2.2: CasterCreateRequest** (Lines 27-30)

**Current State**:
```python
class CasterCreateRequest(CasterBase):
    """Schema for creating a new caster."""

    podcast_id: int = Field(..., description="Podcast ID this caster belongs to")
```

**Target State**:
```python
class CasterCreateRequest(CasterBase):
    """Schema for creating a new caster."""

    podcast_id: int = Field(..., alias="podcastId", description="Podcast ID this caster belongs to")

    model_config = ConfigDict(populate_by_name=True)  # ✅ CRITICAL: Accept both naming conventions
```

**Critical Notes**:
- ✅ **Inherits from CasterBase**: Gets all 11 field aliases automatically
- ✅ **Add ConfigDict(populate_by_name=True)**: Accept BOTH snake_case AND camelCase
- ✅ **Add alias="podcastId"**: Only additional field beyond CasterBase

---

**Model 2.3: CasterUpdateRequest** (Lines 33-63)

**Current State**:
```python
class CasterUpdateRequest(BaseModel):
    """
    Schema for updating a caster.

    All fields are optional to support partial updates.
    Only provided fields will be updated.
    """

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

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "is_active": False,
                "voice_pitch": 85
            }
        }
    )
```

**Target State**:
```python
class CasterUpdateRequest(BaseModel):
    """
    Schema for updating a caster.

    All fields are optional to support partial updates.
    Only provided fields will be updated.
    """

    # ✅ Add alias to all fields for camelCase support
    caster_name: Optional[str] = Field(None, alias="casterName", min_length=1, max_length=200)
    caster_bio: Optional[str] = Field(None, alias="casterBio", min_length=1)
    role: Optional[str] = Field(None, pattern="^(host|guest)$")
    personality_traits: Optional[str] = Field(None, alias="personalityTraits")
    expertise_areas: Optional[list[str]] = Field(None, alias="expertiseAreas")
    voice_provider: Optional[str] = Field(None, alias="voiceProvider", min_length=1, max_length=50)
    voice_filename: Optional[str] = Field(None, alias="voiceFilename", min_length=1, max_length=200)
    voice_speed: Optional[int] = Field(None, alias="voiceSpeed", ge=50, le=200)
    voice_pitch: Optional[int] = Field(None, alias="voicePitch", ge=50, le=200)
    language_code: Optional[str] = Field(None, alias="languageCode", min_length=2, max_length=10)
    is_active: Optional[bool] = Field(None, alias="isActive")
    podcast_id: Optional[int] = Field(None, alias="podcastId")

    model_config = ConfigDict(
        populate_by_name=True,  # ✅ CRITICAL: Accept both naming conventions
        json_schema_extra={
            "example": {
                "isActive": False,  # ✅ Update example to camelCase
                "voicePitch": 85
            }
        }
    )
```

**Critical Notes**:
- ✅ **All fields Optional**: Supports partial updates
- ✅ **Field(None, alias=...)**: Use `None` default for optional fields
- ✅ **Add ConfigDict(populate_by_name=True)**: Required for requests
- ✅ **Update json_schema_extra example**: Use camelCase in example

---

### File 3: `backend/app/schemas/caster_reference.py` - HIGH PRIORITY

**Model 3.1: CasterReferenceSummary** (Lines 12-31)

**Current State**:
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

**Target State**:
```python
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime

class CasterReferenceSummary(BaseModel):
    """Schema for caster reference in list view."""

    # ✅ Add serialization_alias to all snake_case fields
    caster_ref_id: int = Field(..., serialization_alias="casterRefId")
    caster_name: str = Field(..., serialization_alias="casterName")
    voice_provider: str = Field(..., serialization_alias="voiceProvider")
    voice_model: str | None = Field(None, serialization_alias="voiceModel")
    voice_filename: str | None = Field(None, serialization_alias="voiceFilename")
    personality_traits: str | None = Field(None, serialization_alias="personalityTraits")
    speaking_style: str | None = Field(None, serialization_alias="speakingStyle")
    bio: str | None = None  # ✅ Already camelCase
    gender: str | None = None  # ✅ Already camelCase
    age_range: str | None = Field(None, serialization_alias="ageRange")
    accent: str | None = None  # ✅ Already camelCase
    language: str  # ✅ Already camelCase
    is_active: bool = Field(..., serialization_alias="isActive")
    created_at: datetime = Field(..., serialization_alias="createdAt")
    updated_at: datetime = Field(..., serialization_alias="updatedAt")

    model_config = ConfigDict(from_attributes=True)
```

**Critical Notes**:
- ✅ **Response Schema**: Use `serialization_alias`
- ✅ **DO NOT add populate_by_name**: This is a response schema
- ✅ **ConfigDict(from_attributes=True)**: Required for ORM mapping
- ✅ **Fields already camelCase**: bio, gender, accent, language - no alias needed

---

**Model 3.2: CasterReferenceListResponse** (Lines 34-38)

**Current State**:
```python
class CasterReferenceListResponse(BaseModel):
    """Schema for paginated caster reference list."""

    items: list[CasterReferenceSummary]
    total: int
```

**Target State**:
```python
class CasterReferenceListResponse(BaseModel):
    """Schema for paginated caster reference list."""

    items: list[CasterReferenceSummary]  # ✅ Already camelCase
    total: int  # ✅ Already camelCase
```

**Changes**: None needed - both fields already camelCase

---

**Model 3.3: CasterReferenceStatistics** (Lines 41-48)

**Current State**:
```python
class CasterReferenceStatistics(BaseModel):
    """Schema for caster reference statistics."""

    total_casters: int = Field(..., description="Total number of caster references")
    active_casters: int = Field(..., description="Number of active casters")
    languages: list[str] = Field(..., description="Available languages")
    voice_providers: list[str] = Field(..., description="Available voice providers")
```

**Target State**:
```python
class CasterReferenceStatistics(BaseModel):
    """Schema for caster reference statistics."""

    total_casters: int = Field(..., serialization_alias="totalCasters", description="Total number of caster references")
    active_casters: int = Field(..., serialization_alias="activeCasters", description="Number of active casters")
    languages: list[str] = Field(..., description="Available languages")  # ✅ Already camelCase
    voice_providers: list[str] = Field(..., serialization_alias="voiceProviders", description="Available voice providers")
```

**Changes**:
- Add `serialization_alias="totalCasters"` to `total_casters`
- Add `serialization_alias="activeCasters"` to `active_casters`
- Add `serialization_alias="voiceProviders"` to `voice_providers`

---

## Testing Requirements

### Phase 1: Backend Validation

```bash
# Navigate to backend directory
cd backend

# Run type checking
mypy app/api/v1/casters.py app/schemas/caster.py app/schemas/caster_reference.py

# Expected: 0 errors

# Run linter
ruff check app/api/v1/casters.py app/schemas/caster.py app/schemas/caster_reference.py

# Expected: 0 errors
```

### Phase 2: Contract Validation

```bash
# Validate OpenAPI contract
npx @apidevtools/swagger-cli validate api-contracts/v1/casters-api.yaml

# Expected: Contract is valid
```

### Phase 3: Unit Tests

```bash
# Run caster-related unit tests
cd backend
pytest tests/unit/schemas/test_caster_schemas.py -v

# Expected: All tests pass
```

**Example Unit Test**:
```python
# tests/unit/schemas/test_caster_schemas.py
import pytest
from app.schemas.caster import CasterCreateRequest, CasterUpdateRequest

def test_caster_create_accepts_camelcase():
    """CasterCreateRequest should accept camelCase field names."""
    data = {
        "casterName": "Alex Thompson",
        "casterBio": "Tech journalist",
        "role": "host",
        "voiceProvider": "edge-tts",
        "voiceFilename": "en-US-GuyNeural.wav",
        "voiceSpeed": 100,
        "voicePitch": 100,
        "languageCode": "en",
        "isActive": True,
        "podcastId": 123
    }

    caster = CasterCreateRequest(**data)
    assert caster.caster_name == "Alex Thompson"
    assert caster.podcast_id == 123

def test_caster_create_accepts_snake_case():
    """CasterCreateRequest should still accept snake_case (backward compatibility)."""
    data = {
        "caster_name": "Alex Thompson",
        "caster_bio": "Tech journalist",
        "role": "host",
        "voice_provider": "edge-tts",
        "voice_filename": "en-US-GuyNeural.wav",
        "voice_speed": 100,
        "voice_pitch": 100,
        "language_code": "en",
        "is_active": True,
        "podcast_id": 123
    }

    caster = CasterCreateRequest(**data)
    assert caster.caster_name == "Alex Thompson"
    assert caster.podcast_id == 123
```

### Phase 4: Integration Tests

```bash
# Run integration tests for casters API
cd backend
pytest tests/integration/api/v1/test_casters.py -v

# Expected: All tests pass
```

**Example Integration Test**:
```python
# tests/integration/api/v1/test_casters.py
import pytest
from fastapi.testclient import TestClient

def test_create_caster_returns_camelcase(client: TestClient, auth_headers: dict):
    """POST /api/v1/admin/casters should return camelCase response."""
    response = client.post(
        "/api/v1/admin/casters",
        headers=auth_headers,
        json={
            "casterName": "Sarah Johnson",
            "casterBio": "Climate scientist",
            "role": "guest",
            "voiceProvider": "edge-tts",
            "voiceFilename": "en-US-JennyNeural.wav",
            "voiceSpeed": 100,
            "voicePitch": 100,
            "languageCode": "en",
            "isActive": True,
            "podcastId": 42
        }
    )

    assert response.status_code == 201
    data = response.json()

    # ✅ Verify camelCase field names in response
    assert "casterId" in data
    assert "casterName" in data
    assert data["casterName"] == "Sarah Johnson"
    assert "voiceProvider" in data
    assert "languageCode" in data

    # ❌ Verify snake_case fields NOT in response
    assert "caster_id" not in data
    assert "caster_name" not in data
```

### Phase 5: API Endpoint Testing

```bash
# Test caster creation with camelCase
curl -X POST http://localhost:8000/api/v1/admin/casters \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${TOKEN}" \
  -d '{
    "casterName": "Morgan Rivers",
    "casterBio": "Podcast host",
    "role": "host",
    "voiceProvider": "edge-tts",
    "voiceFilename": "en-US-AriaNeural.wav",
    "voiceSpeed": 100,
    "voicePitch": 100,
    "languageCode": "en",
    "isActive": true,
    "podcastId": 1
  }'

# Expected response (camelCase):
# {
#   "casterId": 1,
#   "casterName": "Morgan Rivers",
#   "casterBio": "Podcast host",
#   "role": "host",
#   "voiceFile": null,
#   "voiceProvider": "edge-tts",
#   "voiceFilename": "en-US-AriaNeural.wav",
#   "voiceSpeed": 100,
#   "voicePitch": 100,
#   "languageCode": "en",
#   "personalityTraits": null,
#   "expertiseAreas": null,
#   "isActive": true,
#   "createdDate": "2025-11-14T10:30:00Z"
# }
```

---

## DO's and DON'Ts

### ✅ DO:

1. **Use serialization_alias for Response Schemas**:
   ```python
   # CasterResponse (output only)
   caster_id: int = Field(..., serialization_alias="casterId")
   ```

2. **Use alias for Request Schemas**:
   ```python
   # CasterCreateRequest (input)
   caster_name: str = Field(..., alias="casterName")
   ```

3. **Add populate_by_name to Request Schemas**:
   ```python
   class CasterCreateRequest(CasterBase):
       model_config = ConfigDict(populate_by_name=True)
   ```

4. **Preserve All Validation Rules**:
   ```python
   caster_name: str = Field(
       ...,
       alias="casterName",
       min_length=1,  # ✅ Keep
       max_length=200,  # ✅ Keep
       description="Caster display name"  # ✅ Keep
   )
   ```

5. **Update Examples to camelCase**:
   ```python
   model_config = ConfigDict(
       json_schema_extra={
           "example": {
               "isActive": False,  # ✅ camelCase
               "voicePitch": 85
           }
       }
   )
   ```

### ❌ DON'T:

1. **Don't add populate_by_name to Response Schemas**:
   ```python
   # ❌ WRONG
   class CasterResponse(BaseModel):
       model_config = ConfigDict(
           from_attributes=True,
           populate_by_name=True  # ❌ Response schemas should not accept input
       )
   ```

2. **Don't use alias in Response Schemas**:
   ```python
   # ❌ WRONG - Use serialization_alias instead
   class CasterResponse(BaseModel):
       caster_id: int = Field(..., alias="casterId")  # ❌ Wrong for responses
   ```

3. **Don't use serialization_alias in Request Schemas**:
   ```python
   # ❌ WRONG - Use alias instead
   class CasterCreateRequest(BaseModel):
       caster_name: str = Field(..., serialization_alias="casterName")  # ❌ Wrong for requests
   ```

4. **Don't remove validation rules**:
   ```python
   # ❌ WRONG
   voice_speed: int = Field(..., alias="voiceSpeed")  # ❌ Missing ge=50, le=200
   ```

5. **Don't mix naming conventions in examples**:
   ```python
   # ❌ WRONG
   json_schema_extra={
       "example": {
           "is_active": False,  # ❌ snake_case
           "voicePitch": 85  # ✅ camelCase - inconsistent!
       }
   }
   ```

---

## Summary of Changes

| File | Models | Fields Updated | ConfigDict Changes |
|------|--------|----------------|-------------------|
| `api/v1/casters.py` | 2 | 16 | 0 (already has from_attributes) |
| `schemas/caster.py` | 3 | 24 | 2 (add populate_by_name) |
| `schemas/caster_reference.py` | 3 | 18 | 1 (update to ConfigDict) |
| **Total** | **8** | **58** | **3** |

**Breakdown**:
- **Response schemas** (3): 44 fields with `serialization_alias`
- **Request schemas** (2): 14 fields with `alias`
- **ConfigDict updates**: 3 total (2 for populate_by_name, 1 for from_attributes upgrade)

---

## Validation Checklist

Before marking this task as complete, verify:

- [ ] All 3 files updated
- [ ] All 8 models have correct alias/serialization_alias patterns
- [ ] Response schemas use `serialization_alias` only
- [ ] Request schemas use `alias` + `populate_by_name=True`
- [ ] All validation rules preserved (min_length, max_length, ge, le, pattern)
- [ ] All field descriptions preserved
- [ ] ConfigDict properly configured for each schema type
- [ ] mypy type checking passes (0 errors)
- [ ] ruff linting passes (0 errors)
- [ ] Contract validation passes
- [ ] Unit tests pass
- [ ] Integration tests pass
- [ ] API endpoints return camelCase responses
- [ ] API endpoints accept both camelCase and snake_case requests

---

## Rollback Procedure

If issues arise after deployment:

1. **Identify the Issue**:
   ```bash
   # Check API logs for errors
   docker logs podforger-backend

   # Check error messages
   grep "pydantic" logs/backend.log
   ```

2. **Immediate Rollback**:
   ```bash
   # Revert the commit
   git revert HEAD

   # Or restore from backup
   git checkout HEAD~1 -- backend/app/schemas/caster.py
   git checkout HEAD~1 -- backend/app/schemas/caster_reference.py
   git checkout HEAD~1 -- backend/app/api/v1/casters.py
   ```

3. **Verify Rollback**:
   ```bash
   # Restart backend
   docker-compose restart backend

   # Test endpoints
   curl http://localhost:8000/api/v1/casters
   ```

---

## Additional Notes

- **File Upload Handling**: Main Casters API uses multipart/form-data for file uploads, but admin API uses JSON
- **Voice File Field**: `voice_file` stores S3 URL, not the actual file content
- **Soft Delete**: DELETE endpoints set `is_active=false`, not hard delete
- **Public Endpoints**: Caster References endpoints do not require authentication
- **Admin Endpoints**: Require `system_admin` role

**Questions? Check**:
- Contract: `api-contracts/v1/casters-api.yaml`
- Frontend report: `docs/reports/contract-extraction/casters-frontend-mismatches.md`
- Type generation: `bash docs/prompts/contract-enforcement/commands/casters-type-gen.sh`
