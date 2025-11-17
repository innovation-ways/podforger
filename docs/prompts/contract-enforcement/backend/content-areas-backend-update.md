# AI Agent Prompt: Update Content Areas API Pydantic Models

**Contract**: `api-contracts/v1/content-areas-api.yaml`
**Target File**: 1 backend schema file
**Task**: Add camelCase aliases to 2 Pydantic models (6 fields)
**Standard**: OpenAPI contract uses camelCase, Pydantic internal uses snake_case

---

## Objective

Update the Content Areas API Pydantic models to support camelCase field names (as defined in the OpenAPI contract) while maintaining internal snake_case for database compatibility.

**Key Requirements**:
- ✅ Add `Field(alias="camelCase")` to all snake_case fields
- ✅ Add `model_config = ConfigDict(populate_by_name=True)` to all models
- ✅ Maintain backward compatibility (accepts both snake_case and camelCase)
- ✅ Preserve all existing validation logic
- ✅ Update model_config dictionary syntax to ConfigDict
- ✅ Maintain all existing imports and dependencies

---

## File to Update

### File 1: `backend/app/schemas/content_area.py` (2 models, 6 fields)

**Current Location**: `/home/user/podforger/backend/app/schemas/content_area.py`

---

## Import Requirements

Ensure these imports are present:

```python
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime
```

---

## Model Updates

### Model 1: ContentAreaBase

**Changes Required**: Add aliases to 3 fields

**Current Code** (lines 10-17):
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

**Updated Code**:
```python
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

**Fields Updated**: 3
- `icon_name` → accepts `iconName` OR `icon_name`
- `display_order` → accepts `displayOrder` OR `display_order`
- `is_active` → accepts `isActive` OR `is_active`

---

### Model 2: ContentAreaResponse

**Changes Required**: Add aliases to 3 fields, update model_config

**Current Code** (lines 20-26):
```python
class ContentAreaResponse(ContentAreaBase):
    """Response schema for content areas."""
    content_area_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
```

**Updated Code**:
```python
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

**Fields Updated**: 3
- `content_area_id` → serialized as `contentAreaId` to frontend
- `created_at` → serialized as `createdAt` to frontend
- `updated_at` → serialized as `updatedAt` to frontend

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

## Testing Requirements

After making the changes, verify that:

### 1. Import Check
```bash
cd /home/user/podforger/backend
python -c "from app.schemas.content_area import ContentAreaBase, ContentAreaResponse; print('All imports successful')"
```

### 2. CamelCase Acceptance Test
```python
from app.schemas.content_area import ContentAreaBase, ContentAreaResponse
from datetime import datetime

# Test ContentAreaBase accepts camelCase
base_data = {
    "name": "Technology",
    "slug": "technology",
    "description": "Tech news and innovation",
    "iconName": "computer",    # ✅ camelCase
    "displayOrder": 1,         # ✅ camelCase
    "isActive": True           # ✅ camelCase
}
content_area_base = ContentAreaBase(**base_data)
assert content_area_base.icon_name == "computer"
assert content_area_base.display_order == 1
assert content_area_base.is_active is True
print("✅ ContentAreaBase camelCase acceptance works")

# Test ContentAreaResponse accepts camelCase
response_data = {
    "contentAreaId": 1,        # ✅ camelCase
    "name": "Technology",
    "slug": "technology",
    "description": "Tech news",
    "iconName": "computer",
    "displayOrder": 1,
    "isActive": True,
    "createdAt": "2025-01-15T10:30:00Z",    # ✅ camelCase
    "updatedAt": "2025-01-15T10:30:00Z"     # ✅ camelCase
}
response = ContentAreaResponse(**response_data)
assert response.content_area_id == 1
assert response.icon_name == "computer"
print("✅ ContentAreaResponse camelCase acceptance works")
```

### 3. Serialization Test
```python
# Test camelCase serialization
serialized = response.model_dump(by_alias=True)
assert "contentAreaId" in serialized
assert "iconName" in serialized
assert "displayOrder" in serialized
assert "isActive" in serialized
assert "createdAt" in serialized
assert "updatedAt" in serialized
assert "content_area_id" not in serialized  # snake_case should NOT appear
print("✅ CamelCase serialization works")
```

---

## Critical Rules

**DO NOT**:
- ❌ Remove or modify existing field validators
- ❌ Change field types or constraints
- ❌ Remove existing methods
- ❌ Modify database field names
- ❌ Change default values
- ❌ Remove backward compatibility (populate_by_name=True is required)

**DO**:
- ✅ Only add `alias="camelCase"` parameters to Field()
- ✅ Only update `model_config` syntax
- ✅ Preserve all existing validation logic
- ✅ Keep all existing imports
- ✅ Maintain exact field order

---

## Summary of Changes

| File | Models Updated | Fields with Aliases | New Config |
|------|---------------|-------------------|------------|
| content_area.py | 2 | 6 | ✅ |
| **TOTAL** | **2** | **6 fields** | **2 models** |

---

## Expected Outcome

After applying these changes:

1. ✅ Backend accepts camelCase requests from frontend
2. ✅ Backend returns camelCase responses to frontend
3. ✅ Backend still accepts snake_case (backward compatibility)
4. ✅ Internal code still uses snake_case (database compatibility)
5. ✅ OpenAPI contract matches actual API behavior
6. ✅ TypeScript type generation will produce correct types
7. ✅ No breaking changes (dual support during migration)

---

## Validation Command

After making changes, run:
```bash
cd /home/user/podforger/backend
python -m pytest tests/unit/schemas/ -v -k content_area
python -m pytest tests/integration/api/v1/test_content_areas.py -v
```

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/content-areas-api.yaml`
- **Backend Update Spec**: `docs/reports/contract-extraction/content-areas-backend-updates.md`
- **Frontend Mismatches**: `docs/reports/contract-extraction/content-areas-frontend-mismatches.md`

---

**Agent Instructions**: Read this entire document, then update the schema file with the exact changes specified above. Preserve all existing code except where explicitly instructed to modify.
