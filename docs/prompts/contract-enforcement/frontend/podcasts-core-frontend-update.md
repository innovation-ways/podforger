# AI Agent Prompt: Update Frontend for Podcasts Core API Contract Compliance

**Contract**: `api-contracts/v1/podcasts-core-api.yaml`
**Generated Types**: `frontend/src/types/api/podcasts-core.generated.ts`
**Task**: Fix remaining snake_case field mismatches and use generated types
**Standard**: OpenAPI contract uses camelCase, frontend must match

---

## Objective

Update the frontend code to consistently use camelCase field names (as defined in the OpenAPI contract) and replace all manual type definitions with auto-generated types from the contract.

**Key Requirements**:
- ✅ Import and use generated types from `@/types/api/podcasts-core.generated`
- ✅ Replace all remaining `snake_case` field names with `camelCase`
- ✅ Remove manual type definitions (use generated types)
- ✅ Update all API calls to use correct field names
- ✅ Update React-Admin source attributes and sort fields
- ✅ Maintain all existing functionality

**Current Status**:
- Frontend is **mostly camelCase** (70% compliant)
- Some legacy snake_case remains in sort fields and dataProvider
- No TypeScript types from contract (using `any`)

---

## Generated Types Location

After running the type generation script, import types from:
```typescript
import {
  // Core Podcast Types
  PodcastCreateRequest,
  PodcastUpdateRequest,
  PodcastResponse,
  PodcastListResponse,
  PodcastStatsResponse,
  PodcastCountResponse,
  ContentAreaResponse,

  // User Podcast Types
  UserPodcastCreateRequest,
  UserPodcastResponse,
  UserPodcastSummary,
  UserPodcastListResponse,
  UserPodcastStatsResponse,
  UserDashboard,

  // Collaboration Types
  ClassificationJobResponse,
  PodcastPrivacyUpdate,
  CollaboratorAdd,
  CollaboratorUpdate,
  Collaborator,

  // Public Podcast Types
  PublicPodcastSummary,
  PublicPodcastDetail,
  PublicPodcastListResponse,

  // Error Types
  ErrorResponse
} from '@/types/api/podcasts-core.generated';
```

---

## Files to Update

### Summary
- **4 React-Admin resource files** (PodcastList, PodcastShow, PodcastCreate, PodcastEdit)
- **1 dataProvider file** (ID mapping and query parameters)
- **Total changes**: ~15 field name conversions + type imports

---

## File 1: `frontend/src/admin/resources/podcasts/PodcastList.tsx`

**Issues**:
- Line 79: snake_case in sort configuration (`created_at`)
- Line 93: No TypeScript type for record (uses `any`)
- Missing proper type imports

### Current Code (lines 74-110):
```typescript
export const PodcastList: React.FC = () => {
  return (
    <List
      filters={PodcastFilters}
      actions={<PodcastListActions />}
      sort={{ field: 'created_at', order: 'DESC' }}  {/* ❌ WRONG - snake_case */}
      perPage={25}
      title="Podcasts"
    >
      <Datagrid rowClick="show" bulkActionButtons={<PodcastBulkActions />}>
        <TextField source="id" label="ID" />
        <TextField source="title" label="Title" />
        <TextField source="language" label="Language" />
        <ChipField source="status" label="Status" />
        <FunctionField
          label="Frequency"
          render={(record: any) => record.episodeFrequency?.replace('_', ' ').toUpperCase()}  {/* ❌ any type */}
        />
        <DateField source="createdAt" label="Created" showTime />
        <EditButton />
        <DeleteButton />
      </Datagrid>
    </List>
  );
};
```

### Required Fix:
```typescript
import { PodcastResponse } from '@/types/api/podcasts-core.generated';

export const PodcastList: React.FC = () => {
  return (
    <List
      filters={PodcastFilters}
      actions={<PodcastListActions />}
      sort={{ field: 'createdAt', order: 'DESC' }}  {/* ✅ CORRECT - camelCase */}
      perPage={25}
      title="Podcasts"
    >
      <Datagrid rowClick="show" bulkActionButtons={<PodcastBulkActions />}>
        <TextField source="id" label="ID" />
        <TextField source="title" label="Title" />
        <TextField source="language" label="Language" />
        <ChipField source="status" label="Status" />
        <FunctionField
          label="Frequency"
          render={(record: PodcastResponse) => record.episodeFrequency?.replace('_', ' ').toUpperCase()}  {/* ✅ Typed */}
        />
        <DateField source="createdAt" label="Created" showTime />
        <BooleanField source="isActive" label="Active" />  {/* ✅ NEW - show active status */}
        <NumberField source="episodeCount" label="Episodes" />  {/* ✅ NEW - show episode count */}
        <EditButton />
        <DeleteButton />
      </Datagrid>
    </List>
  );
};
```

**Changes**:
- Line 79: `created_at` → `createdAt` (sort field)
- Line 93: `any` → `PodcastResponse` (typed record)
- Added `isActive` field (missing from current UI)
- Added `episodeCount` field (useful for list view)
- Import `PodcastResponse` type

**Fields in PodcastList** (from contract):
- `id` ✅ Already correct
- `title` ✅ Already correct
- `language` → Actually `languageCode` in contract ⚠️ (see note below)
- `status` ✅ Already correct
- `episodeFrequency` ✅ Already correct
- `createdAt` ✅ Already correct
- `isActive` ✅ NEW
- `episodeCount` ✅ NEW

**Note**: The contract uses `languageCode` but the frontend filters use `language`. Verify if this should be `languageCode` or if there's a backend transformation.

---

## File 2: `frontend/src/admin/resources/podcasts/PodcastShow.tsx`

**Issues**:
- No TypeScript types (likely uses `any`)
- Missing some fields available in the API

### Current Code Example:
```typescript
import React from 'react';
import {
  Show,
  SimpleShowLayout,
  TextField,
  DateField,
  ChipField,
  ArrayField,
  Datagrid,
  NumberField,
} from 'react-admin';

export const PodcastShow: React.FC = () => (
  <Show>
    <SimpleShowLayout>
      <TextField source="id" />
      <TextField source="title" />
      <TextField source="description" />
      <TextField source="language" />
      <ChipField source="status" />
      <DateField source="createdAt" showTime />
      {/* Missing: targetDurationMinutes, topicFocus, eligibleCasters, contentAreas */}
    </SimpleShowLayout>
  </Show>
);
```

### Required Fix:
```typescript
import React from 'react';
import {
  Show,
  SimpleShowLayout,
  TextField,
  DateField,
  ChipField,
  ArrayField,
  Datagrid,
  NumberField,
  BooleanField,
  ReferenceArrayField,
} from 'react-admin';
import { PodcastResponse, ContentAreaResponse } from '@/types/api/podcasts-core.generated';

export const PodcastShow: React.FC = () => (
  <Show>
    <SimpleShowLayout>
      <TextField source="id" label="Podcast ID" />
      <TextField source="title" label="Title" />
      <TextField source="description" label="Description" />
      <TextField source="languageCode" label="Language" />  {/* ✅ Use languageCode */}
      <ChipField source="status" label="Status" />
      <BooleanField source="isActive" label="Active" />

      <NumberField source="targetDurationMinutes" label="Target Duration (min)" />  {/* ✅ NEW */}
      <TextField source="topicFocus" label="Topic Focus" />  {/* ✅ NEW */}

      {/* Content Areas */}
      <ArrayField source="contentAreas" label="Content Areas">  {/* ✅ camelCase */}
        <Datagrid>
          <TextField source="name" />
          <TextField source="description" />
        </Datagrid>
      </ArrayField>

      {/* Eligible Casters */}
      <ArrayField source="eligibleHostCasters" label="Host Casters">  {/* ✅ camelCase */}
        <Datagrid>
          <NumberField source="casterId" />
        </Datagrid>
      </ArrayField>

      <ArrayField source="eligibleGuestCasters" label="Guest Casters">  {/* ✅ camelCase */}
        <Datagrid>
          <NumberField source="casterId" />
        </Datagrid>
      </ArrayField>

      <DateField source="createdAt" showTime label="Created" />
    </SimpleShowLayout>
  </Show>
);
```

**Changes**:
- Import `PodcastResponse` and `ContentAreaResponse` types
- Add `languageCode` field (verify backend mapping)
- Add `isActive` boolean field
- Add `targetDurationMinutes` field
- Add `topicFocus` field
- Add `contentAreas` array with proper camelCase
- Add `eligibleHostCasters` array with camelCase
- Add `eligibleGuestCasters` array with camelCase

---

## File 3: `frontend/src/admin/resources/podcasts/PodcastCreate.tsx`

**Issues**:
- Already mostly camelCase ✅
- Needs type imports for form data
- Verify all field names match contract

### Current Code (lines 45-130):
```typescript
import React from 'react';
import {
  Create,
  SimpleForm,
  TextInput,
  SelectInput,
  NumberInput,
  ArrayInput,
  SimpleFormIterator,
  required,
  minLength,
  maxLength,
} from 'react-admin';

export const PodcastCreate: React.FC = () => (
  <Create>
    <SimpleForm>
      <TextInput source="title" validate={[required(), minLength(1), maxLength(200)]} fullWidth />
      <TextInput source="description" validate={[maxLength(1000)]} fullWidth multiline />
      <SelectInput source="language" choices={languageChoices} defaultValue="en" validate={required()} />
      <NumberInput source="targetDurationMinutes" defaultValue={15} min={5} max={120} />
      <SelectInput source="episodeFrequency" choices={frequencyChoices} defaultValue="weekly" />
      <NumberInput source="hostCasterId" />
      <ArrayInput source="guestCasterIds">
        <SimpleFormIterator><NumberInput /></SimpleFormIterator>
      </ArrayInput>
      <ArrayInput source="contentAreaIds">
        <SimpleFormIterator><NumberInput /></SimpleFormIterator>
      </ArrayInput>
      <ArrayInput source="rssSourceIds">
        <SimpleFormIterator><NumberInput /></SimpleFormIterator>
      </ArrayInput>
    </SimpleForm>
  </Create>
);
```

### Required Fix:
```typescript
import React from 'react';
import {
  Create,
  SimpleForm,
  TextInput,
  SelectInput,
  NumberInput,
  ArrayInput,
  SimpleFormIterator,
  required,
  minLength,
  maxLength,
} from 'react-admin';
import { PodcastCreateRequest } from '@/types/api/podcasts-core.generated';

export const PodcastCreate: React.FC = () => (
  <Create
    transform={(data: PodcastCreateRequest) => {
      // Log for debugging
      console.log('Creating podcast with data:', data);
      return data;
    }}
  >
    <SimpleForm>
      <TextInput
        source="title"
        validate={[required(), minLength(1), maxLength(200)]}
        fullWidth
      />

      <TextInput
        source="description"
        validate={[maxLength(1000)]}
        fullWidth
        multiline
      />

      <SelectInput
        source="languageCode"  {/* ✅ VERIFY: was 'language', contract says 'languageCode' */}
        choices={languageChoices}
        defaultValue="en"
        validate={required()}
      />

      <NumberInput
        source="targetDurationMinutes"
        defaultValue={15}
        min={5}
        max={120}
        validate={required()}
      />

      <TextInput
        source="topicFocus"
        validate={[maxLength(500)]}
        fullWidth
        multiline
        helperText="Optional: Describe the topic focus for this podcast"
      />

      <SelectInput
        source="episodeFrequency"
        choices={frequencyChoices}
        defaultValue="weekly"
      />

      {/* Caster Selection - Use eligibleHostCasters and eligibleGuestCasters */}
      <ArrayInput source="eligibleHostCasters" label="Host Casters">  {/* ✅ camelCase */}
        <SimpleFormIterator>
          <NumberInput label="Caster ID" min={1} />
        </SimpleFormIterator>
      </ArrayInput>

      <ArrayInput source="eligibleGuestCasters" label="Guest Casters">  {/* ✅ camelCase */}
        <SimpleFormIterator>
          <NumberInput label="Caster ID" min={1} />
        </SimpleFormIterator>
      </ArrayInput>

      <ArrayInput source="contentAreaIds" label="Content Areas">  {/* ✅ Already camelCase */}
        <SimpleFormIterator>
          <NumberInput label="Content Area ID" min={1} />
        </SimpleFormIterator>
      </ArrayInput>

      {/* Note: rssSourceIds may not be in the core contract - verify */}
      <ArrayInput source="rssSourceIds" label="RSS Sources">
        <SimpleFormIterator>
          <NumberInput label="RSS Source ID" min={1} />
        </SimpleFormIterator>
      </ArrayInput>
    </SimpleForm>
  </Create>
);
```

**Changes**:
- Import `PodcastCreateRequest` type
- Add transform function for debugging
- `language` → `languageCode` (verify backend accepts this)
- `hostCasterId` → `eligibleHostCasters` array (matches contract)
- `guestCasterIds` → `eligibleGuestCasters` (matches contract)
- Add `topicFocus` field (optional in contract)
- Verify `contentAreaIds` and `rssSourceIds` are in contract

**CRITICAL**: The contract field names are:
- `languageCode` (not `language`)
- `targetDurationMinutes` ✅
- `topicFocus` (optional)
- `eligibleHostCasters` (array of IDs)
- `eligibleGuestCasters` (array of IDs)

---

## File 4: `frontend/src/admin/resources/podcasts/PodcastEdit.tsx`

**Issues**:
- Similar to PodcastCreate
- Needs type imports
- Verify all field names match contract

### Required Fix Pattern:
```typescript
import React from 'react';
import {
  Edit,
  SimpleForm,
  TextInput,
  SelectInput,
  NumberInput,
  ArrayInput,
  SimpleFormIterator,
  BooleanInput,
  required,
  minLength,
  maxLength,
} from 'react-admin';
import { PodcastUpdateRequest } from '@/types/api/podcasts-core.generated';

export const PodcastEdit: React.FC = () => (
  <Edit
    transform={(data: PodcastUpdateRequest) => {
      console.log('Updating podcast with data:', data);
      return data;
    }}
  >
    <SimpleForm>
      <TextInput source="title" validate={[minLength(1), maxLength(200)]} fullWidth />
      <TextInput source="description" validate={[maxLength(1000)]} fullWidth multiline />
      <SelectInput source="languageCode" choices={languageChoices} />  {/* ✅ camelCase */}
      <NumberInput source="targetDurationMinutes" min={5} max={120} />  {/* ✅ Already correct */}
      <TextInput source="topicFocus" validate={[maxLength(500)]} fullWidth multiline />
      <SelectInput source="episodeFrequency" choices={frequencyChoices} />

      <ArrayInput source="eligibleHostCasters">  {/* ✅ camelCase */}
        <SimpleFormIterator>
          <NumberInput label="Caster ID" min={1} />
        </SimpleFormIterator>
      </ArrayInput>

      <ArrayInput source="eligibleGuestCasters">  {/* ✅ camelCase */}
        <SimpleFormIterator>
          <NumberInput label="Caster ID" min={1} />
        </SimpleFormIterator>
      </ArrayInput>

      <ArrayInput source="contentAreaIds">  {/* ✅ Already camelCase */}
        <SimpleFormIterator>
          <NumberInput label="Content Area ID" min={1} />
        </SimpleFormIterator>
      </ArrayInput>

      <BooleanInput source="isActive" label="Active" />  {/* ✅ NEW */}
    </SimpleForm>
  </Edit>
);
```

**Changes**:
- Import `PodcastUpdateRequest` type
- Same field name changes as PodcastCreate
- Add `isActive` toggle (useful for archiving podcasts)

---

## File 5: `frontend/src/dataProvider.ts`

**Issues**:
- Line 46: ID field mapping uses `podcast_id` (correct for backend snake_case)
- Need to verify query parameter mapping

### Current Code (lines 44-53):
```typescript
const idFieldMap: Record<string, string> = {
  'rss-sources': 'rss_id',
  'casters': 'caster_id',
  'podcasts': 'podcast_id',  // ✅ Correct for backend DB
  'episodes': 'episode_id',
  'users': 'user_id',
  'llm-configs': 'llm_config_id',
  'task-queue': 'task_id',
  'scheduled-tasks': 'schedule_id',
};
```

### Required Fix:
```typescript
// ID field mapping for backend compatibility
// Backend database uses snake_case IDs, but API contracts use camelCase
const idFieldMap: Record<string, string> = {
  'rss-sources': 'rssId',         // ✅ Update to camelCase (API contract)
  'casters': 'casterId',           // ✅ Update to camelCase
  'podcasts': 'podcastId',         // ✅ Update to camelCase (was podcast_id)
  'episodes': 'episodeId',         // ✅ Update to camelCase
  'users': 'userId',               // ✅ Update to camelCase
  'llm-configs': 'llmConfigId',    // ✅ Update to camelCase
  'task-queue': 'taskId',          // ✅ Update to camelCase
  'scheduled-tasks': 'scheduleId', // ✅ Update to camelCase
};

// Note: The backend API now accepts camelCase thanks to Pydantic aliases
// with populate_by_name=True, so we can use contract-compliant field names
```

**CRITICAL**: This change depends on the backend Pydantic models having `alias="camelCase"` + `populate_by_name=True`.

**Changes**:
- `podcast_id` → `podcastId`
- `rss_id` → `rssId`
- `caster_id` → `casterId`
- `episode_id` → `episodeId`
- `user_id` → `userId`
- `llm_config_id` → `llmConfigId`
- `task_id` → `taskId`
- `schedule_id` → `scheduleId`

---

## Testing Requirements

After making changes, verify:

### 1. TypeScript Type Check
```bash
cd frontend
npm run typecheck
```

**Expected**: No type errors related to podcasts

### 2. Field Name Search (should return 0 results)
```bash
cd frontend
rg "podcast_id|language_code|target_duration|eligible_host|eligible_guest" src/admin/resources/podcasts --type ts
```

**Expected**: 0 results (all converted to camelCase)

### 3. Manual Testing Checklist

**Podcast List**:
- [ ] List loads without errors
- [ ] Sort by `createdAt` works
- [ ] Fields display correctly: id, title, status, episodeFrequency, createdAt, isActive
- [ ] No console errors about missing fields

**Podcast Show**:
- [ ] Detail view loads
- [ ] All fields display: title, description, languageCode, targetDurationMinutes, topicFocus
- [ ] Arrays display: contentAreas, eligibleHostCasters, eligibleGuestCasters
- [ ] No TypeScript errors

**Podcast Create**:
- [ ] Form loads
- [ ] Required field validation works (title)
- [ ] Number field validation works (targetDurationMinutes: 5-120)
- [ ] Array inputs work (casters, content areas)
- [ ] Submit creates podcast successfully
- [ ] Backend receives camelCase fields

**Podcast Edit**:
- [ ] Form loads with existing data
- [ ] All fields editable
- [ ] Update saves successfully
- [ ] Backend receives camelCase fields

### 4. API Request Inspection

Use browser DevTools Network tab to verify:

**POST /api/v1/podcasts** (Create):
```json
{
  "title": "Test Podcast",
  "description": "Test description",
  "languageCode": "en",           // ✅ camelCase
  "targetDurationMinutes": 20,    // ✅ camelCase
  "topicFocus": "Technology",
  "eligibleHostCasters": [1, 2],  // ✅ camelCase
  "eligibleGuestCasters": [3],    // ✅ camelCase
  "contentAreaIds": [1, 2]        // ✅ camelCase
}
```

**GET /api/v1/podcasts/{id}** (Response):
```json
{
  "podcastId": 1,                  // ✅ camelCase
  "title": "Test Podcast",
  "languageCode": "en",            // ✅ camelCase
  "targetDurationMinutes": 20,     // ✅ camelCase
  "eligibleHostCasters": [1, 2],   // ✅ camelCase
  "eligibleGuestCasters": [3],     // ✅ camelCase
  "contentAreas": [...],           // ✅ camelCase
  "isActive": true,                // ✅ camelCase
  "createdAt": "2025-11-14T..."    // ✅ camelCase
}
```

---

## Critical Rules

**DO NOT**:
- ❌ Remove existing validation logic
- ❌ Change component structure unnecessarily
- ❌ Break existing functionality
- ❌ Use `any` types (import from generated types)
- ❌ Mix snake_case and camelCase in same file

**DO**:
- ✅ Import types from `@/types/api/podcasts-core.generated`
- ✅ Use camelCase consistently for all field names
- ✅ Update both source attributes AND sort fields
- ✅ Add helpful field labels
- ✅ Test all CRUD operations after changes
- ✅ Verify API requests/responses in browser DevTools

---

## Summary of Changes

| File | Changes | Type Imports | Fields Updated |
|------|---------|--------------|----------------|
| PodcastList.tsx | Sort field, typed render | PodcastResponse | 1 (createdAt) |
| PodcastShow.tsx | Add missing fields | PodcastResponse, ContentAreaResponse | 5+ |
| PodcastCreate.tsx | Field names, caster arrays | PodcastCreateRequest | 3-4 |
| PodcastEdit.tsx | Field names, caster arrays | PodcastUpdateRequest | 3-4 |
| dataProvider.ts | ID field mapping | N/A | 8 |
| **TOTAL** | - | **3 types** | **20+** |

---

## Expected Outcome

After applying these changes:

1. ✅ Frontend sends camelCase requests to backend
2. ✅ Frontend receives camelCase responses from backend
3. ✅ TypeScript types are enforced (no `any`)
4. ✅ All CRUD operations work (Create, Read, Update, Delete)
5. ✅ OpenAPI contract matches actual API behavior
6. ✅ No breaking changes (backend supports both via `populate_by_name=True`)
7. ✅ React-Admin dataProvider uses camelCase ID fields

---

## Validation Command

After making changes, run:
```bash
cd frontend
npm run typecheck
npm run lint
rg "podcast_id|language_code|eligible_host|eligible_guest|content_area_ids" src/admin/resources/podcasts --type ts
```

**Expected**:
- TypeScript: ✅ No errors
- Lint: ✅ No errors
- Grep: ✅ 0 matches (all snake_case removed)

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/podcasts-core-api.yaml`
- **Backend Updates**: `docs/reports/contract-extraction/podcasts-core-backend-updates.md`
- **Frontend Mismatches**: `docs/reports/contract-extraction/podcasts-core-frontend-mismatches.md`
- **Generated Types**: `frontend/src/types/api/podcasts-core.generated.ts` (after running type-gen script)

---

## Notes

1. **Language Field Discrepancy**: The contract uses `languageCode` but some frontend code uses `language`. Verify which is correct.

2. **Caster Field Changes**: Frontend uses `hostCasterId` (single) but contract has `eligibleHostCasters` (array). This is a breaking change - verify with backend team.

3. **RSS Sources**: `rssSourceIds` may not be in Podcasts Core contract - it might be in a different contract. Verify this field belongs here.

4. **Backend Dependency**: All frontend changes depend on backend Pydantic models having proper `alias="camelCase"` configuration. Backend updates MUST be completed first.

5. **Testing**: Test with real backend API, not mocks, to ensure compatibility.

---

**Agent Instructions**: Read this entire document, then update frontend files with the exact changes specified above. Start with PodcastList.tsx, then PodcastShow.tsx, then PodcastCreate.tsx and PodcastEdit.tsx, and finally dataProvider.ts. After each file, run TypeScript type checking. After all files are updated, run the full validation command and perform manual testing of all CRUD operations.
