# Content Areas API - Backend Pydantic Updates

**Generated**: 2025-11-14
**Purpose**: Update backend Pydantic models to support camelCase field names from frontend
**Contract Reference**: `api-contracts/v1/content-areas-api.yaml`

---

## Overview

This document provides step-by-step instructions to update backend Pydantic models to accept **camelCase field names** from the frontend while maintaining internal **snake_case** usage in Python code.

**Strategy**: Use Pydantic's `Field(alias="...")` to accept camelCase from API while keeping snake_case in database/code.

---

## Models Requiring Updates

### File: `backend/app/schemas/content_area.py`

**Total Models**: 2
**Fields Requiring Aliases**: 6

---

## Model 1: ContentAreaBase

### Current Implementation

**Location**: `backend/app/schemas/content_area.py:10-17`

```python
class ContentAreaBase(BaseModel):
    """Base schema for content areas."""
    name: str = Field(..., max_length=100)
    slug: str = Field(..., max_length=100)
    description: Optional[str] = None
    icon_name: Optional[str] = Field(None, max_length=50)
    display_order: int = Field(default=0)
    is_active: bool = Field(default=True)
```

### Required Updates

```python
from pydantic import BaseModel, ConfigDict, Field
from typing import Optional

class ContentAreaBase(BaseModel):
    """Base schema for content areas."""
    name: str = Field(..., max_length=100)
    slug: str = Field(..., max_length=100)
    description: Optional[str] = None

    # ✅ ADD ALIASES - Accept camelCase from frontend, use snake_case internally
    icon_name: Optional[str] = Field(
        None,
        max_length=50,
        alias="iconName"  # ✅ Accept iconName from frontend
    )

    display_order: int = Field(
        default=0,
        alias="displayOrder"  # ✅ Accept displayOrder from frontend
    )

    is_active: bool = Field(
        default=True,
        alias="isActive"  # ✅ Accept isActive from frontend
    )

    # ✅ REQUIRED: Enable both alias and field name
    model_config = ConfigDict(populate_by_name=True)
```

### Changes Summary

**Fields Modified**: 3
- `icon_name` → accepts `iconName` OR `icon_name`
- `display_order` → accepts `displayOrder` OR `display_order`
- `is_active` → accepts `isActive` OR `is_active`

**Added**:
- `model_config = ConfigDict(populate_by_name=True)` - Allows both naming conventions

---

## Model 2: ContentAreaResponse

### Current Implementation

**Location**: `backend/app/schemas/content_area.py:20-26`

```python
class ContentAreaResponse(ContentAreaBase):
    """Response schema for content areas."""
    content_area_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
```

### Required Updates

```python
from datetime import datetime

class ContentAreaResponse(ContentAreaBase):
    """Response schema for content areas."""

    # ✅ ADD ALIASES - Return camelCase to frontend
    content_area_id: int = Field(
        ...,
        alias="contentAreaId"  # ✅ Return as contentAreaId to frontend
    )

    created_at: datetime = Field(
        ...,
        alias="createdAt"  # ✅ Return as createdAt to frontend
    )

    updated_at: datetime = Field(
        ...,
        alias="updatedAt"  # ✅ Return as updatedAt to frontend
    )

    # ✅ UPDATE: Merge both configs
    model_config = ConfigDict(
        from_attributes=True,      # Convert from SQLAlchemy models
        populate_by_name=True       # Accept both camelCase and snake_case
    )
```

### Changes Summary

**Fields Modified**: 3
- `content_area_id` → serialized as `contentAreaId` to frontend
- `created_at` → serialized as `createdAt` to frontend
- `updated_at` → serialized as `updatedAt` to frontend

**Updated**:
- `model_config` - Added `populate_by_name=True`

---

## Complete Updated File

### File: `backend/app/schemas/content_area.py`

```python
"""
Content area schemas for API requests and responses.
"""

from pydantic import BaseModel, ConfigDict, Field
from typing import Optional
from datetime import datetime


class ContentAreaBase(BaseModel):
    """Base schema for content areas."""
    name: str = Field(..., max_length=100)
    slug: str = Field(..., max_length=100)
    description: Optional[str] = None

    icon_name: Optional[str] = Field(
        None,
        max_length=50,
        alias="iconName"
    )

    display_order: int = Field(
        default=0,
        alias="displayOrder"
    )

    is_active: bool = Field(
        default=True,
        alias="isActive"
    )

    model_config = ConfigDict(populate_by_name=True)


class ContentAreaResponse(ContentAreaBase):
    """Response schema for content areas."""

    content_area_id: int = Field(..., alias="contentAreaId")
    created_at: datetime = Field(..., alias="createdAt")
    updated_at: datetime = Field(..., alias="updatedAt")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True
    )
```

---

## Field Mapping Table

### All Field Conversions

| Python Field (snake_case) | JSON Field (camelCase) | Direction | Type |
|---------------------------|------------------------|-----------|------|
| `content_area_id` | `contentAreaId` | Response | int |
| `name` | `name` | Both | str |
| `slug` | `slug` | Both | str |
| `description` | `description` | Both | Optional[str] |
| `icon_name` | `iconName` | Both | Optional[str] |
| `display_order` | `displayOrder` | Both | int |
| `is_active` | `isActive` | Both | bool |
| `created_at` | `createdAt` | Response | datetime |
| `updated_at` | `updatedAt` | Response | datetime |

---

## Testing the Changes

### Test 1: Accept camelCase Input (Theoretical - No POST/PUT yet)

**Note**: Current API is read-only (GET only). This test is for when POST/PUT are added.

```python
# If POST endpoint is added later
import pytest
from app.schemas.content_area import ContentAreaBase

def test_accept_camelcase_input():
    """Should accept camelCase field names from frontend"""
    data = {
        "name": "Technology",
        "slug": "technology",
        "description": "Tech news",
        "iconName": "computer",        # ✅ camelCase
        "displayOrder": 1,             # ✅ camelCase
        "isActive": True               # ✅ camelCase
    }

    # Should not raise validation error
    content_area = ContentAreaBase(**data)

    # Internal representation uses snake_case
    assert content_area.icon_name == "computer"
    assert content_area.display_order == 1
    assert content_area.is_active == True
```

### Test 2: Accept snake_case Input (Backward Compatibility)

```python
def test_accept_snake_case_input():
    """Should still accept snake_case for backward compatibility"""
    data = {
        "name": "Technology",
        "slug": "technology",
        "description": "Tech news",
        "icon_name": "computer",       # ✅ snake_case
        "display_order": 1,            # ✅ snake_case
        "is_active": True              # ✅ snake_case
    }

    # Should not raise validation error
    content_area = ContentAreaBase(**data)
    assert content_area.icon_name == "computer"
```

### Test 3: Return camelCase Response

```python
from datetime import datetime

def test_return_camelcase_response():
    """Should serialize to camelCase for frontend"""
    from app.models.content_area import ContentArea

    # Create model instance (internal snake_case)
    db_content_area = ContentArea(
        content_area_id=1,
        name="Technology",
        slug="technology",
        description="Tech news",
        icon_name="computer",
        display_order=1,
        is_active=True,
        created_at=datetime(2025, 1, 15, 10, 30, 0),
        updated_at=datetime(2025, 1, 15, 10, 30, 0)
    )

    # Serialize to response schema
    response = ContentAreaResponse.from_orm(db_content_area)

    # When serialized to JSON, should use camelCase
    json_output = response.model_dump(by_alias=True)

    assert json_output == {
        "contentAreaId": 1,          # ✅ camelCase
        "name": "Technology",
        "slug": "technology",
        "description": "Tech news",
        "iconName": "computer",      # ✅ camelCase
        "displayOrder": 1,           # ✅ camelCase
        "isActive": True,            # ✅ camelCase
        "createdAt": "2025-01-15T10:30:00",  # ✅ camelCase
        "updatedAt": "2025-01-15T10:30:00"   # ✅ camelCase
    }
```

---

## API Endpoint Updates Required

### Current Endpoint (No Changes to Logic)

**File**: `backend/app/api/v1/content_areas.py:22-40`

```python
@router.get("", response_model=List[ContentAreaResponse])
async def get_content_areas(
    db: AsyncSession = Depends(get_db)
):
    """
    Get all active content areas ordered by display_order.

    Returns only active content areas for user selection.
    """
    stmt = (
        select(ContentArea)
        .where(ContentArea.is_active == True)
        .order_by(ContentArea.display_order, ContentArea.name)
    )

    result = await db.execute(stmt)
    content_areas = result.scalars().all()

    # ✅ No changes needed - Pydantic handles camelCase serialization
    return content_areas
```

**What Happens**:
1. FastAPI serializes using `ContentAreaResponse`
2. Pydantic sees `model_dump(by_alias=True)` (FastAPI default)
3. Returns JSON with camelCase field names
4. Frontend receives: `{ "contentAreaId": 1, "iconName": "computer", ... }`

**No Code Changes Required** - Just update the schema file!

---

## Validation

### Manual Testing

```bash
# Start backend
cd backend
poetry run uvicorn app.main:app --reload

# Test endpoint
curl http://localhost:8000/api/v1/admin/content-areas | jq

# Expected output (camelCase):
[
  {
    "contentAreaId": 1,
    "name": "Technology",
    "slug": "technology",
    "description": "Technology news...",
    "iconName": "computer",
    "displayOrder": 1,
    "isActive": true,
    "createdAt": "2025-01-15T10:30:00Z",
    "updatedAt": "2025-01-15T10:30:00Z"
  }
]
```

### Automated Testing

Add to `tests/unit/schemas/test_content_area.py`:

```python
import pytest
from datetime import datetime
from app.schemas.content_area import ContentAreaBase, ContentAreaResponse


class TestContentAreaBase:
    """Test ContentAreaBase schema with camelCase aliases"""

    def test_accepts_camelcase_fields(self):
        """Should accept camelCase field names"""
        data = {
            "name": "Technology",
            "slug": "technology",
            "iconName": "computer",
            "displayOrder": 1,
            "isActive": True
        }
        schema = ContentAreaBase(**data)
        assert schema.icon_name == "computer"
        assert schema.display_order == 1
        assert schema.is_active == True

    def test_accepts_snake_case_fields(self):
        """Should accept snake_case for backward compatibility"""
        data = {
            "name": "Technology",
            "slug": "technology",
            "icon_name": "computer",
            "display_order": 1,
            "is_active": True
        }
        schema = ContentAreaBase(**data)
        assert schema.icon_name == "computer"

    def test_serializes_to_camelcase(self):
        """Should serialize to camelCase when by_alias=True"""
        schema = ContentAreaBase(
            name="Technology",
            slug="technology",
            icon_name="computer",
            display_order=1,
            is_active=True
        )
        json_data = schema.model_dump(by_alias=True)

        assert "iconName" in json_data
        assert "displayOrder" in json_data
        assert "isActive" in json_data
        assert "icon_name" not in json_data  # snake_case not in output


class TestContentAreaResponse:
    """Test ContentAreaResponse schema"""

    def test_serializes_all_fields_to_camelcase(self):
        """Should serialize all fields to camelCase"""
        schema = ContentAreaResponse(
            content_area_id=1,
            name="Technology",
            slug="technology",
            description="Tech news",
            icon_name="computer",
            display_order=1,
            is_active=True,
            created_at=datetime(2025, 1, 15, 10, 30, 0),
            updated_at=datetime(2025, 1, 15, 10, 30, 0)
        )

        json_data = schema.model_dump(by_alias=True)

        # Check camelCase fields present
        assert json_data["contentAreaId"] == 1
        assert json_data["iconName"] == "computer"
        assert json_data["displayOrder"] == 1
        assert json_data["isActive"] == True
        assert "createdAt" in json_data
        assert "updatedAt" in json_data

        # Check snake_case fields NOT present
        assert "content_area_id" not in json_data
        assert "icon_name" not in json_data
        assert "display_order" not in json_data
```

Run tests:
```bash
pytest tests/unit/schemas/test_content_area.py -v
```

---

## Benefits of This Approach

### 1. ✅ Frontend Compatibility
- Frontend receives camelCase (JavaScript convention)
- No field name transformation needed in frontend

### 2. ✅ Backend Consistency
- Internal Python code still uses snake_case (PEP 8)
- Database columns still snake_case

### 3. ✅ Backward Compatibility
- Old code using snake_case still works
- No breaking changes to existing consumers

### 4. ✅ Contract Compliance
- OpenAPI contract uses camelCase
- Generated TypeScript types match exactly

### 5. ✅ Type Safety
- Pydantic validates both naming conventions
- Type hints work correctly

---

## Migration Checklist

- [ ] Backup current `backend/app/schemas/content_area.py`
- [ ] Update `ContentAreaBase` with Field aliases
- [ ] Update `ContentAreaResponse` with Field aliases
- [ ] Add `model_config = ConfigDict(populate_by_name=True)`
- [ ] Run existing tests to ensure no regressions
- [ ] Add new tests for camelCase acceptance
- [ ] Test API endpoint response format
- [ ] Verify camelCase in JSON response
- [ ] Update frontend to use camelCase (see Frontend Mismatch Report)
- [ ] Integration test: Frontend ↔ Backend communication

---

## Estimated Effort

| Task | Time | Difficulty |
|------|------|------------|
| Update Pydantic models | 10 min | Easy |
| Write tests | 15 min | Medium |
| Manual validation | 5 min | Easy |
| **Total** | **30 min** | **Easy** |

---

## Related Documents

- **OpenAPI Contract**: `api-contracts/v1/content-areas-api.yaml`
- **Frontend Mismatch Report**: `docs/reports/contract-extraction/content-areas-frontend-mismatches.md`
- **Current Schema**: `backend/app/schemas/content_area.py`
- **Model**: `backend/app/models/content_area.py` (no changes needed)

---

## Next Steps

1. ✅ Review this adaptation plan
2. 🔄 Apply Pydantic model updates
3. 🧪 Run tests
4. 🔍 Verify API response format
5. 🎨 Update frontend (see Frontend Mismatch Report)
6. ✅ Integration testing

---

**Document Status**: COMPLETE
**Implementation Status**: READY TO APPLY
**Breaking Changes**: None (backward compatible)
**Estimated Implementation Time**: 30 minutes
