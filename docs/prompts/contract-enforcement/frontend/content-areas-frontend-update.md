# AI Agent Prompt: Update Frontend for Content Areas API Contract Compliance

**Contract**: `api-contracts/v1/content-areas-api.yaml`
**Generated Types**: `frontend/src/types/api/content-areas.generated.ts`
**Task**: Fix critical issues and use generated types
**Standard**: OpenAPI contract uses camelCase, frontend must match

---

## Objective

Fix critical integration issues preventing Content Areas API from working, and update frontend to use camelCase field names and auto-generated types from the OpenAPI contract.

**Key Requirements**:
- ✅ Register content-areas resource in React Admin
- ✅ Import and use generated types from `@/types/api/content-areas.generated`
- ✅ Fix API path mismatch (backend route configuration)
- ✅ Add ID field mapping in dataProvider
- ✅ Replace all `snake_case` field names with `camelCase`
- ✅ Remove manual type definitions (use generated types)
- ✅ Maintain all existing functionality

---

## Generated Types Location

After running the type generation script, types are available at:
```typescript
import {
  ContentAreaResponse,
  ErrorResponse
} from '@/types/api/content-areas.generated';
```

---

## CRITICAL Issues (Must Fix First)

### Issue 1: Content Areas Resource NOT Registered

**Severity**: 🔴 **CRITICAL** - Frontend cannot fetch content areas data
**File**: `frontend/src/admin/App.tsx`

**Problem**:
The `content-areas` resource is referenced in multiple components but is NOT registered as a Resource in React Admin configuration.

**Evidence - Components Using Missing Resource**:
1. `frontend/src/admin/resources/podcasts/components/ContentAreaSelector.tsx:21`
   ```tsx
   <ReferenceArrayInput
     source={source}
     reference="content-areas"  // ❌ Resource not registered!
   >
   ```

2. `frontend/src/admin/resources/podcasts/PodcastShow.tsx:190`
   ```tsx
   <ReferenceArrayField
     reference="content-areas"  // ❌ Resource not registered!
     source="contentAreaIds"
   >
   ```

**Consequence**:
- React Admin cannot resolve "content-areas" resource
- API calls will fail
- Podcast creation/editing forms cannot display content area selections
- ReferenceArrayInput/ReferenceArrayField will throw errors

**Required Fix**:

Add to `frontend/src/admin/App.tsx` (around line 189, before closing `</Admin>`):

```tsx
// Step 1: Add import at top of file
import CategoryIcon from '@mui/icons-material/Category';

// Step 2: Add Resource declaration (before closing </Admin> tag)
<Resource
  name="content-areas"
  icon={CategoryIcon}
  options={{ label: 'Content Areas' }}
/>
```

**Note**: We're registering a minimal resource (no list/show components) because content areas are currently used only as references in podcast forms. You can add list/show components later when needed.

---

### Issue 2: Backend API Path Configuration

**Severity**: 🔴 **CRITICAL** - All API calls return 404 Not Found
**File**: `backend/app/api/v1/content_areas.py`

**Problem**:
The backend router is configured without `/admin` prefix, but React Admin dataProvider expects `/api/v1/admin/content-areas`.

**Current Backend** (`backend/app/api/v1/content_areas.py:15-22`):
```python
router = APIRouter(
    prefix="/content-areas",  # ❌ Missing /admin prefix
    tags=["content-areas"],
)

@router.get("")  # → /api/v1/content-areas (WRONG)
@router.get("/{content_area_id}")  # → /api/v1/content-areas/{id} (WRONG)
```

**Frontend Expectation** (`frontend/src/admin/dataProvider.ts:84`):
```typescript
const url = `${apiUrl}/admin/${resource}?${queryString.stringify(query)}`;
// For resource="content-areas" → /api/v1/admin/content-areas (EXPECTED)
```

**Actual vs Expected**:
| Operation | Frontend Expects | Backend Provides | Result |
|-----------|-----------------|------------------|--------|
| List | GET /api/v1/admin/content-areas | GET /api/v1/content-areas | ❌ 404 |
| GetOne | GET /api/v1/admin/content-areas/1 | GET /api/v1/content-areas/1 | ❌ 404 |
| GetMany | GET /api/v1/admin/content-areas?ids=1,2,3 | Not implemented | ❌ 404 |

**Required Fix - Backend Change**:

**File**: `backend/app/api/v1/content_areas.py`

Update router prefix:
```python
router = APIRouter(
    prefix="/admin/content-areas",  # ✅ Add /admin prefix
    tags=["content-areas"],
)
```

**Result**:
- List endpoint: `/api/v1/admin/content-areas`
- GetOne endpoint: `/api/v1/admin/content-areas/{content_area_id}`

---

### Issue 3: ID Field Mapping

**Severity**: 🔴 **CRITICAL** - React Admin cannot identify records
**File**: `frontend/src/admin/dataProvider.ts`

**Problem**:
Backend returns `content_area_id` but React Admin expects `id` field for record identification.

**Backend Response Example**:
```json
{
  "contentAreaId": 1,
  "name": "Technology",
  "slug": "technology"
}
```

**React Admin Requirement**:
```json
{
  "id": 1,  // ✅ React Admin requires 'id' field
  "name": "Technology",
  "slug": "technology"
}
```

**Required Fix**:

Add to `frontend/src/admin/dataProvider.ts` (line 44-53):

```typescript
const idFieldMap: Record<string, string> = {
  'rss-sources': 'rss_id',
  'casters': 'caster_id',
  'podcasts': 'podcast_id',
  'episodes': 'episode_id',
  'users': 'user_id',
  'llm-configs': 'llm_config_id',
  'task-queue': 'task_id',
  'scheduled-tasks': 'schedule_id',
  'content-areas': 'content_area_id',  // ✅ Add this line
};
```

**After Backend camelCase Updates**:
Once backend Pydantic models are updated to use camelCase aliases, change to:
```typescript
'content-areas': 'contentAreaId',  // ✅ Use camelCase
```

---

## HIGH Issues (Required for Full Functionality)

### Issue 4: Update Type Definition

**Severity**: 🟠 **HIGH** - Frontend ignores important backend fields
**File**: `frontend/src/admin/resources/podcasts/types.ts`

**Problem**:
Current frontend type is incomplete and has invalid field.

**Current Type** (`frontend/src/admin/resources/podcasts/types.ts:69-73`):
```typescript
export interface ContentArea {
  id: number;         // ✅ Maps to content_area_id
  name: string;       // ✅ Exists in backend
  keywords: string[]; // ❌ Does NOT exist in backend!
}
```

**Missing Fields**:
- `slug` - URL-friendly identifier
- `description` - Full content area description
- `iconName` - Icon to display in UI
- `displayOrder` - Sort order
- `isActive` - Active status
- `createdAt/updatedAt` - Audit trail

**Required Fix**:

**Step 1**: Create new types file

**File**: `frontend/src/admin/resources/contentAreas/types.ts` (create new)

```typescript
/**
 * Content Areas API Types
 * Auto-generated types should be imported from generated file
 * This file provides runtime types for manual validation
 */

export interface ContentArea {
  id: number;                    // Maps to contentAreaId from backend
  name: string;
  slug: string;
  description: string | null;
  iconName: string | null;       // camelCase from backend
  displayOrder: number;          // camelCase from backend
  isActive: boolean;             // camelCase from backend
  createdAt: string;             // ISO 8601 datetime
  updatedAt: string;             // ISO 8601 datetime
}
```

**Step 2**: Update podcast types

**File**: `frontend/src/admin/resources/podcasts/types.ts`

Remove the incomplete interface and import from centralized location:
```typescript
// DELETE this incomplete interface:
export interface ContentArea {
  id: number;
  name: string;
  keywords: string[];  // ❌ INVALID - doesn't exist in backend
}

// REPLACE with import:
export type { ContentArea } from '../contentAreas/types';
```

---

### Issue 5: Add GetMany Support (Backend Change)

**Severity**: 🟠 **HIGH** - ReferenceArrayField fails to load multiple content areas
**File**: `backend/app/api/v1/content_areas.py`

**Problem**:
React Admin's `ReferenceArrayField` calls `getMany()` with multiple IDs, but backend doesn't support filtering by ID list.

**Frontend Request**:
```
GET /api/v1/admin/content-areas?ids=1&ids=2&ids=3
```

**Current Backend Endpoint** (lines 22-40):
```python
@router.get("", response_model=List[ContentAreaResponse])
async def get_content_areas(db: AsyncSession = Depends(get_db)):
    # ❌ No support for filtering by IDs
    stmt = (
        select(ContentArea)
        .where(ContentArea.is_active == True)
        .order_by(ContentArea.display_order, ContentArea.name)
    )
```

**Required Fix - Backend Change**:

```python
from typing import List, Optional

@router.get("", response_model=List[ContentAreaResponse])
async def get_content_areas(
    ids: Optional[List[int]] = None,  # ✅ Add ID filter parameter
    db: AsyncSession = Depends(get_db)
):
    """
    Get all active content areas ordered by display_order.

    Args:
        ids: Optional list of content area IDs to filter by
        db: Database session

    Returns only active content areas for user selection.
    """
    stmt = (
        select(ContentArea)
        .where(ContentArea.is_active == True)
    )

    # ✅ Filter by IDs if provided
    if ids:
        stmt = stmt.where(ContentArea.content_area_id.in_(ids))

    stmt = stmt.order_by(ContentArea.display_order, ContentArea.name)

    result = await db.execute(stmt)
    content_areas = result.scalars().all()

    return content_areas
```

**Impact**:
- `PodcastShow.tsx:189-197` uses `ReferenceArrayField` which calls `getMany()`
- This fix ensures only selected content areas are fetched (not all)

---

## MEDIUM Issues (Optional Enhancements)

### Issue 6: Create Content Area List Component

**Severity**: 🟡 **MEDIUM** - No admin UI for managing content areas
**Priority**: Optional (can be done later)

**Problem**:
Currently, content areas are only used as references in podcast forms. There's no dedicated admin interface for viewing/managing content areas.

**Recommended Fix** (when needed):

**File**: `frontend/src/admin/resources/contentAreas/ContentAreaList.tsx` (create new)

```tsx
import { List, Datagrid, TextField, BooleanField, NumberField } from 'react-admin';

export const ContentAreaList = () => (
  <List>
    <Datagrid rowClick="show">
      <TextField source="name" />
      <TextField source="slug" />
      <TextField source="description" />
      <TextField source="iconName" label="Icon" />
      <NumberField source="displayOrder" label="Order" />
      <BooleanField source="isActive" label="Active" />
    </Datagrid>
  </List>
);
```

**File**: `frontend/src/admin/resources/contentAreas/index.ts` (create new)

```tsx
export { ContentAreaList } from './ContentAreaList';
export type { ContentArea } from './types';
```

**Then update App.tsx**:
```tsx
import { ContentAreaList } from './resources/contentAreas';

<Resource
  name="content-areas"
  list={ContentAreaList}  // ✅ Add list component
  icon={CategoryIcon}
  options={{ label: 'Content Areas' }}
/>
```

**Note**: Since backend currently has no POST/PUT/DELETE endpoints, this should be **read-only** until backend CRUD operations are implemented.

---

## Search and Replace Guide

To help automate updates:

### Find All References to Content Areas:
```bash
cd /home/user/podforger/frontend

# Find files referencing content areas
rg "content-areas|ContentArea" src/ --type ts -l
```

---

## Testing Requirements

After making changes, verify:

### 1. TypeScript Compilation
```bash
cd /home/user/podforger/frontend
npm run typecheck
```

**Expected**: No TypeScript errors related to content areas

### 2. Import Check
```bash
# Verify generated types are used
rg "from '@/types/api/content-areas.generated'" src/ --type ts
```

### 3. Resource Registration Check
```bash
# Verify resource is registered
rg 'name="content-areas"' src/admin/App.tsx
```

**Expected**: Found in App.tsx

### 4. ID Field Mapping Check
```bash
# Verify ID mapping exists
rg "'content-areas':" src/admin/dataProvider.ts
```

**Expected**: `'content-areas': 'content_area_id'` (or `'contentAreaId'` after backend updates)

---

## Validation Steps

1. **Backend Running**: Ensure backend is running with updated routes
   ```bash
   cd backend
   poetry run uvicorn app.main:app --reload
   ```

2. **Test API Endpoint**:
   ```bash
   curl http://localhost:8000/api/v1/admin/content-areas | jq
   ```

   **Expected Response** (after backend Pydantic updates):
   ```json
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

3. **Frontend Resource Check**:
   - Navigate to `/admin` in browser
   - Should see "Content Areas" in sidebar (after adding list component)
   - No console errors about "Unknown resource: content-areas"

4. **Podcast Form Integration**:
   - Navigate to podcast creation/editing form
   - ContentAreaSelector should load and display content areas
   - No 404 errors in network tab

5. **Podcast Show Page**:
   - View a podcast detail page
   - Content areas section should display selected areas correctly
   - ReferenceArrayField should load only selected IDs

---

## Critical Rules

**DO NOT**:
- ❌ Change API endpoint URLs (backend needs to change)
- ❌ Modify authentication logic flow
- ❌ Remove error handling
- ❌ Change React-Admin resource configurations (except adding content-areas)
- ❌ Modify any business logic

**DO**:
- ✅ Register content-areas resource in App.tsx
- ✅ Add ID field mapping in dataProvider.ts
- ✅ Import and use generated types (when available)
- ✅ Create complete type definition
- ✅ Maintain all existing functionality
- ✅ Keep all error handling intact

---

## Summary of Changes

### Frontend Changes (3 files + 2 new files)

| File | Changes Required | Type |
|------|-----------------|------|
| App.tsx | Register content-areas resource | Add Resource declaration |
| dataProvider.ts | Add ID field mapping | Add one line to idFieldMap |
| podcasts/types.ts | Remove incomplete ContentArea interface | Delete + import |
| contentAreas/types.ts | Create complete type definition | New file |
| contentAreas/index.ts | Export types and components | New file (optional) |

### Backend Changes (1 file)

| File | Changes Required | Type |
|------|-----------------|------|
| api/v1/content_areas.py | Add /admin prefix, add GetMany support | Router config + endpoint logic |

**Total Files**: 4 frontend (2 new), 1 backend
**Effort**: 30 minutes

---

## Expected Outcome

After applying all changes:

1. ✅ Frontend can register and recognize content-areas resource
2. ✅ API calls route to correct backend endpoints (/api/v1/admin/content-areas)
3. ✅ React Admin can identify records using contentAreaId → id mapping
4. ✅ ReferenceArrayField loads only selected content areas (not all)
5. ✅ TypeScript enforces correct field names at compile time
6. ✅ No runtime errors from field name mismatches
7. ✅ Generated types are used (after regeneration)
8. ✅ Podcast creation/editing forms can select content areas
9. ✅ Podcast show page displays selected content areas correctly

---

## Implementation Order

**Phase 1: Critical Fixes** (required for basic functionality - 15 minutes)
1. ✅ Register resource in App.tsx
2. ✅ Add ID mapping in dataProvider.ts
3. ✅ Update backend router prefix (/admin)
4. ✅ Add GetMany ID filter support (backend)

**Phase 2: Type Safety** (after backend Pydantic updates - 10 minutes)
5. ✅ Create complete type definition
6. ✅ Update podcast types to import centralized types
7. ✅ Update ID mapping to use camelCase

**Phase 3: Optional Enhancements** (when needed - 30 minutes)
8. 🔄 Create ContentAreaList component
9. 🔄 Add to App.tsx resource declaration

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/content-areas-api.yaml`
- **Generated Types**: `frontend/src/types/api/content-areas.generated.ts`
- **Frontend Mismatches Report**: `docs/reports/contract-extraction/content-areas-frontend-mismatches.md`
- **Backend Updates**: `docs/reports/contract-extraction/content-areas-backend-updates.md`

---

**Agent Instructions**:

1. Read this entire document
2. Apply CRITICAL fixes first (Issues 1-3)
3. Apply HIGH priority fixes (Issues 4-5)
4. Verify changes with testing checklist
5. Optional: Create admin UI components (Issue 6)

**Important**: Some fixes require backend changes. Coordinate with backend agent or make backend changes first before testing frontend integration.
