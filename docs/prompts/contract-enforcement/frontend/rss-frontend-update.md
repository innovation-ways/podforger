# AI Agent Prompt: Update Frontend for RSS Sources API Contract Compliance

**Contract**: `api-contracts/v1/rss-sources-api.yaml`
**Generated Types**: `frontend/src/types/api/rss-sources.generated.ts`
**Task**: Fix all snake_case field name mismatches and use generated types
**Standard**: OpenAPI contract uses camelCase, frontend must match

---

## Objective

Update the frontend code to use camelCase field names (as defined in the OpenAPI contract) and replace all manual type definitions with auto-generated types from the contract.

**Key Requirements**:
- ✅ Import and use generated types from `@/types/api/rss-sources.generated`
- ✅ Replace all `snake_case` field names with `camelCase`
- ✅ Remove manual type definitions (use generated types)
- ✅ Update all API calls to use correct field names
- ✅ Update React-Admin source attributes
- ✅ Maintain all existing functionality

---

## Generated Types Location

After running the type generation script, types are available at:
```typescript
import {
  RssSourceCreateRequest,
  RssSourceUpdateRequest,
  RssSourceResponse,
  RssSourceList,
  AdminRssSourceList,
  ManualFetchResponse,
  FetchAllResponse,
  ErrorResponse
} from '@/types/api/rss-sources.generated';
```

---

## Files to Update

### Summary
- **5 React-Admin resource files** (RSSSourceList, RSSSourceShow, RSSSourceCreate, RSSSourceEdit, RSSSourceSelector)
- **1 dataProvider file** (query parameters)
- **Total changes**: ~25 field name conversions

---

## File 1: `frontend/src/admin/resources/rssSources/RSSSourceList.tsx`

**Issues**:
- Lines 40-52: snake_case field names in source attributes
- Line 40: snake_case in sort configuration
- Lines 15-18: snake_case in filter inputs

### Current Code (lines 15-18 - Filters):
```typescript
const rssSourceFilters = [
  <TextInput source="q" label="Search" alwaysOn />,
  <SelectInput source="is_active" label="Active" ... />,  {/* ❌ WRONG */}
  <SelectInput source="fetch_interval_minutes" label="Frequency" ... />,  {/* ❌ WRONG */}
];
```

### Required Fix (Filters):
```typescript
const rssSourceFilters = [
  <TextInput source="q" label="Search" alwaysOn />,
  <SelectInput source="isActive" label="Active" ... />,  {/* ✅ CORRECT */}
  <SelectInput source="fetchIntervalMinutes" label="Frequency" ... />,  {/* ✅ CORRECT */}
];
```

### Current Code (lines 40-52 - List):
```typescript
<List filters={rssSourceFilters} sort={{ field: 'created_at', order: 'DESC' }}>
  <Datagrid rowClick="edit">
    <TextField source="id" />
    <TextField source="name" />
    <TextField source="feed_url" label="Feed URL" />  {/* ❌ WRONG */}
    <TextField source="category" />
    <BooleanField source="is_active" label="Active" />  {/* ❌ WRONG */}
    <FunctionField
      source="fetch_interval_minutes"  {/* ❌ WRONG */}
      label="Frequency"
      render={(record: any) => formatFrequency(record.fetch_interval_minutes)}  {/* ❌ WRONG */}
    />
    <DateField source="last_fetched_at" label="Last Fetched" showTime />  {/* ❌ WRONG */}
    <EditButton />
    <DeleteButton />
  </Datagrid>
</List>
```

### Required Fix (List):
```typescript
import { RssSourceResponse } from '@/types/api/rss-sources.generated';

<List filters={rssSourceFilters} sort={{ field: 'createdAt', order: 'DESC' }}>  {/* ✅ CORRECT */}
  <Datagrid rowClick="edit">
    <TextField source="id" />
    <TextField source="name" />
    <TextField source="feedUrl" label="Feed URL" />  {/* ✅ CORRECT */}
    <TextField source="category" />
    <BooleanField source="isActive" label="Active" />  {/* ✅ CORRECT */}
    <FunctionField
      source="fetchIntervalMinutes"  {/* ✅ CORRECT */}
      label="Frequency"
      render={(record: RssSourceResponse) => formatFrequency(record.fetchIntervalMinutes)}  {/* ✅ CORRECT */}
    />
    <DateField source="lastFetchedAt" label="Last Fetched" showTime />  {/* ✅ CORRECT */}
    <EditButton />
    <DeleteButton />
  </Datagrid>
</List>
```

**Changes**:
- `created_at` → `createdAt` (sort field)
- `feed_url` → `feedUrl`
- `is_active` → `isActive` (2 places: filter and list)
- `fetch_interval_minutes` → `fetchIntervalMinutes` (3 places: filter, source, and render function)
- `last_fetched_at` → `lastFetchedAt`
- Typed `record` parameter with `RssSourceResponse`

---

## File 2: `frontend/src/admin/resources/rssSources/RSSSourceShow.tsx`

**Issues**:
- Lines 16-29: snake_case field names

### Current Code:
```typescript
export const RSSSourceShow = () => (
  <Show>
    <SimpleShowLayout>
      <TextField source="id" />
      <TextField source="name" />
      <TextField source="feed_url" label="Feed URL" />  {/* ❌ WRONG */}
      <TextField source="description" />
      <TextField source="category" />
      <FunctionField
        source="fetch_interval_minutes"  {/* ❌ WRONG */}
        label="Fetch Frequency"
        render={(record: any) => formatFrequency(record.fetch_interval_minutes)}  {/* ❌ WRONG */}
      />
      <BooleanField source="is_active" label="Active" />  {/* ❌ WRONG */}
      <DateField source="last_fetched_at" label="Last Fetched" showTime />  {/* ❌ WRONG */}
      <DateField source="created_at" label="Created" showTime />  {/* ❌ WRONG */}
      <DateField source="updated_at" label="Updated" showTime />  {/* ❌ WRONG */}
    </SimpleShowLayout>
  </Show>
);
```

### Required Fix:
```typescript
import { RssSourceResponse } from '@/types/api/rss-sources.generated';

export const RSSSourceShow = () => (
  <Show>
    <SimpleShowLayout>
      <TextField source="id" />
      <TextField source="name" />
      <TextField source="feedUrl" label="Feed URL" />  {/* ✅ CORRECT */}
      <TextField source="description" />
      <TextField source="category" />
      <FunctionField
        source="fetchIntervalMinutes"  {/* ✅ CORRECT */}
        label="Fetch Frequency"
        render={(record: RssSourceResponse) => formatFrequency(record.fetchIntervalMinutes)}  {/* ✅ CORRECT */}
      />
      <BooleanField source="isActive" label="Active" />  {/* ✅ CORRECT */}
      <DateField source="lastFetchedAt" label="Last Fetched" showTime />  {/* ✅ CORRECT */}
      <DateField source="createdAt" label="Created" showTime />  {/* ✅ CORRECT */}
      <DateField source="updatedAt" label="Updated" showTime />  {/* ✅ CORRECT */}
    </SimpleShowLayout>
  </Show>
);
```

**Changes**:
- `feed_url` → `feedUrl`
- `fetch_interval_minutes` → `fetchIntervalMinutes` (2 places)
- `is_active` → `isActive`
- `last_fetched_at` → `lastFetchedAt`
- `created_at` → `createdAt`
- `updated_at` → `updatedAt`

---

## File 3: `frontend/src/admin/resources/rssSources/RSSSourceCreate.tsx`

**Issues**:
- Lines 9-13: snake_case field names

### Current Code:
```typescript
export const RSSSourceCreate = () => (
  <Create>
    <SimpleForm>
      <TextInput source="name" validate={[required()]} fullWidth />
      <TextInput source="feed_url" label="Feed URL" validate={[required()]} fullWidth />  {/* ❌ WRONG */}
      <TextInput source="description" multiline rows={3} fullWidth />
      <TextInput source="category" fullWidth />
      <SelectInput
        source="fetch_interval_minutes"  {/* ❌ WRONG */}
        label="Fetch Frequency"
        choices={[...]}
        defaultValue={60}
        validate={required()}
      />
      <BooleanInput source="is_active" defaultValue={true} />  {/* ❌ WRONG */}
    </SimpleForm>
  </Create>
);
```

### Required Fix:
```typescript
import { RssSourceCreateRequest } from '@/types/api/rss-sources.generated';

export const RSSSourceCreate = () => (
  <Create>
    <SimpleForm>
      <TextInput source="name" validate={[required()]} fullWidth />
      <TextInput source="feedUrl" label="Feed URL" validate={[required()]} fullWidth />  {/* ✅ CORRECT */}
      <TextInput source="description" multiline rows={3} fullWidth />
      <TextInput source="category" fullWidth />
      <SelectInput
        source="fetchIntervalMinutes"  {/* ✅ CORRECT */}
        label="Fetch Frequency"
        choices={[
          { id: 15, name: 'Every 15 minutes' },
          { id: 30, name: 'Every 30 minutes' },
          { id: 60, name: 'Every hour' },
          { id: 120, name: 'Every 2 hours' },
          { id: 360, name: 'Every 6 hours' },
          { id: 720, name: 'Every 12 hours' },
          { id: 1440, name: 'Daily' },
        ]}
        defaultValue={60}
        validate={required()}
      />
      <BooleanInput source="isActive" defaultValue={true} />  {/* ✅ CORRECT */}
    </SimpleForm>
  </Create>
);
```

**Changes**:
- `feed_url` → `feedUrl`
- `fetch_interval_minutes` → `fetchIntervalMinutes`
- `is_active` → `isActive`

---

## File 4: `frontend/src/admin/resources/rssSources/RSSSourceEdit.tsx`

**Issues**:
- Lines 9-14: snake_case field names

### Current Code:
```typescript
export const RSSSourceEdit = () => (
  <Edit>
    <SimpleForm>
      <TextInput source="name" validate={[required()]} fullWidth />
      <TextInput source="feed_url" label="Feed URL" validate={[required()]} fullWidth />  {/* ❌ WRONG */}
      <TextInput source="description" multiline rows={3} fullWidth />
      <TextInput source="category" fullWidth />
      <SelectInput source="fetch_interval_minutes" label="Fetch Frequency" ... />  {/* ❌ WRONG */}
      <BooleanInput source="is_active" label="Active" />  {/* ❌ WRONG */}
      <DateTimeInput source="last_fetched_at" label="Last Fetched" disabled />  {/* ❌ WRONG */}
    </SimpleForm>
  </Edit>
);
```

### Required Fix:
```typescript
import { RssSourceUpdateRequest } from '@/types/api/rss-sources.generated';

export const RSSSourceEdit = () => (
  <Edit>
    <SimpleForm>
      <TextInput source="name" validate={[required()]} fullWidth />
      <TextInput source="feedUrl" label="Feed URL" validate={[required()]} fullWidth />  {/* ✅ CORRECT */}
      <TextInput source="description" multiline rows={3} fullWidth />
      <TextInput source="category" fullWidth />
      <SelectInput
        source="fetchIntervalMinutes"  {/* ✅ CORRECT */}
        label="Fetch Frequency"
        choices={[
          { id: 15, name: 'Every 15 minutes' },
          { id: 30, name: 'Every 30 minutes' },
          { id: 60, name: 'Every hour' },
          { id: 120, name: 'Every 2 hours' },
          { id: 360, name: 'Every 6 hours' },
          { id: 720, name: 'Every 12 hours' },
          { id: 1440, name: 'Daily' },
        ]}
        validate={required()}
      />
      <BooleanInput source="isActive" label="Active" />  {/* ✅ CORRECT */}
      <DateTimeInput source="lastFetchedAt" label="Last Fetched" disabled />  {/* ✅ CORRECT */}
    </SimpleForm>
  </Edit>
);
```

**Changes**:
- `feed_url` → `feedUrl`
- `fetch_interval_minutes` → `fetchIntervalMinutes`
- `is_active` → `isActive`
- `last_fetched_at` → `lastFetchedAt`

---

## File 5: `frontend/src/admin/resources/podcasts/components/RSSSourceSelector.tsx`

**Issues**:
- Line 25: Already uses camelCase (`record.feedUrl`) - **GOOD!**

### Current Code (ALREADY CORRECT):
```typescript
<SelectArrayInput
  optionText={(record) => `${record.name} (${record.feedUrl})`}  {/* ✅ ALREADY CORRECT */}
  helperText={helperText}
  fullWidth
/>
```

**No changes needed** - This component already uses camelCase! Once backend is updated, it will work correctly.

**Current Bug**: Shows "TechCrunch (undefined)" because backend returns `feed_url` but component expects `feedUrl`
**After Fix**: Will show "TechCrunch (https://techcrunch.com/feed/)" correctly

---

## File 6: `frontend/src/admin/dataProvider.ts`

**Issues**:
- Lines 80-81: snake_case query parameters

### Current Code (lines 80-81):
```typescript
const query = {
  page: page,
  limit: perPage,
  sort_field: convertSortField(resource, field),  // ❌ WRONG
  sort_order: order,                              // ❌ WRONG
  ...params.filter,
};
```

### Required Fix:
```typescript
const query = {
  page: page,
  limit: perPage,
  sortField: convertSortField(resource, field),  // ✅ CORRECT
  sortOrder: order,                              // ✅ CORRECT
  ...params.filter,
};
```

**Changes**:
- `sort_field` → `sortField`
- `sort_order` → `sortOrder`

---

## Search and Replace Commands

To help automate the updates, use these search patterns:

### 1. Find all snake_case field usages (RSS-specific):
```bash
cd /home/user/podforger/frontend

# Find all files with snake_case RSS field names
rg "feed_url|fetch_interval_minutes|is_active|last_fetched_at|created_at|updated_at|sort_field|sort_order" \
   src/admin/resources/rssSources/ \
   src/admin/resources/podcasts/components/RSSSourceSelector.tsx \
   src/admin/dataProvider.ts \
   --type ts -l
```

### 2. Replace patterns (use your editor's find/replace):

**Pattern 1: RSS Source List/Show Fields**
- Find: `source="feed_url"`
- Replace: `source="feedUrl"`

- Find: `source="fetch_interval_minutes"`
- Replace: `source="fetchIntervalMinutes"`

- Find: `source="is_active"`
- Replace: `source="isActive"`

- Find: `source="last_fetched_at"`
- Replace: `source="lastFetchedAt"`

- Find: `source="created_at"`
- Replace: `source="createdAt"`

- Find: `source="updated_at"`
- Replace: `source="updatedAt"`

**Pattern 2: Function Field Render Props**
- Find: `record.feed_url`
- Replace: `record.feedUrl`

- Find: `record.fetch_interval_minutes`
- Replace: `record.fetchIntervalMinutes`

- Find: `record.is_active`
- Replace: `record.isActive`

- Find: `record.last_fetched_at`
- Replace: `record.lastFetchedAt`

**Pattern 3: Query Parameters**
- Find: `sort_field:`
- Replace: `sortField:`

- Find: `sort_order:`
- Replace: `sortOrder:`

**Pattern 4: Sort Configuration**
- Find: `field: 'created_at'`
- Replace: `field: 'createdAt'`

---

## Testing Requirements

After making the changes, verify that:

### 1. TypeScript Compilation
```bash
cd /home/user/podforger/frontend
npm run typecheck
```

**Expected**: No TypeScript errors related to field names

### 2. Import Check
```bash
# Verify generated types are imported
rg "from '@/types/api/rss-sources.generated'" src/ --type ts
```

**Expected**: At least 4 files importing generated types

### 3. No Snake Case Usage
```bash
# Verify no snake_case field access (RSS fields)
rg "\.feed_url|\.fetch_interval_minutes|\.is_active|\.last_fetched_at" src/admin/resources/rssSources/ --type ts
```

**Expected**: 0 results (all converted to camelCase)

### 4. React-Admin Source Attributes
```bash
# Find any remaining snake_case in source attributes (RSS)
rg 'source="[a-z]+_[a-z_]+"' src/admin/resources/rssSources/ --type tsx
```

**Expected**: 0 results (all converted to camelCase)

---

## Validation Steps

1. **RSS Source List View**:
   - Navigate to `/admin/rss-sources`
   - RSS source list should display without errors
   - All columns should render correctly (id, name, feedUrl, category, isActive, fetchIntervalMinutes, lastFetchedAt)
   - Sorting by "createdAt" should work
   - Filtering by isActive and fetchIntervalMinutes should work
   - No console errors about missing fields

2. **RSS Source Detail View**:
   - Click on an RSS source to view details
   - All fields should display correctly
   - Feed URL should show (not empty)
   - Fetch interval should show formatted (e.g., "Every hour")
   - No console errors

3. **RSS Source Creation**:
   - Click "Create" button
   - Fill form with valid data
   - Submit should succeed
   - Backend should accept camelCase fields
   - New source should appear in list with all fields populated

4. **RSS Source Edit**:
   - Click "Edit" on existing source
   - All fields should be pre-populated
   - Modify fetch interval
   - Submit should succeed
   - Changes should persist

5. **RSS Source Selector**:
   - Go to Podcast Create/Edit page
   - RSS source selector should show: "TechCrunch (https://techcrunch.com/feed/)"
   - Not: "TechCrunch (undefined)"
   - Selector should work correctly

6. **Data Provider**:
   - Test pagination (should send `page`, `limit`)
   - Test sorting (should send `sortField`, `sortOrder`)
   - Test filtering (should send `isActive`, `fetchIntervalMinutes`)
   - Check network tab - all query params should be camelCase

---

## Critical Rules

**DO NOT**:
- ❌ Change API endpoint URLs
- ❌ Modify authentication logic flow
- ❌ Remove error handling
- ❌ Change React-Admin resource configurations
- ❌ Modify any business logic

**DO**:
- ✅ Only change field names from snake_case to camelCase
- ✅ Import and use generated types
- ✅ Remove manual type definitions that duplicate generated types
- ✅ Maintain all existing functionality
- ✅ Keep all error handling intact

---

## Summary of Changes

| File | Changes Required | Fields Updated |
|------|-----------------|----------------|
| RSSSourceList.tsx | Fix source attributes, filters, sort field | feed_url, fetch_interval_minutes, is_active, last_fetched_at, created_at (5 fields, multiple occurrences) |
| RSSSourceShow.tsx | Fix source attributes | feed_url, fetch_interval_minutes, is_active, last_fetched_at, created_at, updated_at (6 fields) |
| RSSSourceCreate.tsx | Fix field sources | feed_url, fetch_interval_minutes, is_active (3 fields) |
| RSSSourceEdit.tsx | Fix field sources | feed_url, fetch_interval_minutes, is_active, last_fetched_at (4 fields) |
| RSSSourceSelector.tsx | No changes needed | Already uses camelCase ✅ |
| dataProvider.ts | Fix query params | sort_field, sort_order (2 params) |

**Total Files**: 6 (5 require updates, 1 already correct)
**Total Field Conversions**: ~25 occurrences

---

## Expected Outcome

After applying these changes:

1. ✅ Frontend sends camelCase requests to backend
2. ✅ Frontend receives camelCase responses from backend
3. ✅ TypeScript enforces correct field names at compile time
4. ✅ No runtime errors from field name mismatches
5. ✅ Generated types are the single source of truth
6. ✅ Contract changes auto-propagate to frontend via type regeneration
7. ✅ React-Admin components work correctly with camelCase
8. ✅ RSS Source Selector displays feed URLs correctly

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/rss-sources-api.yaml`
- **Generated Types**: `frontend/src/types/api/rss-sources.generated.ts`
- **Frontend Mismatches Report**: `docs/reports/contract-extraction/rss-sources-frontend-mismatches.md`
- **Backend Updates**: `docs/reports/contract-extraction/rss-sources-backend-updates.md`

---

**Agent Instructions**: Read this entire document, then update all 5 frontend files with the exact changes specified above. Use the generated types from `@/types/api/rss-sources.generated` and replace all snake_case field names with camelCase equivalents. RSSSourceSelector.tsx already uses camelCase, so no changes needed there.
