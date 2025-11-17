# AI Agent Prompt: Update Frontend for Podcasts Wizard API Contract Compliance

**Contract**: `api-contracts/v1/podcasts-wizard-api.yaml`
**Generated Types**: `frontend/src/types/api/podcasts-wizard.generated.ts`
**Task**: Fix field name mismatches and replace manual types with generated types
**Standard**: OpenAPI contract uses camelCase, frontend must match

---

## Objective

Update the frontend code to use contract-compliant field names and replace manual type definitions with auto-generated types from the Podcasts Wizard API contract.

**Key Requirements**:
- ✅ Import and use generated types from `@/types/api/podcasts-wizard.generated`
- ✅ Fix field name mismatches (createdAt → createdDate, coverImage → coverImageUrl)
- ✅ Remove fields not in contract (updatedAt, rssSourceIds)
- ✅ Add missing fields (isPublic, isActive)
- ✅ Replace manual type definitions with generated types
- ✅ Maintain all existing functionality

**Current Status**:
- Frontend has manual type definitions in `types.ts`
- 3 CRITICAL field name mismatches
- 2 missing fields
- 1 extra field not in contract
- Backend already 100% compliant (no backend changes needed)

---

## Generated Types Location

After running the type generation script, import types from:
```typescript
import {
  // Request Types
  PodcastCreateRequest,
  PodcastUpdateRequest,
  PodcastPublishRequest,

  // Response Types
  PodcastResponse,
  PodcastListResponse,
  CasterReferenceResponse,
  ContentAreaResponse,
  CoverImageUploadResponse,

  // Configuration Types
  SegmentConfig,
  SegmentMix,
  PublicationSchedule,

  // Error Types
  ErrorResponse,
  ValidationError,
  UnauthorizedError
} from '@/types/api/podcasts-wizard.generated';
```

---

## Files to Update

### Summary
- **1 types file** (`types.ts` - replace with generated types)
- **2 React-Admin resource files** (PodcastCreate, PodcastEdit - if using wizard forms)
- **Total changes**: 6 field conversions + type replacements

---

## File 1: `frontend/src/admin/resources/podcasts/types.ts`

**Issues**:
- Line 12: `coverImage` should be `coverImageUrl`
- Line 21: `createdAt` should be `createdDate`
- Line 22: `updatedAt` doesn't exist in contract (remove)
- Missing: `isPublic` field (line 11)
- Missing: `isActive` field
- Line 20: `rssSourceIds` not in contract (remove or verify)

### Current Code (lines 1-24):
```typescript
/**
 * Core Podcast interface matching backend API response
 * All fields use camelCase as defined by Pydantic aliases
 */
export interface Podcast {
  id: number;
  userId: number;
  title: string;
  description: string | null;
  language: string;
  status: PodcastStatus;
  coverImage: string | null; // ❌ WRONG - should be coverImageUrl
  targetDurationMinutes: number;
  segmentMix: SegmentMix;
  episodeFrequency: EpisodeFrequency;
  publicationSchedule: PublicationSchedule | null;
  hostCasterId: number | null;
  guestCasterIds: number[];
  contentAreaIds: number[];
  rssSourceIds: number[]; // ❌ NOT in contract
  createdAt: string; // ❌ WRONG - should be createdDate
  updatedAt: string; // ❌ NOT in contract
  archivedAt: string | null;
}
```

### Required Fix:
```typescript
import {
  PodcastResponse,
  PodcastCreateRequest,
  PodcastUpdateRequest,
  PodcastListResponse,
  SegmentConfig,
  SegmentMix,
  PublicationSchedule,
  CasterReferenceResponse,
  ContentAreaResponse
} from '@/types/api/podcasts-wizard.generated';

/**
 * Core Podcast interface - Re-exported from generated types for convenience
 * Use PodcastResponse from generated types instead of this manual interface
 *
 * @deprecated Use PodcastResponse from @/types/api/podcasts-wizard.generated
 */
export interface Podcast {
  id: number; // React-Admin requires 'id' field (dataProvider maps podcastId → id)
  podcastId?: number; // ✅ NEW - Original field from backend
  userId: number;
  title: string;
  description: string | null;
  language: string;
  status: PodcastStatus;
  coverImageUrl: string | null; // ✅ FIXED (was coverImage)
  isPublic: boolean; // ✅ NEW - Missing field
  isActive: boolean; // ✅ NEW - Missing field
  targetDurationMinutes: number;
  segmentMix: SegmentMix | null;
  episodeFrequency: EpisodeFrequency;
  publicationSchedule: PublicationSchedule | null;
  hostCasterId: number | null;
  guestCasterIds: number[];
  contentAreaIds: number[];
  // rssSourceIds removed - not in contract
  createdDate: string; // ✅ FIXED (was createdAt) - ISO 8601 datetime
  // updatedAt removed - not in contract
  archivedAt: string | null; // ISO 8601 datetime or null
}

export type PodcastStatus = 'active' | 'archived';

export type EpisodeFrequency =
  | 'daily'
  | 'weekly'
  | 'weekly_custom'
  | 'monthly'
  | 'manual';

// ✅ Re-export generated types for convenience
export type { SegmentConfig, SegmentMix, PublicationSchedule } from '@/types/api/podcasts-wizard.generated';
```

**Changes**:
1. `coverImage` → `coverImageUrl` ✅
2. `createdAt` → `createdDate` ✅
3. Remove `updatedAt` (not in contract) ✅
4. Add `isPublic: boolean` ✅
5. Add `isActive: boolean` ✅
6. Add `podcastId?: number` (optional, for direct API calls) ✅
7. Remove `rssSourceIds` (not in contract) ✅
8. Import and re-export generated types ✅

---

## File 2: `frontend/src/admin/resources/podcasts/PodcastCreate.tsx`

**Issues**:
- If using wizard, may reference old field names
- Should use `PodcastCreateRequest` type
- Cover image handling needs update

### Current Code Example (if exists):
```typescript
import React from 'react';
import { Create, SimpleForm, TextInput } from 'react-admin';
import { Podcast } from './types';

export const PodcastCreate: React.FC = () => {
  const handleSubmit = (data: any) => {
    // ❌ Using any type, no type safety
    const payload = {
      ...data,
      coverImage: data.coverImageFile // ❌ Wrong field name
    };
    return payload;
  };

  return (
    <Create transform={handleSubmit}>
      <SimpleForm>
        <TextInput source="title" />
        {/* ... */}
      </SimpleForm>
    </Create>
  );
};
```

### Required Fix:
```typescript
import React from 'react';
import { Create, SimpleForm, TextInput, NumberInput, SelectInput, BooleanInput } from 'react-admin';
import { PodcastCreateRequest } from '@/types/api/podcasts-wizard.generated';
import { EpisodeFrequency } from './types';

export const PodcastCreate: React.FC = () => {
  const handleSubmit = (data: PodcastCreateRequest) => {
    // ✅ Typed with contract-compliant request schema
    const payload: PodcastCreateRequest = {
      ...data,
      coverImageData: data.coverImageData // ✅ Correct field name for request
    };
    return payload;
  };

  return (
    <Create
      transform={handleSubmit}
      title="Create Podcast (Wizard)"
    >
      <SimpleForm>
        <TextInput
          source="title"
          validate={required()}
          fullWidth
        />

        <TextInput
          source="description"
          validate={required()}
          fullWidth
          multiline
        />

        <SelectInput
          source="language"
          choices={languageChoices}
          defaultValue="en"
          validate={required()}
        />

        {/* Cover Image Upload */}
        <TextInput
          source="coverImageData"
          label="Cover Image (Base64)"
          helperText="Base64-encoded image data with data URI prefix"
          fullWidth
        />

        <NumberInput
          source="targetDurationMinutes"
          defaultValue={20}
          min={5}
          max={120}
          validate={required()}
        />

        <SelectInput
          source="episodeFrequency"
          choices={episodeFrequencyChoices}
          defaultValue="weekly"
          validate={required()}
        />

        <NumberInput
          source="hostCasterId"
          label="Host Caster ID"
          min={1}
          validate={required()}
        />

        {/* Segment Mix - nested object */}
        {/* Publication Schedule - nested object */}
        {/* Arrays for casters and content areas */}
      </SimpleForm>
    </Create>
  );
};
```

**Changes**:
- Import `PodcastCreateRequest` type ✅
- Use correct field name `coverImageData` (not `coverImage`) ✅
- Type the submit handler ✅
- Add validation constraints matching contract ✅

**Note**: The Podcasts Wizard API uses:
- **Request**: `coverImageData` (base64 string for upload)
- **Response**: `coverImageUrl` (URL path to stored image)

---

## File 3: `frontend/src/admin/resources/podcasts/PodcastEdit.tsx`

**Issues**:
- Similar to PodcastCreate
- Should use `PodcastUpdateRequest` type
- Field names need correction

### Required Fix Pattern:
```typescript
import React from 'react';
import { Edit, SimpleForm, TextInput, NumberInput, SelectInput, BooleanInput } from 'react-admin';
import { PodcastUpdateRequest } from '@/types/api/podcasts-wizard.generated';

export const PodcastEdit: React.FC = () => {
  const handleSubmit = (data: PodcastUpdateRequest) => {
    // ✅ All fields optional for PATCH
    const payload: PodcastUpdateRequest = {
      ...data,
      coverImageData: data.coverImageData // ✅ Correct field name
    };
    return payload;
  };

  return (
    <Edit
      transform={handleSubmit}
      title="Edit Podcast (Wizard)"
    >
      <SimpleForm>
        <TextInput source="title" fullWidth />
        <TextInput source="description" fullWidth multiline />
        <SelectInput source="language" choices={languageChoices} />
        <TextInput source="coverImageData" label="Cover Image (Base64)" fullWidth />
        <NumberInput source="targetDurationMinutes" min={5} max={120} />
        <SelectInput source="episodeFrequency" choices={episodeFrequencyChoices} />

        {/* Show current cover image if exists */}
        <div>
          {/* Display: record.coverImageUrl */}
        </div>

        {/* Segment Mix editor */}
        {/* Publication Schedule editor */}
      </SimpleForm>
    </Edit>
  );
};
```

**Changes**:
- Import `PodcastUpdateRequest` type ✅
- Use correct field names ✅
- Display `coverImageUrl` for current image ✅
- Use `coverImageData` for upload ✅

---

## File 4: Component Updates for Field Name Changes

### Update All Components Using Podcast Fields

**Search and Replace**:
```bash
cd frontend
# Find all usages of old field names
rg "\.createdAt" src/admin/resources/podcasts --type ts
rg "\.coverImage" src/admin/resources/podcasts --type ts
rg "\.updatedAt" src/admin/resources/podcasts --type ts
```

**Replace**:
- `record.createdAt` → `record.createdDate`
- `record.coverImage` → `record.coverImageUrl`
- `record.updatedAt` → Remove (not in contract)

**Example Fixes**:

```typescript
// PodcastList.tsx
<Datagrid>
  <TextField source="title" />
  <TextField source="status" />
  <BooleanField source="isPublic" label="Public" />  {/* ✅ NEW */}
  <BooleanField source="isActive" label="Active" />  {/* ✅ NEW */}
  <DateField source="createdDate" showTime />  {/* ✅ FIXED (was createdAt) */}
  <EditButton />
</Datagrid>

// PodcastShow.tsx
<SimpleShowLayout>
  <TextField source="title" />
  <TextField source="description" />
  <ImageField source="coverImageUrl" label="Cover Image" />  {/* ✅ FIXED (was coverImage) */}
  <BooleanField source="isPublic" label="Public" />  {/* ✅ NEW */}
  <BooleanField source="isActive" label="Active" />  {/* ✅ NEW */}
  <DateField source="createdDate" showTime label="Created" />  {/* ✅ FIXED */}
  <DateField source="archivedAt" showTime label="Archived" />  {/* ✅ Keep */}
</SimpleShowLayout>
```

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
rg "\.createdAt|\.coverImage[^U]|\.updatedAt|rssSourceIds" src/admin/resources/podcasts --type ts
```

**Expected**: 0 results (all old field names removed)

**Note**: `coverImage[^U]` regex excludes `coverImageUrl`, only catches `coverImage`

### 3. Manual Testing Checklist

**Podcast List**:
- [ ] List loads without errors
- [ ] `createdDate` displays correctly (not undefined)
- [ ] `isPublic` field displays (true/false)
- [ ] `isActive` field displays (true/false)
- [ ] No console errors about undefined fields

**Podcast Show**:
- [ ] Detail view loads
- [ ] Cover image displays using `coverImageUrl` field
- [ ] `createdDate` displays correctly
- [ ] `isPublic` status visible
- [ ] `isActive` status visible
- [ ] No reference to `updatedAt` (removed)

**Podcast Create** (if using wizard):
- [ ] Form loads
- [ ] Cover image upload uses `coverImageData` field
- [ ] All required fields validated
- [ ] Submit sends correct field names (camelCase)
- [ ] Backend accepts request without errors

**Podcast Edit** (if using wizard):
- [ ] Form loads with existing data
- [ ] Current cover image displays from `coverImageUrl`
- [ ] New cover image uses `coverImageData`
- [ ] Update saves successfully
- [ ] Backend accepts request without errors

### 4. API Request Inspection

Use browser DevTools Network tab to verify:

**POST /api/v1/podcasts** (Create):
```json
{
  "title": "Test Podcast",
  "description": "Test description",
  "language": "en",
  "coverImageData": "data:image/png;base64,...",  // ✅ camelCase
  "targetDurationMinutes": 20,  // ✅ camelCase
  "episodeFrequency": "weekly",
  "hostCasterId": 1,  // ✅ camelCase
  "guestCasterIds": [2, 3],  // ✅ camelCase
  "contentAreaIds": [1],  // ✅ camelCase
  "segmentMix": {  // ✅ camelCase
    "totalDurationMinutes": 20,
    "segments": { ... }
  }
}
```

**GET /api/v1/podcasts/{id}** (Response):
```json
{
  "podcastId": 1,  // ✅ camelCase
  "userId": 1,
  "title": "Test Podcast",
  "coverImageUrl": "/api/v1/podcasts/1/cover",  // ✅ camelCase (not coverImage)
  "isPublic": false,  // ✅ NEW field
  "isActive": true,  // ✅ NEW field
  "createdDate": "2025-11-14T...",  // ✅ camelCase (not createdAt)
  "archivedAt": null
  // No updatedAt field
}
```

---

## Critical Rules

**DO NOT**:
- ❌ Use old field names (`createdAt`, `coverImage`, `updatedAt`)
- ❌ Reference fields not in contract (`rssSourceIds`)
- ❌ Use `any` types (import from generated types)
- ❌ Mix manual types with generated types inconsistently

**DO**:
- ✅ Import types from `@/types/api/podcasts-wizard.generated`
- ✅ Use contract-compliant field names consistently
- ✅ Add missing fields (`isPublic`, `isActive`)
- ✅ Use `coverImageUrl` for display, `coverImageData` for upload
- ✅ Test all CRUD operations after changes
- ✅ Verify API requests/responses in browser DevTools

---

## Summary of Changes

| File | Changes | Type Imports | Fields Updated |
|------|---------|--------------|----------------|
| types.ts | Field name fixes, add missing, remove extra | 7 types | 6 fields |
| PodcastCreate.tsx | Use correct request type | PodcastCreateRequest | 1 (coverImageData) |
| PodcastEdit.tsx | Use correct request type | PodcastUpdateRequest | 1 (coverImageData) |
| PodcastList.tsx | Sort field, display fields | N/A | 3 (createdDate, isPublic, isActive) |
| PodcastShow.tsx | Display fields | N/A | 3 (coverImageUrl, isPublic, isActive) |
| **TOTAL** | - | **7 types** | **14 changes** |

---

## Field Name Mapping Reference

| Old Field Name | New Field Name | Reason |
|----------------|----------------|--------|
| `createdAt` | `createdDate` | ✅ Match contract |
| `updatedAt` | *REMOVED* | ❌ Not in contract |
| `coverImage` | `coverImageUrl` | ✅ Match contract (response) |
| N/A | `coverImageData` | ✅ New (request only) |
| N/A | `isPublic` | ✅ Missing field added |
| N/A | `isActive` | ✅ Missing field added |
| `rssSourceIds` | *REMOVED* | ❌ Not in contract |

---

## Expected Outcome

After applying these changes:

1. ✅ Frontend uses contract-compliant field names
2. ✅ TypeScript types enforced (no `any`)
3. ✅ Missing fields added (`isPublic`, `isActive`)
4. ✅ Extra fields removed (`updatedAt`, `rssSourceIds`)
5. ✅ Cover image handling correct (URL for display, data for upload)
6. ✅ All CRUD operations work with backend
7. ✅ OpenAPI contract matches actual behavior
8. ✅ No breaking changes (backend already supports camelCase)

---

## Validation Command

After making changes, run:
```bash
cd frontend
npm run typecheck
npm run lint
rg "createdAt|coverImage[^U]|updatedAt|rssSourceIds" src/admin/resources/podcasts --type ts
```

**Expected**:
- TypeScript: ✅ No errors
- Lint: ✅ No errors
- Grep: ✅ 0 matches (all old field names removed)

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/podcasts-wizard-api.yaml`
- **Backend Compliance**: `docs/reports/contract-extraction/podcasts-wizard-backend-updates.md` (100% compliant)
- **Frontend Mismatches**: `docs/reports/contract-extraction/podcasts-wizard-frontend-mismatches.md`
- **Generated Types**: `frontend/src/types/api/podcasts-wizard.generated.ts` (after running type-gen script)

---

## Notes

1. **Backend Already Compliant**: Backend Pydantic models already have 100% camelCase alias configuration. No backend changes needed.

2. **Cover Image Field Duality**:
   - **Upload (Request)**: Use `coverImageData` (base64 string)
   - **Display (Response)**: Use `coverImageUrl` (URL path)

3. **React-Admin ID Mapping**: Frontend uses `id` field for React-Admin compatibility. The dataProvider already maps `podcastId` → `id`. Keep this mapping but add `podcastId` for direct API calls.

4. **Removed Fields**:
   - `updatedAt`: Not in contract (backend doesn't track last update time)
   - `rssSourceIds`: Not in Podcasts Wizard contract (may be in different contract)

5. **Testing**: Test with real backend API, not mocks, to ensure compatibility.

---

**Agent Instructions**: Read this entire document, then update frontend files with the exact changes specified above. Start with types.ts, then update all component files that reference the old field names. After each file, run TypeScript type checking. After all files are updated, run the full validation command and perform manual testing of all CRUD operations.
