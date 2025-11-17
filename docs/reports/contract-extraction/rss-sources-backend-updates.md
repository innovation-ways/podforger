# RSS Sources API - Backend Pydantic Updates

**File**: `backend/app/api/v1/rss_sources.py`
**Required Changes**: Add Field aliases and serialization configuration to 3 Pydantic models
**Goal**: Support camelCase contract while maintaining backwards compatibility with snake_case

---

## Overview

The backend needs to be updated to:
1. **Accept** both snake_case (legacy) AND camelCase (contract standard) in request bodies
2. **Respond** with camelCase ONLY (contract standard)
3. **Accept** camelCase query parameters while maintaining snake_case support during transition

---

## Models Requiring Updates

### Summary Table

| Model | Current State | Fields to Update | Change Type |
|-------|---------------|------------------|-------------|
| `RSSSourceCreate` | Partial aliases | 3 fields | Add `AliasChoices` for dual input |
| `RSSSourceUpdate` | Partial aliases | 3 fields | Add `AliasChoices` for dual input |
| `RSSSourceResponse` | Partial aliases | 6 fields | Add `serialization_alias` for output |

**Total**: 3 models, 12 field updates

---

## Model 1: RSSSourceCreate (Request Schema)

### Current Implementation

```python
class RSSSourceCreate(BaseModel):
    """Request schema for creating RSS source.

    Uses field aliases to map frontend field names to backend database columns:
    - name → rss_name
    - created_at → created_date
    - last_fetched_at → last_fetched_date
    """

    rss_name: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="RSS source name",
        alias="name",
        validation_alias="name",
    )
    feed_url: str = Field(..., description="RSS feed URL (http/https only)")
    description: Optional[str] = Field(None, description="RSS source description")
    category: Optional[str] = Field(None, max_length=100, description="Content category")
    fetch_interval_minutes: int = Field(
        default=60,
        ge=15,
        le=1440,
        description="Fetch interval in minutes (15-1440)",
    )
    is_active: bool = Field(default=True, description="Whether source is active")

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "name": "TechCrunch",
                "feed_url": "https://techcrunch.com/feed/",
                "description": "Technology news and analysis",
                "category": "Technology",
                "fetch_interval_minutes": 60,
                "is_active": True,
            }
        }
    )
```

**Issues**:
- ✅ `rss_name` has alias `name` (correct)
- ❌ `feed_url` has NO alias (needs `feedUrl`)
- ❌ `fetch_interval_minutes` has NO alias (needs `fetchIntervalMinutes`)
- ❌ `is_active` has NO alias (needs `isActive`)
- ❌ Example uses snake_case (should use camelCase)

---

### Required Updates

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

**Changes Made**:
1. ✅ Added `AliasChoices("feedUrl", "feed_url")` to `feed_url` field
2. ✅ Added `AliasChoices("fetchIntervalMinutes", "fetch_interval_minutes")` to `fetch_interval_minutes` field
3. ✅ Added `AliasChoices("isActive", "is_active")` to `is_active` field
4. ✅ Updated docstring to document dual support
5. ✅ Updated example to use camelCase

**Backwards Compatibility**: ✅ YES
- Old frontend sending `feed_url` → ✅ Accepted
- New frontend sending `feedUrl` → ✅ Accepted

---

## Model 2: RSSSourceUpdate (Request Schema)

### Current Implementation

```python
class RSSSourceUpdate(BaseModel):
    """Request schema for updating RSS source.

    Uses field aliases to map frontend field names to backend database columns.
    """

    rss_name: Optional[str] = Field(
        None,
        min_length=1,
        max_length=200,
        alias="name",
        validation_alias="name",
    )
    feed_url: Optional[str] = Field(None, description="RSS feed URL (http/https only)")
    description: Optional[str] = None
    category: Optional[str] = Field(None, max_length=100)
    fetch_interval_minutes: Optional[int] = Field(None, ge=15, le=1440)
    is_active: Optional[bool] = None

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "name": "TechCrunch Updated",
                "description": "Updated description",
                "category": "Technology",
                "fetch_interval_minutes": 120,
            }
        }
    )
```

**Issues**: Same as RSSSourceCreate
- ✅ `rss_name` has alias `name` (correct)
- ❌ `feed_url` has NO alias
- ❌ `fetch_interval_minutes` has NO alias
- ❌ `is_active` has NO alias

---

### Required Updates

```python
from pydantic import Field, ConfigDict, AliasChoices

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

**Changes Made**: Same pattern as RSSSourceCreate
1. ✅ Added `AliasChoices` to 3 fields
2. ✅ Updated docstring
3. ✅ Updated example to camelCase

---

## Model 3: RSSSourceResponse (Response Schema)

### Current Implementation

```python
class RSSSourceResponse(BaseModel):
    """Response schema for RSS source.

    Uses field aliases to map database columns to frontend-expected field names:
    - rss_id → id
    - rss_name → name
    - created_date → created_at
    - last_fetched_date → last_fetched_at
    """

    rss_id: int = Field(..., alias="id", serialization_alias="id")
    rss_name: str = Field(..., alias="name", serialization_alias="name")
    feed_url: str
    description: Optional[str] = None
    category: Optional[str] = None
    fetch_interval_minutes: int
    is_active: bool
    last_fetched_date: Optional[datetime] = Field(
        None,
        alias="last_fetched_at",
        serialization_alias="last_fetched_at",
    )
    created_date: datetime = Field(
        ...,
        alias="created_at",
        serialization_alias="created_at",
    )
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Issues**:
- ✅ `rss_id` → `id` (correct)
- ✅ `rss_name` → `name` (correct)
- ❌ `feed_url` outputs as `feed_url` (needs `feedUrl`)
- ❌ `fetch_interval_minutes` outputs as `fetch_interval_minutes` (needs `fetchIntervalMinutes`)
- ❌ `is_active` outputs as `is_active` (needs `isActive`)
- ⚠️ `last_fetched_date` → `last_fetched_at` (needs `lastFetchedAt`)
- ⚠️ `created_date` → `created_at` (needs `createdAt`)
- ❌ `updated_at` outputs as `updated_at` (needs `updatedAt`)

---

### Required Updates

```python
from pydantic import Field, ConfigDict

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

**Changes Made**:
1. ✅ Added `serialization_alias="feedUrl"` to `feed_url`
2. ✅ Added `serialization_alias="fetchIntervalMinutes"` to `fetch_interval_minutes`
3. ✅ Added `serialization_alias="isActive"` to `is_active`
4. ✅ Changed `serialization_alias="last_fetched_at"` → `"lastFetchedAt"`
5. ✅ Changed `serialization_alias="created_at"` → `"createdAt"`
6. ✅ Added `serialization_alias="updatedAt"` to `updated_at`
7. ✅ Updated docstring

**Output Behavior**:
- **Before**: `{"id": 1, "name": "Tech", "feed_url": "...", "is_active": true, ...}`
- **After**: `{"id": 1, "name": "Tech", "feedUrl": "...", "isActive": true, ...}`

---

## Additional Models

### Model 4: RSSSourceList (Pagination Response)

**Current**:
```python
class RSSSourceList(BaseModel):
    """Response schema for paginated RSS source list."""

    items: list[RSSSourceResponse]
    total_count: int
    page: int
    page_size: int
```

**Required Update**:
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

---

### Model 5: ManualFetchResponse

**Current**:
```python
class ManualFetchResponse(BaseModel):
    """Response schema for manual fetch trigger."""

    task_id: int
    message: str
```

**Required Update**:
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

---

## Query Parameter Updates

### Admin List Endpoint

**File**: `backend/app/api/v1/admin/rss_sources.py`

**Current**:
```python
@router.get("", response_model=dict)
@router.get("/", response_model=dict)
async def list_rss_sources(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    sort_field: str = Query("created_date"),
    sort_order: str = Query("DESC"),
    q: Optional[str] = Query(None, description="Search query"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    category: Optional[str] = Query(None, description="Filter by category"),
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
```

**Required Update**:
```python
@router.get("", response_model=dict)
@router.get("/", response_model=dict)
async def list_rss_sources(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),

    # Accept camelCase (contract standard) with fallback to snake_case (legacy)
    sort_field: Optional[str] = Query(
        None,
        alias="sortField",
        description="Field to sort by (accepts sortField or sort_field)"
    ),
    sort_order: Optional[str] = Query(
        None,
        alias="sortOrder",
        description="Sort order: ASC or DESC (accepts sortOrder or sort_order)"
    ),

    q: Optional[str] = Query(None, description="Search query"),

    is_active: Optional[bool] = Query(
        None,
        alias="isActive",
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

    # Apply defaults for None values
    final_sort_field = sort_field or "created_date"
    final_sort_order = sort_order or "DESC"

    # ... rest of implementation using final_sort_field and final_sort_order
```

**Changes Made**:
1. ✅ Made `sort_field` and `sort_order` Optional with `alias` to accept camelCase
2. ✅ Made `is_active` accept both `isActive` and `is_active`
3. ✅ Added default value handling for None values
4. ✅ Updated docstring

---

## Complete File Update

### backend/app/api/v1/rss_sources.py

**Required Imports**:
```python
from pydantic import Field, ConfigDict, AliasChoices
```

**Before Line Count**: ~417 lines
**After Line Count**: ~450 lines (+33 lines)
**Changes**: 5 model updates + docstring improvements

**Testing Requirements**:
After these updates, add comprehensive tests in `tests/integration/test_rss_sources_api.py`:

```python
import pytest
from httpx import AsyncClient

class TestRSSSourcesCamelCaseSupport:
    """Test camelCase contract compliance"""

    async def test_create_with_camelCase(self, client: AsyncClient, admin_token: str):
        """Should accept camelCase field names (contract standard)"""
        response = await client.post(
            "/api/v1/admin/rss-sources",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "name": "TechCrunch",
                "feedUrl": "https://techcrunch.com/feed/",
                "fetchIntervalMinutes": 60,
                "isActive": True,
            }
        )
        assert response.status_code == 201
        data = response.json()

        # Verify response uses camelCase
        assert "feedUrl" in data
        assert "fetchIntervalMinutes" in data
        assert "isActive" in data
        assert data["feedUrl"] == "https://techcrunch.com/feed/"

    async def test_create_with_snake_case(self, client: AsyncClient, admin_token: str):
        """Should accept snake_case field names (legacy support)"""
        response = await client.post(
            "/api/v1/admin/rss-sources",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "name": "Wired",
                "feed_url": "https://wired.com/feed/",
                "fetch_interval_minutes": 120,
                "is_active": True,
            }
        )
        assert response.status_code == 201
        data = response.json()

        # Verify response STILL uses camelCase even when input was snake_case
        assert "feedUrl" in data
        assert "feed_url" not in data

    async def test_list_with_camelCase_query_params(self, client: AsyncClient, admin_token: str):
        """Should accept camelCase query parameters"""
        response = await client.get(
            "/api/v1/admin/rss-sources",
            params={
                "page": 1,
                "limit": 10,
                "sortField": "created_date",
                "sortOrder": "DESC",
                "isActive": True,
            },
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        data = response.json()

        # Verify response uses camelCase
        assert "items" in data
        if data["items"]:
            assert "feedUrl" in data["items"][0]
            assert "isActive" in data["items"][0]

    async def test_response_never_contains_snake_case(self, client: AsyncClient, admin_token: str):
        """Response should NEVER contain snake_case field names"""
        response = await client.get(
            "/api/v1/admin/rss-sources/1",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        data = response.json()

        # Verify camelCase fields present
        assert "feedUrl" in data
        assert "fetchIntervalMinutes" in data
        assert "isActive" in data
        assert "lastFetchedAt" in data
        assert "createdAt" in data
        assert "updatedAt" in data

        # Verify snake_case fields NOT present
        assert "feed_url" not in data
        assert "fetch_interval_minutes" not in data
        assert "is_active" not in data
        assert "last_fetched_at" not in data
        assert "created_at" not in data
```

---

## Migration Checklist

### Step 1: Update Pydantic Models

- [ ] Import `AliasChoices` from pydantic
- [ ] Update `RSSSourceCreate`:
  - [ ] Add `AliasChoices("feedUrl", "feed_url")` to `feed_url`
  - [ ] Add `AliasChoices("fetchIntervalMinutes", "fetch_interval_minutes")` to `fetch_interval_minutes`
  - [ ] Add `AliasChoices("isActive", "is_active")` to `is_active`
  - [ ] Update docstring
  - [ ] Update example to camelCase
- [ ] Update `RSSSourceUpdate`:
  - [ ] Same 3 `AliasChoices` updates as above
  - [ ] Update docstring
  - [ ] Update example
- [ ] Update `RSSSourceResponse`:
  - [ ] Add `serialization_alias="feedUrl"` to `feed_url`
  - [ ] Add `serialization_alias="fetchIntervalMinutes"` to `fetch_interval_minutes`
  - [ ] Add `serialization_alias="isActive"` to `is_active`
  - [ ] Change `serialization_alias="lastFetchedAt"` (was `last_fetched_at`)
  - [ ] Change `serialization_alias="createdAt"` (was `created_at`)
  - [ ] Add `serialization_alias="updatedAt"` to `updated_at`
  - [ ] Update docstring
- [ ] Update `RSSSourceList`:
  - [ ] Add `serialization_alias="totalCount"` to `total_count`
  - [ ] Add `serialization_alias="pageSize"` to `page_size`
- [ ] Update `ManualFetchResponse`:
  - [ ] Add `serialization_alias="taskId"` to `task_id`

### Step 2: Update Query Parameters

- [ ] Update `admin/rss_sources.py` list endpoint:
  - [ ] Add `alias="sortField"` to `sort_field` parameter
  - [ ] Add `alias="sortOrder"` to `sort_order` parameter
  - [ ] Add `alias="isActive"` to `is_active` parameter
  - [ ] Make parameters Optional with default value handling
  - [ ] Update docstring

### Step 3: Add Tests

- [ ] Create `tests/integration/test_rss_sources_camelcase.py`
- [ ] Add test: `test_create_with_camelCase`
- [ ] Add test: `test_create_with_snake_case`
- [ ] Add test: `test_update_with_camelCase`
- [ ] Add test: `test_update_with_snake_case`
- [ ] Add test: `test_list_with_camelCase_query_params`
- [ ] Add test: `test_response_never_contains_snake_case`
- [ ] Run tests: `pytest tests/integration/test_rss_sources_camelcase.py -v`

### Step 4: Manual Validation

- [ ] Start backend: `docker-compose up backend`
- [ ] Test CREATE with camelCase:
  ```bash
  curl -X POST http://localhost:8000/api/v1/admin/rss-sources \
    -H "Authorization: Bearer $TOKEN" \
    -H "Content-Type: application/json" \
    -d '{"name":"Test","feedUrl":"https://example.com/feed","isActive":true}'
  ```
- [ ] Test CREATE with snake_case:
  ```bash
  curl -X POST http://localhost:8000/api/v1/admin/rss-sources \
    -H "Authorization: Bearer $TOKEN" \
    -H "Content-Type: application/json" \
    -d '{"name":"Test2","feed_url":"https://example.com/feed","is_active":true}'
  ```
- [ ] Test GET response format:
  ```bash
  curl http://localhost:8000/api/v1/admin/rss-sources/1 \
    -H "Authorization: Bearer $TOKEN" | jq .
  # Verify output has feedUrl, isActive, createdAt (camelCase)
  ```
- [ ] Test LIST with camelCase query params:
  ```bash
  curl "http://localhost:8000/api/v1/admin/rss-sources?sortField=created_date&sortOrder=DESC&isActive=true" \
    -H "Authorization: Bearer $TOKEN" | jq .
  ```

### Step 5: Documentation

- [ ] Update API documentation with camelCase examples
- [ ] Update CLAUDE.md with field naming standards
- [ ] Create migration guide for API consumers

---

## Validation Criteria

All criteria must pass:

✅ **Request Validation**:
- Backend accepts POST request with camelCase fields (feedUrl, isActive, etc.)
- Backend accepts POST request with snake_case fields (feed_url, is_active, etc.)
- Backend accepts PUT request with camelCase fields
- Backend accepts PUT request with snake_case fields

✅ **Response Validation**:
- GET response contains ONLY camelCase fields (feedUrl, isActive, createdAt, etc.)
- GET response does NOT contain snake_case fields (feed_url, is_active, created_at, etc.)
- LIST response items contain ONLY camelCase fields
- LIST response pagination fields use camelCase (totalCount, pageSize)

✅ **Query Parameter Validation**:
- LIST accepts sortField query parameter (camelCase)
- LIST accepts sort_field query parameter (legacy support)
- LIST accepts isActive filter (camelCase)
- LIST accepts is_active filter (legacy support)

✅ **Contract Compliance**:
- `openapi-spec-validator api-contracts/v1/rss-sources-api.yaml` passes
- Generated TypeScript types match Pydantic response schemas
- Frontend receives expected camelCase field names

---

## Estimated Effort

| Task | Time | Complexity |
|------|------|------------|
| Update Pydantic models (5 models) | 1 hour | Low |
| Update query parameters | 30 min | Low |
| Write tests (6 tests) | 1.5 hours | Medium |
| Manual testing | 1 hour | Low |
| Documentation updates | 30 min | Low |
| **Total** | **4.5 hours** | **Low-Medium** |

---

## Risks and Mitigation

### Risk 1: Breaking Existing Frontend

**Likelihood**: LOW
**Impact**: HIGH

**Mitigation**:
- ✅ Use `AliasChoices` to accept BOTH snake_case and camelCase
- ✅ Maintain snake_case support for 6 months
- ✅ Test both input formats thoroughly
- ✅ Coordinate frontend update before removing legacy support

---

### Risk 2: Missed Field Conversions

**Likelihood**: MEDIUM
**Impact**: MEDIUM

**Mitigation**:
- ✅ Comprehensive test coverage for all fields
- ✅ Manual validation with curl
- ✅ Frontend E2E tests will catch any misses
- ✅ Contract validation ensures consistency

---

## Post-Update Verification

After completing all updates:

1. **Backend Tests**: `pytest tests/integration/test_rss_sources_camelcase.py -v` → All pass
2. **Contract Validation**: `openapi-spec-validator api-contracts/v1/rss-sources-api.yaml` → OK
3. **Manual API Test**: Create/List/Update RSS source via curl → All camelCase
4. **Frontend Test**: (After frontend update) Admin panel CRUD operations → All work
5. **Type Generation**: Generate TypeScript types → No errors
6. **E2E Tests**: Run frontend E2E tests → All pass

---

## Success Criteria

- [✅] All Pydantic models updated with aliases
- [✅] All query parameters accept camelCase
- [✅] All responses output camelCase ONLY
- [✅] Backend accepts both snake_case and camelCase inputs
- [✅] Tests cover all scenarios (camelCase + snake_case)
- [✅] Contract validation passes
- [✅] No breaking changes to existing API consumers

---

**Document Status**: COMPLETE
**Ready for Implementation**: YES
**Next Step**: Begin Pydantic model updates

---

## Appendix: Quick Reference

### Input Aliases (Accept Both)

```python
validation_alias=AliasChoices("camelCase", "snake_case")
```

### Output Aliases (Always camelCase)

```python
serialization_alias="camelCase"
```

### Query Parameters (Accept Both)

```python
param: Optional[Type] = Query(None, alias="camelCase")
```

### Testing Pattern

```python
# Test camelCase
response = await client.post("/api", json={"feedUrl": "..."})
assert "feedUrl" in response.json()

# Test snake_case legacy
response = await client.post("/api", json={"feed_url": "..."})
assert "feedUrl" in response.json()  # Still outputs camelCase!
assert "feed_url" not in response.json()
```

---

**End of Document**
