# AI Agent Prompt: Update RSS Sources API Pydantic Models

**Contract**: `api-contracts/v1/rss-sources-api.yaml`
**Target Files**: 2 backend files (schemas + admin API)
**Task**: Add camelCase aliases to 5 Pydantic models (~27 fields)
**Standard**: OpenAPI contract uses camelCase, Pydantic internal uses snake_case

---

## Objective

Update the RSS Sources API Pydantic models to support camelCase field names (as defined in the OpenAPI contract) while maintaining internal snake_case for database compatibility.

**Key Requirements**:
- ✅ Add `Field(validation_alias=AliasChoices("camelCase", "snake_case"))` for request models
- ✅ Add `Field(serialization_alias="camelCase")` for response models
- ✅ Maintain backward compatibility (accepts both snake_case and camelCase during transition)
- ✅ Preserve all existing validation logic
- ✅ Update query parameters to accept camelCase
- ✅ Maintain all existing imports and dependencies

---

## Files to Update

### File 1: `backend/app/api/v1/rss_sources.py` (5 models, 27 fields)
### File 2: `backend/app/api/v1/admin/rss_sources.py` (query parameters update)

---

## Import Requirements

Ensure these imports are present in the schema file:

```python
from pydantic import BaseModel, Field, ConfigDict, AliasChoices
from typing import Optional
from datetime import datetime
```

---

## File 1: backend/app/api/v1/rss_sources.py

**Location**: `/home/user/podforger/backend/app/api/v1/rss_sources.py`

### Model 1.1: RSSSourceCreate (Request Schema)

**Changes Required**: Add dual input support with AliasChoices to 3 fields

**Updated Code**:
```python
from pydantic import Field, ConfigDict, AliasChoices

class RSSSourceCreate(BaseModel):
    """Request schema for creating RSS source.

    **Field Naming**: Accepts both camelCase (contract standard) and snake_case (legacy).
    All field aliases map frontend field names to backend database columns.

    **Contract Standard**: camelCase
    **Database Fields**: snake_case
    **Legacy Support**: snake_case accepted for backwards compatibility

    Field Mappings:
    - name (camelCase) → rss_name (database)
    - feedUrl (camelCase) / feed_url (legacy) → feed_url (database)
    - fetchIntervalMinutes (camelCase) / fetch_interval_minutes (legacy) → fetch_interval_minutes (database)
    - isActive (camelCase) / is_active (legacy) → is_active (database)
    """

    rss_name: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="RSS source name",
        alias="name",
        validation_alias="name",
    )

    feed_url: str = Field(
        ...,
        description="RSS feed URL (http/https only)",
        validation_alias=AliasChoices("feedUrl", "feed_url"),  # ✅ Accept both!
    )

    description: Optional[str] = Field(
        None,
        description="RSS source description"
    )

    category: Optional[str] = Field(
        None,
        max_length=100,
        description="Content category"
    )

    fetch_interval_minutes: int = Field(
        default=60,
        ge=15,
        le=1440,
        description="Fetch interval in minutes (15-1440)",
        validation_alias=AliasChoices("fetchIntervalMinutes", "fetch_interval_minutes"),  # ✅ Accept both!
    )

    is_active: bool = Field(
        default=True,
        description="Whether source is active",
        validation_alias=AliasChoices("isActive", "is_active"),  # ✅ Accept both!
    )

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                # ✅ Contract standard (camelCase)
                "name": "TechCrunch",
                "feedUrl": "https://techcrunch.com/feed/",
                "description": "Technology news and analysis",
                "category": "Technology",
                "fetchIntervalMinutes": 60,
                "isActive": True,
            }
        }
    )
```

**Fields Updated**: 3
- `feed_url` → accepts both `feedUrl` and `feed_url`
- `fetch_interval_minutes` → accepts both `fetchIntervalMinutes` and `fetch_interval_minutes`
- `is_active` → accepts both `isActive` and `is_active`

---

### Model 1.2: RSSSourceUpdate (Request Schema)

**Changes Required**: Add dual input support with AliasChoices to 3 fields

**Updated Code**:
```python
class RSSSourceUpdate(BaseModel):
    """Request schema for updating RSS source.

    **Field Naming**: Accepts both camelCase (contract standard) and snake_case (legacy).
    Supports partial updates - all fields optional.

    **Contract Standard**: camelCase
    **Legacy Support**: snake_case accepted for backwards compatibility
    """

    rss_name: Optional[str] = Field(
        None,
        min_length=1,
        max_length=200,
        alias="name",
        validation_alias="name",
    )

    feed_url: Optional[str] = Field(
        None,
        description="RSS feed URL (http/https only)",
        validation_alias=AliasChoices("feedUrl", "feed_url"),  # ✅ Accept both!
    )

    description: Optional[str] = None

    category: Optional[str] = Field(None, max_length=100)

    fetch_interval_minutes: Optional[int] = Field(
        None,
        ge=15,
        le=1440,
        validation_alias=AliasChoices("fetchIntervalMinutes", "fetch_interval_minutes"),  # ✅ Accept both!
    )

    is_active: Optional[bool] = Field(
        None,
        validation_alias=AliasChoices("isActive", "is_active"),  # ✅ Accept both!
    )

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                # ✅ Contract standard (camelCase)
                "name": "TechCrunch Updated",
                "description": "Updated description",
                "category": "Technology",
                "fetchIntervalMinutes": 120,
            }
        }
    )
```

**Fields Updated**: 3 (same as RSSSourceCreate)

---

### Model 1.3: RSSSourceResponse (Response Schema)

**Changes Required**: Add serialization_alias for camelCase output to 6 fields

**Updated Code**:
```python
class RSSSourceResponse(BaseModel):
    """Response schema for RSS source.

    **Output Format**: Always camelCase (contract standard)

    Maps database columns to camelCase field names:
    - rss_id (database) → id (output)
    - rss_name (database) → name (output)
    - feed_url (database) → feedUrl (output)
    - fetch_interval_minutes (database) → fetchIntervalMinutes (output)
    - is_active (database) → isActive (output)
    - last_fetched_date (database) → lastFetchedAt (output)
    - created_date (database) → createdAt (output)
    - updated_at (database) → updatedAt (output)
    """

    rss_id: int = Field(
        ...,
        alias="id",
        serialization_alias="id"
    )

    rss_name: str = Field(
        ...,
        alias="name",
        serialization_alias="name"
    )

    feed_url: str = Field(
        ...,
        serialization_alias="feedUrl"  # ✅ Always output camelCase
    )

    description: Optional[str] = None

    category: Optional[str] = None

    fetch_interval_minutes: int = Field(
        ...,
        serialization_alias="fetchIntervalMinutes"  # ✅ Always output camelCase
    )

    is_active: bool = Field(
        ...,
        serialization_alias="isActive"  # ✅ Always output camelCase
    )

    last_fetched_date: Optional[datetime] = Field(
        None,
        alias="last_fetched_at",
        serialization_alias="lastFetchedAt",  # ✅ Changed from last_fetched_at
    )

    created_date: datetime = Field(
        ...,
        alias="created_at",
        serialization_alias="createdAt",  # ✅ Changed from created_at
    )

    updated_at: datetime = Field(
        ...,
        serialization_alias="updatedAt"  # ✅ Always output camelCase
    )

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True
    )
```

**Fields Updated**: 6
- `feed_url` → `feedUrl`
- `fetch_interval_minutes` → `fetchIntervalMinutes`
- `is_active` → `isActive`
- `last_fetched_date` → `lastFetchedAt` (changed from `last_fetched_at`)
- `created_date` → `createdAt` (changed from `created_at`)
- `updated_at` → `updatedAt`

---

### Model 1.4: RSSSourceList (Pagination Response)

**Changes Required**: Add serialization_alias to 2 fields

**Updated Code**:
```python
class RSSSourceList(BaseModel):
    """Response schema for paginated RSS source list.

    **Output Format**: Always camelCase (contract standard)
    """

    items: list[RSSSourceResponse]

    total_count: int = Field(
        ...,
        serialization_alias="totalCount"  # ✅ camelCase output
    )

    page: int

    page_size: int = Field(
        ...,
        serialization_alias="pageSize"  # ✅ camelCase output
    )
```

**Fields Updated**: 2
- `total_count` → `totalCount`
- `page_size` → `pageSize`

---

### Model 1.5: ManualFetchResponse

**Changes Required**: Add serialization_alias to 1 field

**Updated Code**:
```python
class ManualFetchResponse(BaseModel):
    """Response schema for manual fetch trigger.

    **Output Format**: Always camelCase (contract standard)
    """

    task_id: int = Field(
        ...,
        serialization_alias="taskId"  # ✅ camelCase output
    )

    message: str
```

**Fields Updated**: 1
- `task_id` → `taskId`

---

**File 1 Summary**: 5 models updated, 15 fields with aliases

---

## File 2: backend/app/api/v1/admin/rss_sources.py

**Location**: `/home/user/podforger/backend/app/api/v1/admin/rss_sources.py`

### Update 2.1: Query Parameter Aliases

**Find the list_rss_sources function** (approximate lines 29-40) and update query parameters:

**Current Code**:
```python
async def list_rss_sources(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    sort_field: str = Query("created_date"),  # ❌ no alias
    sort_order: str = Query("DESC"),          # ❌ no alias
    q: Optional[str] = Query(None, description="Search query"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),  # ❌ no alias
    category: Optional[str] = Query(None, description="Filter by category"),
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
```

**Required Update**:
```python
async def list_rss_sources(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),

    # Accept camelCase (contract standard) with fallback to snake_case (legacy)
    sort_field: str = Query("created_date", alias="sortField"),  # ✅ add alias
    sort_order: str = Query("DESC", alias="sortOrder"),          # ✅ add alias

    q: Optional[str] = Query(None, description="Search query"),

    is_active: Optional[bool] = Query(
        None,
        alias="isActive",  # ✅ add alias
        description="Filter by active status (accepts isActive or is_active)"
    ),

    category: Optional[str] = Query(None, description="Filter by category"),

    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """List RSS sources with pagination, sorting, and filtering.

    **Query Parameters**: Accepts both camelCase (contract standard) and snake_case (legacy).

    Supports filtering by:
    - q: Search in name and feed_url
    - isActive / is_active: Filter by active status
    - category: Filter by category

    Supports sorting by:
    - sortField / sort_field: Field to sort by
    - sortOrder / sort_order: ASC or DESC
    """

    # ... rest of implementation
```

**Changes**: Add aliases to 3 query parameters
- `sort_field` → accepts `sortField` from frontend
- `sort_order` → accepts `sortOrder` from frontend
- `is_active` → accepts `isActive` from frontend

---

## Testing Requirements

After making the changes, verify that:

### 1. Import Check
```bash
cd /home/user/podforger/backend
python -c "from app.api.v1.rss_sources import RSSSourceCreate, RSSSourceUpdate, RSSSourceResponse, RSSSourceList, ManualFetchResponse; print('All imports successful')"
```

### 2. CamelCase Acceptance Test
```python
from app.api.v1.rss_sources import RSSSourceCreate, RSSSourceResponse

# Test RSSSourceCreate accepts camelCase
create_data = {
    "name": "TechCrunch",
    "feedUrl": "https://techcrunch.com/feed/",
    "description": "Technology news",
    "category": "Technology",
    "fetchIntervalMinutes": 60,
    "isActive": True,
}
source_create = RSSSourceCreate(**create_data)
assert source_create.feed_url == "https://techcrunch.com/feed/"
assert source_create.fetch_interval_minutes == 60
assert source_create.is_active is True
print("✅ RSSSourceCreate camelCase acceptance works")

# Test RSSSourceCreate accepts snake_case (legacy)
create_data_legacy = {
    "name": "TechCrunch",
    "feed_url": "https://techcrunch.com/feed/",
    "description": "Technology news",
    "category": "Technology",
    "fetch_interval_minutes": 60,
    "is_active": True,
}
source_create_legacy = RSSSourceCreate(**create_data_legacy)
assert source_create_legacy.feed_url == "https://techcrunch.com/feed/"
print("✅ RSSSourceCreate snake_case acceptance works (legacy)")
```

### 3. Serialization Test
```python
# Test camelCase serialization
from datetime import datetime

response_data = RSSSourceResponse(
    rss_id=123,
    rss_name="TechCrunch",
    feed_url="https://techcrunch.com/feed/",
    description="Technology news",
    category="Technology",
    fetch_interval_minutes=60,
    is_active=True,
    last_fetched_date=datetime(2025, 11, 14, 10, 30),
    created_date=datetime(2025, 11, 1, 8, 0),
    updated_at=datetime(2025, 11, 14, 9, 15),
)

serialized = response_data.model_dump(by_alias=True)
assert "feedUrl" in serialized
assert "fetchIntervalMinutes" in serialized
assert "isActive" in serialized
assert "lastFetchedAt" in serialized
assert "createdAt" in serialized
assert "updatedAt" in serialized
assert "feed_url" not in serialized  # snake_case should NOT appear
assert "fetch_interval_minutes" not in serialized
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
- ✅ Only add `validation_alias=AliasChoices(...)` for request models
- ✅ Only add `serialization_alias="camelCase"` for response models
- ✅ Only add `alias="camelCase"` to Query parameters
- ✅ Preserve all existing validation logic
- ✅ Keep all existing imports
- ✅ Maintain exact field order

---

## Summary of Changes

| File | Models Updated | Fields with Aliases | New Config |
|------|---------------|-------------------|------------|
| rss_sources.py | 5 | 15 | ✅ |
| admin/rss_sources.py | Query params | 3 | N/A |
| **TOTAL** | **5** | **18 fields** | **5 models** |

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
python -m pytest tests/integration/api/v1/test_rss_sources.py -v
```

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/rss-sources-api.yaml`
- **Backend Update Spec**: `docs/reports/contract-extraction/rss-sources-backend-updates.md`
- **Frontend Mismatches**: `docs/reports/contract-extraction/rss-sources-frontend-mismatches.md`

---

**Agent Instructions**: Read this entire document, then update the 2 files with the exact changes specified above. Preserve all existing code except where explicitly instructed to modify.
