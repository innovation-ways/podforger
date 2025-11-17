# AI Agent Prompt: Update Frontend for Casters API Contract Enforcement

**Contract**: `api-contracts/v1/casters-api.yaml`
**Generated Types**: `frontend/src/types/api/casters.generated.ts` (created by type-gen script)
**Reference**: `docs/reports/contract-extraction/casters-frontend-mismatches.md`
**Backend Updates**: `docs/prompts/contract-enforcement/backend/casters-backend-update.md`

---

## ⚠️ PREREQUISITES - READ THIS FIRST

**CRITICAL**: Before starting this task:

1. ✅ **Backend Changes MUST Be Deployed First**:
   - All Pydantic models updated with `Field(alias="camelCase")` or `serialization_alias`
   - Backend accepts BOTH snake_case AND camelCase
   - See: `docs/prompts/contract-enforcement/backend/casters-backend-update.md`

2. ✅ **TypeScript Types Generated**:
   - Run: `bash docs/prompts/contract-enforcement/commands/casters-type-gen.sh`
   - Verify: `frontend/src/types/api/casters.generated.ts` exists
   - 8 TypeScript interfaces generated

3. ✅ **Backward Compatibility**:
   - Backend supports BOTH naming conventions
   - Frontend can switch to camelCase immediately
   - No runtime errors during transition

**If any prerequisite is NOT met, STOP and complete prerequisites first.**

---

## Executive Summary

**Objective**: Update frontend Casters TypeScript types and components to use camelCase field names matching the OpenAPI contract.

**Scope**:
- **~15 files** to update across frontend
- **~40 field name changes** from snake_case to camelCase
- **Moderate complexity** - CRUD operations + file uploads + public browsing

**Impact**:
- 🔴 **CRITICAL**: Caster types and API hooks (3 files)
- 🟠 **HIGH**: Admin panel React-Admin components (4 files)
- 🟡 **MEDIUM**: Wizard components, reference browsing (5 files)
- 🟢 **LOW**: Mock data, tests (3 files)

**Estimated Effort**: 1.5-2 hours
**Testing Required**: TypeScript validation + E2E tests + manual testing

---

## Critical Field Name Changes Reference

### Caster Core Fields (14 fields - Most Common)

```typescript
// 🔴 CRITICAL - Used in 10+ files
caster_id → casterId
caster_name → casterName
caster_bio → casterBio

// Voice configuration (7 fields)
voice_file → voiceFile
voice_provider → voiceProvider
voice_filename → voiceFilename
voice_speed → voiceSpeed
voice_pitch → voicePitch

// Metadata (5 fields)
language_code → languageCode
personality_traits → personalityTraits
expertise_areas → expertiseAreas  // Note: array type
is_active → isActive
created_date → createdDate
```

### Request Fields (CasterCreateRequest, CasterUpdateRequest)

```typescript
// Same as core fields, plus:
podcast_id → podcastId
```

### Caster Reference Fields (14 fields - Public Browsing)

```typescript
caster_ref_id → casterRefId
caster_name → casterName
voice_provider → voiceProvider
voice_model → voiceModel
voice_filename → voiceFilename
personality_traits → personalityTraits
speaking_style → speakingStyle
age_range → ageRange
is_active → isActive
created_at → createdAt
updated_at → updatedAt
```

### Statistics Fields

```typescript
total_casters → totalCasters
active_casters → activeCasters
voice_providers → voiceProviders
```

### Pagination Fields

```typescript
total_count → totalCount
page_size → pageSize
```

---

## Files to Update (~15 files)

### Phase 1: Core Types (2 files) - HIGHEST PRIORITY

**File 1: `frontend/lib/types/caster.ts`** (if exists)
- **Impact**: 🔴 CRITICAL - Replace manual types with generated types
- **Changes**: Import and re-export from `@/types/api/casters.generated`

**File 2: `frontend/lib/hooks/useCasters.ts`** (if exists)
- **Impact**: 🔴 CRITICAL - All caster data fetching
- **Changes**: Update type imports, field references

### Phase 2: Admin Panel (4 files) - HIGH PRIORITY

**File 3: `frontend/src/admin/resources/casters/CasterList.tsx`**
- **Changes**: React-Admin source props to camelCase
- **Impact**: 🟠 HIGH - Admin caster list view

**File 4: `frontend/src/admin/resources/casters/CasterShow.tsx`**
- **Changes**: React-Admin source props to camelCase
- **Impact**: 🟠 HIGH - Admin caster detail view

**File 5: `frontend/src/admin/resources/casters/CasterEdit.tsx`**
- **Changes**: Form field names to camelCase
- **Impact**: 🟠 HIGH - Admin edit form

**File 6: `frontend/src/admin/resources/casters/CasterCreate.tsx`**
- **Changes**: Form field names to camelCase
- **Impact**: 🟠 HIGH - Admin create form

### Phase 3: User-Facing Components (5 files) - MEDIUM PRIORITY

**File 7: `frontend/components/wizard/CasterSelection.tsx`** (if exists)
- **Changes**: Caster field references in podcast wizard
- **Impact**: 🟡 MEDIUM - Wizard step

**File 8: `frontend/components/casters/CasterCard.tsx`** (if exists)
- **Changes**: Caster display fields
- **Impact**: 🟡 MEDIUM - UI component

**File 9: `frontend/components/casters/CasterReferenceBrowser.tsx`** (if exists)
- **Changes**: Public caster reference fields
- **Impact**: 🟡 MEDIUM - Public browsing

**File 10: `frontend/components/casters/VoicePreview.tsx`** (if exists)
- **Changes**: Voice configuration fields
- **Impact**: 🟡 MEDIUM - Voice preview

**File 11: `frontend/lib/api/castersApi.ts`** (if exists)
- **Changes**: API request/response field names
- **Impact**: 🟡 MEDIUM - API layer

### Phase 4: Mock Data & Tests (3 files) - LOW PRIORITY

**File 12: `frontend/lib/mock-data/casters.ts`** (if exists)
- **Changes**: Update mock data to camelCase
- **Impact**: 🟢 LOW - Development only

**File 13: `frontend/tests/e2e/specs/casters.spec.ts`** (if exists)
- **Changes**: Field assertions in tests
- **Impact**: 🟢 LOW - E2E tests

**File 14-15: Other caster-related files**
- **Changes**: Various field updates
- **Impact**: Varies

---

## Detailed Implementation Guide

### File 1: `frontend/lib/types/caster.ts` - CRITICAL

**Target State** (replace manual types with generated):

```typescript
/**
 * Caster Management Types
 *
 * ✅ UPDATED: Using generated types from OpenAPI contract
 * Contract: api-contracts/v1/casters-api.yaml
 * Generated: frontend/src/types/api/casters.generated.ts
 */

// ========================================
// Import Generated Types from Contract
// ========================================

import type { components } from '@/types/api/casters.generated';

// Request Types
export type CasterCreateRequest = components['schemas']['CasterCreateRequest'];
export type CasterUpdateRequest = components['schemas']['CasterUpdateRequest'];

// Response Types
export type CasterResponse = components['schemas']['CasterResponse'];
export type CasterList = components['schemas']['CasterList'];
export type CasterReferenceSummary = components['schemas']['CasterReferenceSummary'];
export type CasterReferenceListResponse = components['schemas']['CasterReferenceListResponse'];
export type CasterReferenceStatistics = components['schemas']['CasterReferenceStatistics'];

// Error Types
export type ErrorResponse = components['schemas']['ErrorResponse'];

// ========================================
// Type Aliases for Backward Compatibility
// ========================================

/**
 * @deprecated Use CasterResponse instead
 */
export type Caster = CasterResponse;

// ========================================
// Role Enum
// ========================================

export type CasterRole = 'host' | 'guest';

// ========================================
// Filter Types
// ========================================

export interface CasterFilters {
  isActive?: boolean;
  role?: CasterRole;
  languageCode?: string;
}

// ========================================
// Utility Functions
// ========================================

export function formatCasterRole(role: CasterRole): string {
  return role.charAt(0).toUpperCase() + role.slice(1);
}

export function formatVoiceSpeed(speed: number): string {
  if (speed === 100) return 'Normal';
  if (speed < 100) return `Slow (${speed}%)`;
  return `Fast (${speed}%)`;
}

export function formatVoicePitch(pitch: number): string {
  if (pitch === 100) return 'Normal';
  if (pitch < 100) return `Low (${pitch}%)`;
  return `High (${pitch}%)`;
}
```

---

### File 2: `frontend/lib/hooks/useCasters.ts` - CRITICAL

**Example Fix**:

```typescript
// ❌ OLD - Manual types with snake_case
import { Caster } from '@/lib/types/caster';

export function useCasters() {
  return useQuery({
    queryKey: ['casters'],
    queryFn: async () => {
      const data = await apiClient<Caster[]>('/api/v1/casters');
      return data;
    },
  });
}

// ✅ NEW - Generated types with camelCase
import { CasterResponse, CasterList } from '@/lib/types/caster';

export function useCasters(filters?: CasterFilters) {
  return useQuery({
    queryKey: ['casters', filters],
    queryFn: async () => {
      const params = new URLSearchParams();
      if (filters?.isActive !== undefined) {
        params.append('isActive', String(filters.isActive));
      }
      if (filters?.role) {
        params.append('role', filters.role);
      }
      if (filters?.languageCode) {
        params.append('languageCode', filters.languageCode);
      }

      const endpoint = params.toString()
        ? `/api/v1/casters?${params}`
        : '/api/v1/casters';

      return apiClient<CasterList>(endpoint);
    },
  });
}
```

**Create Caster Mutation**:

```typescript
// ❌ OLD - snake_case request
export function useCreateCaster() {
  return useMutation({
    mutationFn: async (data: any) => {
      const formData = new FormData();
      formData.append('caster_name', data.name);  // ❌ snake_case
      formData.append('caster_bio', data.bio);
      formData.append('voice_file', data.voiceFile);
      return apiClient.post('/api/v1/casters', formData);
    },
  });
}

// ✅ NEW - camelCase request
import { CasterCreateRequest, CasterResponse } from '@/lib/types/caster';

export function useCreateCaster() {
  return useMutation({
    mutationFn: async (data: CasterCreateRequest & { voiceFile: File }) => {
      const formData = new FormData();
      formData.append('casterName', data.casterName);  // ✅ camelCase
      formData.append('casterBio', data.casterBio);
      formData.append('role', data.role);
      formData.append('voiceFile', data.voiceFile);
      formData.append('voiceProvider', data.voiceProvider);
      formData.append('voiceFilename', data.voiceFilename);
      formData.append('voiceSpeed', String(data.voiceSpeed || 100));
      formData.append('voicePitch', String(data.voicePitch || 100));
      formData.append('languageCode', data.languageCode || 'en');
      formData.append('isActive', String(data.isActive ?? true));
      formData.append('podcastId', String(data.podcastId));

      if (data.personalityTraits) {
        formData.append('personalityTraits', data.personalityTraits);
      }
      if (data.expertiseAreas) {
        formData.append('expertiseAreas', data.expertiseAreas.join(','));
      }

      return apiClient<CasterResponse>('/api/v1/casters', {
        method: 'POST',
        body: formData,
      });
    },
  });
}
```

---

### Files 3-6: Admin Panel Components (React-Admin)

**File 3: `frontend/src/admin/resources/casters/CasterList.tsx`**:

```typescript
// ❌ OLD - snake_case source props
<Datagrid rowClick="show">
  <TextField source="id" label="ID" />
  <TextField source="caster_name" label="Name" />
  <TextField source="caster_bio" label="Bio" />
  <TextField source="role" label="Role" />
  <TextField source="voice_provider" label="Voice Provider" />
  <NumberField source="voice_speed" label="Speed" />
  <NumberField source="voice_pitch" label="Pitch" />
  <BooleanField source="is_active" label="Active" />
  <DateField source="created_date" label="Created" />
</Datagrid>

// ✅ NEW - camelCase source props
import { CasterResponse } from '@/lib/types/caster';

<Datagrid rowClick="show">
  <TextField source="casterId" label="ID" />
  <TextField source="casterName" label="Name" />
  <TextField source="casterBio" label="Bio" />
  <TextField source="role" label="Role" />
  <TextField source="voiceProvider" label="Voice Provider" />
  <NumberField source="voiceSpeed" label="Speed" />
  <NumberField source="voicePitch" label="Pitch" />
  <BooleanField source="isActive" label="Active" />
  <DateField source="createdDate" label="Created" />
</Datagrid>
```

**File 4: `frontend/src/admin/resources/casters/CasterShow.tsx`**:

```typescript
// ❌ OLD
<SimpleShowLayout>
  <TextField source="id" />
  <TextField source="caster_name" label="Name" />
  <TextField source="caster_bio" label="Biography" />
  <TextField source="role" />
  <TextField source="voice_provider" label="Voice Provider" />
  <TextField source="voice_filename" label="Voice File" />
  <NumberField source="voice_speed" label="Speed" />
  <NumberField source="voice_pitch" label="Pitch" />
  <TextField source="language_code" label="Language" />
  <TextField source="personality_traits" label="Personality" />
  <ArrayField source="expertise_areas" label="Expertise">
    <SingleFieldList>
      <ChipField source="value" />
    </SingleFieldList>
  </ArrayField>
  <BooleanField source="is_active" label="Active" />
  <DateField source="created_date" label="Created" />
</SimpleShowLayout>

// ✅ NEW
import { CasterResponse } from '@/lib/types/caster';

<SimpleShowLayout>
  <TextField source="casterId" />
  <TextField source="casterName" label="Name" />
  <TextField source="casterBio" label="Biography" />
  <TextField source="role" />
  <TextField source="voiceProvider" label="Voice Provider" />
  <TextField source="voiceFilename" label="Voice File" />
  <NumberField source="voiceSpeed" label="Speed" />
  <NumberField source="voicePitch" label="Pitch" />
  <TextField source="languageCode" label="Language" />
  <TextField source="personalityTraits" label="Personality" />
  <ArrayField source="expertiseAreas" label="Expertise">
    <SingleFieldList>
      <ChipField source="value" />
    </SingleFieldList>
  </ArrayField>
  <BooleanField source="isActive" label="Active" />
  <DateField source="createdDate" label="Created" />
</SimpleShowLayout>
```

**File 5: `frontend/src/admin/resources/casters/CasterCreate.tsx`**:

```typescript
// ❌ OLD
<SimpleForm>
  <TextInput source="caster_name" label="Name" required />
  <TextInput source="caster_bio" label="Biography" multiline rows={4} required />
  <SelectInput source="role" choices={roleChoices} required />
  <TextInput source="voice_provider" label="Voice Provider" required />
  <TextInput source="voice_filename" label="Voice Filename" required />
  <NumberInput source="voice_speed" label="Speed (50-200)" min={50} max={200} defaultValue={100} />
  <NumberInput source="voice_pitch" label="Pitch (50-200)" min={50} max={200} defaultValue={100} />
  <TextInput source="language_code" label="Language Code" defaultValue="en" />
  <TextInput source="personality_traits" label="Personality Traits" />
  <ArrayInput source="expertise_areas" label="Expertise Areas">
    <SimpleFormIterator>
      <TextInput source="value" label="Area" />
    </SimpleFormIterator>
  </ArrayInput>
  <BooleanInput source="is_active" label="Active" defaultValue={true} />
  <NumberInput source="podcast_id" label="Podcast ID" required />
</SimpleForm>

// ✅ NEW
import { CasterCreateRequest } from '@/lib/types/caster';

<SimpleForm>
  <TextInput source="casterName" label="Name" required />
  <TextInput source="casterBio" label="Biography" multiline rows={4} required />
  <SelectInput source="role" choices={roleChoices} required />
  <TextInput source="voiceProvider" label="Voice Provider" required />
  <TextInput source="voiceFilename" label="Voice Filename" required />
  <NumberInput source="voiceSpeed" label="Speed (50-200)" min={50} max={200} defaultValue={100} />
  <NumberInput source="voicePitch" label="Pitch (50-200)" min={50} max={200} defaultValue={100} />
  <TextInput source="languageCode" label="Language Code" defaultValue="en" />
  <TextInput source="personalityTraits" label="Personality Traits" />
  <ArrayInput source="expertiseAreas" label="Expertise Areas">
    <SimpleFormIterator>
      <TextInput source="value" label="Area" />
    </SimpleFormIterator>
  </ArrayInput>
  <BooleanInput source="isActive" label="Active" defaultValue={true} />
  <NumberInput source="podcastId" label="Podcast ID" required />
</SimpleForm>
```

---

## Testing Requirements

### Phase 1: TypeScript Validation

```bash
# Run TypeScript compiler
cd frontend
npm run typecheck

# Expected: 0 errors
```

### Phase 2: Search for Remaining snake_case

```bash
# Search for snake_case caster fields
cd frontend
rg "caster_id|caster_name|voice_provider|voice_filename|voice_speed|voice_pitch|language_code|personality_traits|expertise_areas|is_active|created_date|podcast_id|caster_bio" \
  src/ lib/ components/ \
  --type ts --type tsx

# Expected: 0 results (except in comments or strings)
```

### Phase 3: Manual Testing

**Test 1: Caster CRUD** (🔴 CRITICAL):
1. Navigate to Admin → Casters
2. ✅ Verify: Caster list displays with all fields
3. Click "Create"
4. Fill in caster form (name, bio, role, voice config)
5. ✅ Verify: Form submission succeeds
6. ✅ Verify: New caster appears in list
7. Click on caster to view detail
8. ✅ Verify: All fields display correctly
9. Click "Edit"
10. Update voice speed and pitch
11. ✅ Verify: Update succeeds
12. Delete caster (soft delete)
13. ✅ Verify: Caster marked as inactive

**Test 2: Caster Reference Browsing** (🟡 MEDIUM):
1. Navigate to Caster References page (if exists)
2. ✅ Verify: Public caster references load
3. Apply filters (language, voice provider)
4. ✅ Verify: Filtered results display
5. View caster reference detail
6. ✅ Verify: All metadata displays correctly

**Test 3: Voice Configuration** (🟠 HIGH):
1. Create/edit caster
2. Set voice speed to 120 (fast)
3. Set voice pitch to 90 (low)
4. ✅ Verify: Values saved correctly
5. Preview voice (if preview feature exists)
6. ✅ Verify: Voice settings applied

---

## DO's and DON'Ts

### ✅ DO:

1. **Import Generated Types**:
   ```typescript
   import { CasterResponse, CasterCreateRequest } from '@/lib/types/caster';
   ```

2. **Use camelCase Field Names**:
   ```typescript
   caster.casterId
   caster.casterName
   caster.voiceProvider
   caster.expertiseAreas
   ```

3. **Update React-Admin source Props**:
   ```typescript
   <TextField source="casterName" />
   <NumberField source="voiceSpeed" />
   ```

4. **Handle expertiseAreas as Array**:
   ```typescript
   // In request
   formData.append('expertiseAreas', data.expertiseAreas.join(','));

   // In component
   caster.expertiseAreas?.map(area => <Chip key={area} label={area} />)
   ```

### ❌ DON'T:

1. **Don't Use snake_case**:
   ```typescript
   caster.caster_id  // ❌ WRONG
   caster.voice_provider  // ❌ WRONG
   ```

2. **Don't Create Manual Types**:
   ```typescript
   interface Caster { ... }  // ❌ WRONG - use generated
   ```

3. **Don't Mix Naming Conventions**:
   ```typescript
   {
     casterId: 1,        // ✅ Good
     caster_name: "Alex"  // ❌ Mixed - inconsistent!
   }
   ```

4. **Don't Forget Multipart/Form-Data**:
   ```typescript
   // ❌ WRONG - Using JSON for file upload
   fetch('/api/v1/casters', {
     method: 'POST',
     headers: { 'Content-Type': 'application/json' },
     body: JSON.stringify(data)
   });

   // ✅ CORRECT - Using FormData for file upload
   const formData = new FormData();
   formData.append('voiceFile', file);
   formData.append('casterName', name);
   ```

---

## Summary

| Phase | Files | Priority | Estimated Time |
|-------|-------|----------|----------------|
| Phase 1: Core Types | 2 | 🔴 CRITICAL | 20 min |
| Phase 2: Admin Panel | 4 | 🟠 HIGH | 40 min |
| Phase 3: User Components | 5 | 🟡 MEDIUM | 30 min |
| Phase 4: Mock/Tests | 3 | 🟢 LOW | 15 min |
| **Total** | **~14** | | **~1.75 hours** |

**Field Changes**: ~40 fields from snake_case to camelCase

**Success Criteria**:
- ✅ TypeScript compilation: 0 errors
- ✅ snake_case search: 0 results
- ✅ Caster CRUD: Fully functional
- ✅ Voice configuration: Speed/pitch working
- ✅ File uploads: Multipart form-data working
- ✅ Admin panel: All operations working
- ✅ Public browsing: Caster references loading

---

## Rollback Procedure

If issues occur:

1. **Immediate Rollback**:
   ```bash
   git revert HEAD
   git push
   ```

2. **Verify Backend Compatibility**:
   - Backend MUST support BOTH snake_case AND camelCase
   - Check Pydantic Field(alias=...) configuration

3. **Re-deploy Frontend**:
   ```bash
   npm run build
   npm run deploy
   ```

---

## Additional Notes

- **File Upload**: Main API uses multipart/form-data, admin API uses JSON
- **Voice Files**: Stored in S3, `voiceFile` field contains S3 URL
- **Soft Delete**: DELETE endpoints set `isActive=false`, not hard delete
- **Public Endpoints**: Caster References do not require authentication
- **Role Enum**: Only 'host' and 'guest' are valid roles
- **Voice Speed/Pitch**: Range 50-200, 100 is normal

**Questions? Check**:
- Contract: `api-contracts/v1/casters-api.yaml`
- Backend updates: `docs/prompts/contract-enforcement/backend/casters-backend-update.md`
- Type generation: `bash docs/prompts/contract-enforcement/commands/casters-type-gen.sh`
