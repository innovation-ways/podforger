# RSS Sources API - Frontend Compliance Report

**Generated**: 2025-11-14
**Contract**: `api-contracts/v1/rss-sources-api.yaml`
**Frontend Scanned**: `frontend/src/admin/`
**Status**: ❌ **CRITICAL FAILURES** - Extensive field name mismatches

---

## Executive Summary

**Contract Status**: ✅ Valid OpenAPI 3.0 specification
**Frontend Compliance**: ❌ **FAILING** - Extensive snake_case usage conflicts with camelCase contract

### Issue Statistics

- **Total Endpoints in Contract**: 14
- **Frontend Components Found**: 5 (List, Create, Edit, Show, Selector)
- **CRITICAL Issues (Field Name Mismatches)**: 8 fields
- **Affected Operations**: All CRUD operations (Create, Read, Update, Delete, List)
- **Severity**: 🔴 **CRITICAL** - Backend will reject all requests

### Current State Analysis

| Component | Fields Used | Case Convention | Contract Compliance |
|-----------|-------------|-----------------|---------------------|
| Backend DB | `rss_name`, `feed_url`, `created_date` | snake_case | N/A |
| Backend Aliases | `name`, `feed_url`, `created_at` | Mixed (shortened + snake_case) | ❌ Partial |
| Frontend | `name`, `feed_url`, `is_active` | snake_case | ❌ Failed |
| Contract | `name`, `feedUrl`, `isActive` | camelCase | ✅ Standard |

**Root Cause**: Frontend was built against backend's snake_case aliases, but contract standardizes to camelCase for modern API conventions.

---

## CRITICAL Issues (Field Name Mismatches)

### Issue 1: POST /api/v1/admin/rss-sources - snake_case in request body

**File**: `frontend/src/admin/resources/rssSources/RSSSourceCreate.tsx:9`

**Current Code**:
```typescript
<TextInput source="feed_url" label="Feed URL" ... />
<SelectInput source="fetch_interval_minutes" label="Fetch Frequency" ... />
<BooleanInput source="is_active" label="Active" ... />
```

**Generated Request Body** (snake_case):
```json
{
  "name": "TechCrunch",
  "feed_url": "https://techcrunch.com/feed/",
  "description": "Technology news",
  "category": "Technology",
  "fetch_interval_minutes": 60,
  "is_active": true
}
```

**Contract Expects** (camelCase):
```json
{
  "name": "TechCrunch",
  "feedUrl": "https://techcrunch.com/feed/",
  "description": "Technology news",
  "category": "Technology",
  "fetchIntervalMinutes": 60,
  "isActive": true
}
```

**Backend Impact**:
- Backend will receive `feed_url` but expect `feedUrl` → 400 Bad Request
- Missing required fields: `feedUrl`, `fetchIntervalMinutes`, `isActive`
- Extra unexpected fields: `feed_url`, `fetch_interval_minutes`, `is_active`

**Severity**: 🔴 CRITICAL
**Impact**: **Create operation completely broken**

---

### Issue 2: PUT /api/v1/admin/rss-sources/{id} - snake_case in update request

**File**: `frontend/src/admin/resources/rssSources/RSSSourceEdit.tsx:9`

**Current Code**:
```typescript
<TextInput source="feed_url" label="Feed URL" ... />
<SelectInput source="fetch_interval_minutes" label="Fetch Frequency" ... />
<BooleanInput source="is_active" label="Active" />
<DateTimeInput source="last_fetched_at" label="Last Fetched" disabled />
```

**Generated Request Body** (snake_case):
```json
{
  "name": "TechCrunch Updated",
  "feed_url": "https://techcrunch.com/feed/",
  "fetch_interval_minutes": 120,
  "is_active": true
}
```

**Contract Expects** (camelCase):
```json
{
  "name": "TechCrunch Updated",
  "feedUrl": "https://techcrunch.com/feed/",
  "fetchIntervalMinutes": 120,
  "isActive": true
}
```

**Severity**: 🔴 CRITICAL
**Impact**: **Update operation completely broken**

---

### Issue 3: GET /api/v1/admin/rss-sources - Response field mismatches

**File**: `frontend/src/admin/resources/rssSources/RSSSourceList.tsx:40-52`

**Current Code** (expects snake_case):
```typescript
<List filters={rssSourceFilters} sort={{ field: 'created_at', order: 'DESC' }}>
  <Datagrid rowClick="edit">
    <TextField source="id" />
    <TextField source="name" />
    <TextField source="feed_url" label="Feed URL" />
    <TextField source="category" />
    <BooleanField source="is_active" label="Active" />
    <FunctionField
      source="fetch_interval_minutes"
      label="Frequency"
      render={(record: any) => formatFrequency(record.fetch_interval_minutes)}
    />
    <DateField source="last_fetched_at" label="Last Fetched" showTime />
  </Datagrid>
</List>
```

**Contract Response Schema** (camelCase):
```yaml
RssSourceResponse:
  properties:
    id: integer
    name: string
    feedUrl: string              # ❌ Frontend expects feed_url
    category: string
    isActive: boolean             # ❌ Frontend expects is_active
    fetchIntervalMinutes: integer # ❌ Frontend expects fetch_interval_minutes
    lastFetchedAt: string         # ❌ Frontend expects last_fetched_at
    createdAt: string             # ❌ Frontend expects created_at
    updatedAt: string             # ❌ Frontend expects updated_at
```

**Backend Impact**:
- Frontend will receive: `{ id: 1, name: "Tech", feedUrl: "...", isActive: true, ... }`
- Frontend expects: `{ id: 1, name: "Tech", feed_url: "...", is_active: true, ... }`
- Result: **All fields except id, name, description, category will display as empty/undefined**

**Visual Impact**:
```
ID | Name        | Feed URL | Category   | Active | Frequency | Last Fetched
1  | TechCrunch  | [empty]  | Technology | [empty]| [empty]   | [empty]
```

**Severity**: 🔴 CRITICAL
**Impact**: **List displays incomplete data, UI appears broken**

---

### Issue 4: GET /api/v1/admin/rss-sources/{id} - Show view field mismatches

**File**: `frontend/src/admin/resources/rssSources/RSSSourceShow.tsx:16-29`

**Current Code** (expects snake_case):
```typescript
<TextField source="id" />
<TextField source="name" />
<TextField source="feed_url" label="Feed URL" />
<TextField source="description" />
<TextField source="category" />
<FunctionField
  source="fetch_interval_minutes"
  label="Fetch Frequency"
  render={(record: any) => formatFrequency(record.fetch_interval_minutes)}
/>
<BooleanField source="is_active" label="Active" />
<DateField source="last_fetched_at" label="Last Fetched" showTime />
<DateField source="created_at" label="Created" showTime />
<DateField source="updated_at" label="Updated" showTime />
```

**Severity**: 🔴 CRITICAL
**Impact**: **Show view displays incomplete data**

---

### Issue 5: Query Parameters - snake_case in filters and sorting

**File**: `frontend/src/admin/dataProvider.ts:80`

**Current Code**:
```typescript
const query = {
  page: page,
  limit: perPage,
  sort_field: convertSortField(resource, field),  // ❌ snake_case
  sort_order: order,                               // ❌ snake_case
  ...params.filter,
};
```

**Contract Expects** (camelCase query parameters):
```
/api/v1/admin/rss-sources?page=1&limit=10&sortField=createdAt&sortOrder=DESC
```

**Backend Impact**:
- Backend receives: `?sort_field=created_at&sort_order=DESC`
- Backend expects: `?sortField=createdAt&sortOrder=DESC`
- Result: Backend ignores sorting parameters, returns unsorted results

**Severity**: 🟠 HIGH
**Impact**: **Sorting broken, pagination may be affected**

---

### Issue 6: Filter Parameters - snake_case in filters

**File**: `frontend/src/admin/resources/rssSources/RSSSourceList.tsx:15-18`

**Current Code**:
```typescript
<SelectInput source="is_active" label="Active" ... />
<SelectInput source="fetch_interval_minutes" label="Frequency" ... />
```

**Generated Query**:
```
/api/v1/admin/rss-sources?is_active=true&fetch_interval_minutes=60
```

**Contract Expects**:
```
/api/v1/admin/rss-sources?isActive=true&fetchIntervalMinutes=60
```

**Severity**: 🟠 HIGH
**Impact**: **Filters don't work, users can't filter by active status or frequency**

---

### Issue 7: RSSSourceSelector component - Expects camelCase but receives snake_case

**File**: `frontend/src/admin/resources/podcasts/components/RSSSourceSelector.tsx:25`

**Current Code**:
```typescript
<SelectArrayInput
  optionText={(record) => `${record.name} (${record.feedUrl})`}
  helperText={helperText}
  fullWidth
/>
```

**Interesting Finding**: This component ALREADY uses camelCase (`record.feedUrl`)!
**Current Backend Response**: `feed_url`
**Result**: Selector displays: `"TechCrunch (undefined)"` instead of `"TechCrunch (https://...)"`

**Severity**: 🟠 HIGH
**Impact**: **RSS source selector shows incomplete information**

---

### Issue 8: DataProvider ID Field Mapping

**File**: `frontend/src/admin/dataProvider.ts:44-46`

**Current Code**:
```typescript
const idFieldMap: Record<string, string> = {
  'rss-sources': 'rss_id',  // Maps rss_id → id
  // ...
};
```

**Contract Uses**: `id` (already aliased in backend from `rss_id`)

**Status**: ✅ **CORRECT** - No change needed, backend already aliases `rss_id` to `id`

---

## Summary of All Field Mismatches

| Frontend Field | Contract Field | Operation Affected | Severity |
|----------------|----------------|-------------------|----------|
| `feed_url` | `feedUrl` | Create, Edit, List, Show | 🔴 CRITICAL |
| `fetch_interval_minutes` | `fetchIntervalMinutes` | Create, Edit, List, Show, Filter | 🔴 CRITICAL |
| `is_active` | `isActive` | Create, Edit, List, Show, Filter | 🔴 CRITICAL |
| `last_fetched_at` | `lastFetchedAt` | Edit, List, Show | 🔴 CRITICAL |
| `created_at` | `createdAt` | List, Show, Sort | 🔴 CRITICAL |
| `updated_at` | `updatedAt` | Show | 🔴 CRITICAL |
| `sort_field` | `sortField` | List (query param) | 🟠 HIGH |
| `sort_order` | `sortOrder` | List (query param) | 🟠 HIGH |

**Total CRITICAL**: 6 fields × multiple components = **~25 occurrences**
**Total HIGH**: 2 query parameters

---

## Impact Analysis

### Broken User Workflows

1. **Create RSS Source** ❌
   - User fills form → Submit → 400 Bad Request
   - Error: "Field 'feedUrl' required"
   - **Impact**: Cannot create new RSS sources

2. **Edit RSS Source** ❌
   - User edits form → Submit → 400 Bad Request
   - **Impact**: Cannot update existing RSS sources

3. **List RSS Sources** ⚠️
   - List loads but displays incomplete data
   - Feed URL, active status, frequency, dates all show as [empty]
   - **Impact**: Users see broken table, think system is broken

4. **Filter RSS Sources** ❌
   - User applies filters → No effect
   - **Impact**: Cannot filter by active status or frequency

5. **Sort RSS Sources** ❌
   - User clicks column header → No sorting
   - **Impact**: Cannot organize data

6. **View RSS Source Details** ⚠️
   - Details page loads but shows incomplete information
   - **Impact**: Users cannot see full source details

7. **RSS Source Selector** ⚠️
   - Shows "TechCrunch (undefined)" instead of "TechCrunch (https://techcrunch.com/feed/)"
   - **Impact**: Cannot identify which source to select

---

## Immediate Actions Required

### Option 1: Update Frontend to Use camelCase (RECOMMENDED)

**Pros**:
- ✅ Follows modern API conventions
- ✅ Matches contract standard
- ✅ Future-proof for type generation
- ✅ Consistent with industry best practices

**Cons**:
- ⚠️ Requires frontend changes (~30 occurrences)
- ⚠️ Must update all components

**Files to Update** (9 files):
1. `frontend/src/admin/resources/rssSources/RSSSourceCreate.tsx`
2. `frontend/src/admin/resources/rssSources/RSSSourceEdit.tsx`
3. `frontend/src/admin/resources/rssSources/RSSSourceList.tsx`
4. `frontend/src/admin/resources/rssSources/RSSSourceShow.tsx`
5. `frontend/src/admin/resources/podcasts/components/RSSSourceSelector.tsx`
6. `frontend/src/admin/dataProvider.ts` (query parameters only)
7. Any other components using RSS source fields

**Search-Replace Strategy**:
```bash
# Find all occurrences
rg "feed_url|fetch_interval_minutes|is_active|last_fetched_at|created_at|updated_at|sort_field|sort_order" frontend/src/admin/ --type ts --type tsx

# Replace patterns:
feed_url → feedUrl
fetch_interval_minutes → fetchIntervalMinutes
is_active → isActive
last_fetched_at → lastFetchedAt
created_at → createdAt
updated_at → updatedAt
sort_field → sortField
sort_order → sortOrder
```

---

### Option 2: Update Backend to Accept Both snake_case and camelCase (NOT RECOMMENDED)

**Approach**: Use Pydantic `Field(alias="...")` to accept both conventions

**Pros**:
- ✅ No frontend changes needed
- ✅ Backwards compatible

**Cons**:
- ❌ Violates contract standard (camelCase)
- ❌ Inconsistent API design
- ❌ Cannot use auto-generated TypeScript types
- ❌ Future maintenance burden
- ❌ Confusing for API consumers

**Not recommended** because it defeats the purpose of standardizing on camelCase.

---

### Option 3: Update Contract to Use snake_case (NOT RECOMMENDED)

**Approach**: Rewrite contract to match current frontend snake_case usage

**Pros**:
- ✅ Matches current frontend implementation

**Cons**:
- ❌ Violates modern API conventions
- ❌ Industry standard is camelCase for JSON APIs
- ❌ Inconsistent with other modern APIs (REST, GraphQL)
- ❌ Makes API less accessible to external consumers
- ❌ Harder to integrate with TypeScript/JavaScript tooling

**Not recommended** because snake_case in JSON is outdated convention.

---

## Recommended Solution: Frontend Update + Backend Adaptation

### Phase 1: Backend Adaptation (Support Both During Transition)

**Update Pydantic Models** to accept BOTH snake_case (legacy) and camelCase (standard):

```python
# backend/app/api/v1/rss_sources.py
from pydantic import Field, ConfigDict

class RSSSourceCreate(BaseModel):
    rss_name: str = Field(
        ...,
        alias="name",
        validation_alias="name",
    )
    feed_url: str = Field(
        ...,
        alias="feedUrl",
        validation_alias=AliasChoices("feedUrl", "feed_url"),  # Accept both!
    )
    fetch_interval_minutes: int = Field(
        default=60,
        alias="fetchIntervalMinutes",
        validation_alias=AliasChoices("fetchIntervalMinutes", "fetch_interval_minutes"),
    )
    is_active: bool = Field(
        default=True,
        alias="isActive",
        validation_alias=AliasChoices("isActive", "is_active"),
    )

    model_config = ConfigDict(populate_by_name=True)
```

**Response Models** (use serialization_alias for camelCase output):

```python
class RSSSourceResponse(BaseModel):
    rss_id: int = Field(..., alias="id", serialization_alias="id")
    rss_name: str = Field(..., alias="name", serialization_alias="name")
    feed_url: str = Field(..., serialization_alias="feedUrl")
    fetch_interval_minutes: int = Field(..., serialization_alias="fetchIntervalMinutes")
    is_active: bool = Field(..., serialization_alias="isActive")
    last_fetched_date: Optional[datetime] = Field(
        None,
        serialization_alias="lastFetchedAt",
    )
    created_date: datetime = Field(..., serialization_alias="createdAt")
    updated_at: datetime = Field(..., serialization_alias="updatedAt")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Benefits**:
- ✅ Backend accepts snake_case from old frontend (backwards compatible)
- ✅ Backend accepts camelCase from new frontend (contract compliant)
- ✅ Backend ALWAYS responds with camelCase (contract compliant)

---

### Phase 2: Frontend Update (Use camelCase)

**Update all 9 frontend files** to use camelCase:

**RSSSourceCreate.tsx**:
```typescript
// BEFORE:
<TextInput source="feed_url" label="Feed URL" ... />
<SelectInput source="fetch_interval_minutes" label="Fetch Frequency" ... />
<BooleanInput source="is_active" label="Active" ... />

// AFTER:
<TextInput source="feedUrl" label="Feed URL" ... />
<SelectInput source="fetchIntervalMinutes" label="Fetch Frequency" ... />
<BooleanInput source="isActive" label="Active" ... />
```

**RSSSourceList.tsx**:
```typescript
// BEFORE:
<List filters={rssSourceFilters} sort={{ field: 'created_at', order: 'DESC' }}>
  <TextField source="feed_url" label="Feed URL" />
  <BooleanField source="is_active" label="Active" />
  <FunctionField
    source="fetch_interval_minutes"
    render={(record: any) => formatFrequency(record.fetch_interval_minutes)}
  />
  <DateField source="last_fetched_at" label="Last Fetched" />

// AFTER:
<List filters={rssSourceFilters} sort={{ field: 'createdAt', order: 'DESC' }}>
  <TextField source="feedUrl" label="Feed URL" />
  <BooleanField source="isActive" label="Active" />
  <FunctionField
    source="fetchIntervalMinutes"
    render={(record: any) => formatFrequency(record.fetchIntervalMinutes)}
  />
  <DateField source="lastFetchedAt" label="Last Fetched" />
```

**dataProvider.ts** (query parameters):
```typescript
// BEFORE:
const query = {
  page: page,
  limit: perPage,
  sort_field: convertSortField(resource, field),
  sort_order: order,
  ...params.filter,
};

// AFTER:
const query = {
  page: page,
  limit: perPage,
  sortField: convertSortField(resource, field),
  sortOrder: order,
  ...params.filter,
};
```

**Update ID field mapping** (no change needed, already correct):
```typescript
const idFieldMap: Record<string, string> = {
  'rss-sources': 'rss_id',  // ✅ Keep as-is
  // ...
};
```

---

### Phase 3: Backend Query Parameter Updates

**Update admin RSS sources endpoint** to accept camelCase query params:

```python
# backend/app/api/v1/admin/rss_sources.py

@router.get("", response_model=dict)
@router.get("/", response_model=dict)
async def list_rss_sources(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    # Accept both snake_case and camelCase
    sort_field: Optional[str] = Query(None, alias="sortField"),
    sortField: Optional[str] = Query("created_date"),  # Default to database field
    sort_order: Optional[str] = Query(None, alias="sortOrder"),
    sortOrder: Optional[str] = Query("DESC"),
    q: Optional[str] = Query(None, description="Search query"),
    is_active: Optional[bool] = Query(None, alias="isActive"),
    isActive: Optional[bool] = Query(None),
    category: Optional[str] = Query(None),
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    # Use camelCase parameters if provided, fallback to snake_case
    final_sort_field = sortField or sort_field or "created_date"
    final_sort_order = sortOrder or sort_order or "DESC"
    final_is_active = isActive if isActive is not None else is_active

    # ... rest of implementation
```

---

## Type Generation Strategy

After frontend updates, generate TypeScript types from contract:

### Step 1: Install Type Generator

```bash
npm install --save-dev openapi-typescript
```

### Step 2: Generate Types

```bash
npx openapi-typescript api-contracts/v1/rss-sources-api.yaml -o frontend/src/types/api/rss-sources.generated.ts
```

### Step 3: Use Generated Types

**Before** (manual types):
```typescript
interface RSSSource {
  id: number;
  name: string;
  feed_url: string;  // ❌ snake_case
  // ... missing fields
}
```

**After** (generated types):
```typescript
import { components } from '@/types/api/rss-sources.generated';

type RSSSource = components['schemas']['RssSourceResponse'];

// Autocomplete works:
const source: RSSSource = {
  id: 1,
  name: "TechCrunch",
  feedUrl: "https://...",  // ✅ camelCase, autocomplete!
  fetchIntervalMinutes: 60, // ✅ Type-safe
  isActive: true,           // ✅ Cannot typo
  // ... all fields required by type
};
```

**Benefits**:
- ✅ Type safety: Catch mismatches at compile time
- ✅ Autocomplete: IDE suggests correct field names
- ✅ Single source of truth: Contract drives frontend types
- ✅ Automatic updates: Regenerate types when contract changes

---

## Testing Strategy

### Backend Testing

**Test Dual Input Support** (snake_case and camelCase):

```python
# tests/integration/test_rss_sources_api.py

async def test_create_rss_source_with_camelCase():
    """Should accept camelCase field names (contract standard)"""
    response = await client.post("/api/v1/admin/rss-sources", json={
        "name": "TechCrunch",
        "feedUrl": "https://techcrunch.com/feed/",
        "fetchIntervalMinutes": 60,
        "isActive": true
    })
    assert response.status_code == 201

async def test_create_rss_source_with_snake_case():
    """Should accept snake_case field names (legacy support)"""
    response = await client.post("/api/v1/admin/rss-sources", json={
        "name": "TechCrunch",
        "feed_url": "https://techcrunch.com/feed/",
        "fetch_interval_minutes": 60,
        "is_active": true
    })
    assert response.status_code == 201

async def test_response_always_camelCase():
    """Should ALWAYS respond with camelCase field names"""
    response = await client.get("/api/v1/admin/rss-sources/1")
    assert response.status_code == 200
    data = response.json()

    # Check camelCase fields present
    assert "feedUrl" in data
    assert "fetchIntervalMinutes" in data
    assert "isActive" in data
    assert "lastFetchedAt" in data
    assert "createdAt" in data
    assert "updatedAt" in data

    # Check snake_case fields NOT present
    assert "feed_url" not in data
    assert "fetch_interval_minutes" not in data
    assert "is_active" not in data
```

### Frontend Testing

**Test Field Names in Components**:

```typescript
// tests/e2e/specs/rss-sources.spec.ts

test('Create RSS source with camelCase fields', async ({ page }) => {
  await page.goto('/admin#/rss-sources/create');

  await page.fill('input[name="name"]', 'Test Source');
  await page.fill('input[name="feedUrl"]', 'https://example.com/feed');
  await page.selectOption('select[name="fetchIntervalMinutes"]', '60');

  // Intercept API request
  const requestPromise = page.waitForRequest(req =>
    req.url().includes('/api/v1/admin/rss-sources') &&
    req.method() === 'POST'
  );

  await page.click('button[type="submit"]');
  const request = await requestPromise;

  // Verify camelCase in request body
  const body = request.postDataJSON();
  expect(body.feedUrl).toBe('https://example.com/feed');
  expect(body.fetchIntervalMinutes).toBe(60);
  expect(body.isActive).toBe(true);
});

test('List shows RSS sources with camelCase fields', async ({ page }) => {
  await page.goto('/admin#/rss-sources');

  // Intercept API response
  const responsePromise = page.waitForResponse(resp =>
    resp.url().includes('/api/v1/admin/rss-sources') &&
    resp.status() === 200
  );

  const response = await responsePromise;
  const data = await response.json();

  // Verify camelCase in response
  expect(data.items[0].feedUrl).toBeDefined();
  expect(data.items[0].fetchIntervalMinutes).toBeDefined();
  expect(data.items[0].isActive).toBeDefined();

  // Verify display
  await expect(page.locator('table tbody tr:first-child td:nth-child(4)')).toContainText('https://');
});
```

---

## Migration Checklist

### Backend Tasks

- [ ] Update `RSSSourceCreate` schema with `AliasChoices` for dual input support
- [ ] Update `RSSSourceUpdate` schema with `AliasChoices` for dual input support
- [ ] Update `RSSSourceResponse` schema with `serialization_alias` for camelCase output
- [ ] Update query parameters in admin list endpoint
- [ ] Add tests for dual input support (camelCase + snake_case)
- [ ] Add tests for camelCase-only output
- [ ] Run backend tests: `pytest tests/integration/test_rss_sources_api.py`
- [ ] Verify with curl:
  ```bash
  curl -X POST http://localhost:8000/api/v1/admin/rss-sources \
    -H "Authorization: Bearer $TOKEN" \
    -H "Content-Type: application/json" \
    -d '{"name":"Test","feedUrl":"https://example.com/feed","isActive":true}'
  ```

### Frontend Tasks

- [ ] Update `RSSSourceCreate.tsx` - Change all field sources to camelCase
- [ ] Update `RSSSourceEdit.tsx` - Change all field sources to camelCase
- [ ] Update `RSSSourceList.tsx` - Change all field sources and sort field to camelCase
- [ ] Update `RSSSourceShow.tsx` - Change all field sources to camelCase
- [ ] Update `RSSSourceSelector.tsx` - Verify camelCase usage (already correct!)
- [ ] Update `dataProvider.ts` - Change query parameters to camelCase
- [ ] Update filter components - Change filter field names to camelCase
- [ ] Install openapi-typescript: `npm install --save-dev openapi-typescript`
- [ ] Generate types: `npx openapi-typescript api-contracts/v1/rss-sources-api.yaml -o frontend/src/types/api/rss-sources.generated.ts`
- [ ] Add type imports to components
- [ ] Add E2E tests for CRUD operations with camelCase
- [ ] Run frontend tests: `npm test`
- [ ] Manual testing in browser

### Validation Tasks

- [ ] Create RSS source via admin panel → Success
- [ ] Edit RSS source via admin panel → Success
- [ ] List RSS sources → All fields display correctly
- [ ] Filter by active status → Works
- [ ] Sort by created date → Works
- [ ] RSS source selector shows feed URLs → Shows URLs, not "undefined"
- [ ] Validate contract: `openapi-spec-validator api-contracts/v1/rss-sources-api.yaml`
- [ ] Check browser console → No errors
- [ ] Check backend logs → No field validation errors

---

## Post-Migration Cleanup

After successful migration and validation:

1. **Remove snake_case support from backend** (6 months after migration):
   - Remove `AliasChoices` from request schemas
   - Only accept camelCase inputs
   - Update contract to indicate snake_case is deprecated

2. **Update documentation**:
   - Update API docs with camelCase examples
   - Add migration guide for API consumers
   - Document field name standards in CLAUDE.md

3. **Apply to other APIs**:
   - Podcasts API
   - Episodes API
   - Casters API
   - LLM Configs API
   - Users API

---

## Conclusion

The RSS Sources API requires extensive frontend updates to comply with the camelCase contract standard. The recommended approach is a phased migration:

1. **Phase 1**: Backend accepts both snake_case and camelCase (backwards compatible)
2. **Phase 2**: Frontend updated to use camelCase (contract compliant)
3. **Phase 3**: Backend query parameters updated to accept camelCase
4. **Phase 4**: Validation and testing
5. **Phase 5**: Type generation and long-term maintenance

**Estimated Effort**:
- Backend updates: 2-3 hours
- Frontend updates: 3-4 hours
- Testing: 2-3 hours
- **Total: 7-10 hours**

**Risk**: MEDIUM - Requires coordination between backend and frontend, but phased approach minimizes risk

**Reward**: HIGH - Standardized API, type safety, better developer experience, contract-driven development

---

**Document Status**: COMPLETE
**Next Step**: Generate backend Pydantic update plan

---

## Appendix: Complete Field Mapping Reference

| Database Field | Backend Alias (Current) | Frontend (Current) | Contract (Target) | Status |
|----------------|-------------------------|-------------------|-------------------|---------|
| `rss_id` | `id` | `id` | `id` | ✅ OK |
| `rss_name` | `name` | `name` | `name` | ✅ OK |
| `feed_url` | `feed_url` | `feed_url` | `feedUrl` | ❌ MISMATCH |
| `description` | `description` | `description` | `description` | ✅ OK |
| `category` | `category` | `category` | `category` | ✅ OK |
| `fetch_interval_minutes` | `fetch_interval_minutes` | `fetch_interval_minutes` | `fetchIntervalMinutes` | ❌ MISMATCH |
| `is_active` | `is_active` | `is_active` | `isActive` | ❌ MISMATCH |
| `last_fetched_date` | `last_fetched_at` | `last_fetched_at` | `lastFetchedAt` | ❌ MISMATCH |
| `created_date` | `created_at` | `created_at` | `createdAt` | ❌ MISMATCH |
| `updated_at` | `updated_at` | `updated_at` | `updatedAt` | ❌ MISMATCH |

**Total Fields**: 10
**OK**: 4 (40%)
**Mismatches**: 6 (60%)

---

**End of Report**
