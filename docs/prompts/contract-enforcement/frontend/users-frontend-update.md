# AI Agent Prompt: Update Frontend for Users API Contract Compliance

**Contract**: `api-contracts/v1/users-api.yaml`
**Generated Types**: `frontend/src/types/api/users.generated.ts`
**Task**: Fix all snake_case field name mismatches and use generated types
**Standard**: OpenAPI contract uses camelCase, frontend must match

---

## Objective

Update the frontend code to use camelCase field names (as defined in the OpenAPI contract) and replace all manual type definitions with auto-generated types from the contract.

**Key Requirements**:
- ✅ Import and use generated types from `@/types/api/users.generated`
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
  UserProfile,
  UserProfileUpdate,
  UserActivityStats,
  UserPreferences,
  UserPreferencesUpdate,
  UserPreferencesReplace,
  AvatarUploadResponse,
  AvatarInfoResponse,
  AdminUserSummary,
  AdminUserCreate,
  AdminUserUpdate,
  ErrorResponse
} from '@/types/api/users.generated';
```

---

## Files to Update

### Summary
- **4 React-Admin resource files** (UserList, UserShow, UserCreate, UserEdit)
- **1 dataProvider file** (query parameters and ID mapping)
- **Total changes**: ~20 field name conversions

---

## File 1: `frontend/src/admin/resources/users/UserList.tsx`

**Issues**:
- Lines 159, 165, 166, 167: snake_case field names in source attributes
- Line 159: snake_case in sort configuration

### Current Code (lines 159-169):
```typescript
<List filters={userFilters} sort={{ field: 'created_at', order: 'DESC' }}>
  <Datagrid rowClick="edit" bulkActionButtons={<UserBulkActionButtons />}>
    <TextField source="email" />
    <TextField source="name" />
    <FunctionField label="Role" render={(record: any) => <RoleField record={record} />} />
    <FunctionField label="Status" render={(record: any) => <StatusField record={record} />} />
    <NumberField source="podcast_count" label="Podcasts" />  {/* ❌ WRONG */}
    <DateField source="created_at" />                         {/* ❌ WRONG */}
    <DateField source="last_login_at" label="Last Login" showTime />  {/* ❌ WRONG */}
    <EditButton />
    <DeleteButton />
  </Datagrid>
</List>
```

### Required Fix:
```typescript
import { AdminUserSummary } from '@/types/api/users.generated';

<List filters={userFilters} sort={{ field: 'createdAt', order: 'DESC' }}>  {/* ✅ CORRECT */}
  <Datagrid rowClick="edit" bulkActionButtons={<UserBulkActionButtons />}>
    <TextField source="email" />
    <TextField source="name" />
    <FunctionField label="Role" render={(record: AdminUserSummary) => <RoleField record={record} />} />
    <FunctionField label="Status" render={(record: AdminUserSummary) => <StatusField record={record} />} />
    <NumberField source="podcastCount" label="Podcasts" />  {/* ✅ CORRECT */}
    <DateField source="createdAt" />                        {/* ✅ CORRECT */}
    <DateField source="lastLoginAt" label="Last Login" showTime />  {/* ✅ CORRECT */}
    <BooleanField source="isVerified" label="Verified" />  {/* ✅ NEW - show verification status */}
    <EditButton />
    <DeleteButton />
  </Datagrid>
</List>
```

**Changes**:
- `created_at` → `createdAt` (2 places: sort field and source attribute)
- `last_login_at` → `lastLoginAt`
- `podcast_count` → `podcastCount`
- Added `isVerified` field (missing from current UI)
- Typed `record` parameter with `AdminUserSummary`

---

## File 2: `frontend/src/admin/resources/users/UserShow.tsx`

**Issues**:
- Lines 11, 12, 13: snake_case field names

### Current Code:
```typescript
export const UserShow = () => (
  <Show>
    <SimpleShowLayout>
      <TextField source="id" />
      <EmailField source="email" />
      <TextField source="name" />
      <ChipField source="role" />
      <ChipField source="status" />
      <NumberField source="podcast_count" label="Podcasts" />  {/* ❌ WRONG */}
      <DateField source="created_at" showTime />               {/* ❌ WRONG */}
      <DateField source="last_login_at" showTime />            {/* ❌ WRONG */}
    </SimpleShowLayout>
  </Show>
);
```

### Required Fix:
```typescript
import { AdminUserSummary } from '@/types/api/users.generated';

export const UserShow = () => (
  <Show>
    <SimpleShowLayout>
      <TextField source="id" />
      <EmailField source="email" />
      <TextField source="name" />
      <ChipField source="role" />
      <ChipField source="status" />
      <BooleanField source="isVerified" label="Email Verified" />  {/* ✅ NEW */}
      <NumberField source="podcastCount" label="Podcasts" />  {/* ✅ CORRECT */}
      <DateField source="createdAt" showTime label="Created" />  {/* ✅ CORRECT */}
      <DateField source="lastLoginAt" showTime label="Last Login" />  {/* ✅ CORRECT */}
    </SimpleShowLayout>
  </Show>
);
```

**Changes**:
- `created_at` → `createdAt`
- `last_login_at` → `lastLoginAt`
- `podcast_count` → `podcastCount`
- Added `isVerified` field

---

## File 3: `frontend/src/admin/resources/users/UserCreate.tsx`

**Issues**:
- Line 17: snake_case field name
- Line 8: Password validation too weak (minLength 8 vs required 12)

### Current Code:
```typescript
export const UserCreate = () => (
  <Create>
    <SimpleForm>
      <TextInput source="email" validate={[required(), email()]} fullWidth />
      <TextInput source="name" fullWidth />
      <PasswordInput source="password" validate={[required(), minLength(8)]} fullWidth />  {/* ❌ WRONG - should be 12 */}
      <SelectInput source="role" choices={[...]} defaultValue="user" validate={required()} />
      <SelectInput source="status" choices={[...]} defaultValue="active" validate={required()} />
      <BooleanInput source="send_welcome_email" defaultValue={true} />  {/* ❌ WRONG */}
    </SimpleForm>
  </Create>
);
```

### Required Fix:
```typescript
import { AdminUserCreate } from '@/types/api/users.generated';

// Custom password validator matching backend requirements
const validatePassword = (value: string) => {
  if (!value) return undefined;
  if (value.length < 12) {
    return 'Password must be at least 12 characters long';
  }
  if (!/[A-Z]/.test(value)) {
    return 'Password must contain at least one uppercase letter';
  }
  if (!/[a-z]/.test(value)) {
    return 'Password must contain at least one lowercase letter';
  }
  if (!/\d/.test(value)) {
    return 'Password must contain at least one digit';
  }
  if (!/[!@#$%^&*(),.?":{}|<>]/.test(value)) {
    return 'Password must contain at least one special character';
  }
  return undefined;
};

export const UserCreate = () => (
  <Create>
    <SimpleForm>
      <TextInput source="email" validate={[required(), email()]} fullWidth />
      <TextInput source="name" fullWidth />
      <PasswordInput
        source="password"
        validate={[required(), validatePassword]}  {/* ✅ CORRECT - 12 chars + complexity */}
        fullWidth
        helperText="Min 12 chars, uppercase, lowercase, digit, special character"
      />
      <SelectInput source="role" choices={[...]} defaultValue="user" validate={required()} />
      <SelectInput source="status" choices={[...]} defaultValue="active" validate={required()} />
      <BooleanInput source="sendWelcomeEmail" defaultValue={true} />  {/* ✅ CORRECT */}
    </SimpleForm>
  </Create>
);
```

**Changes**:
- `send_welcome_email` → `sendWelcomeEmail`
- `minLength(8)` → `validatePassword` (12 chars + complexity requirements)
- Added password strength helper text

---

## File 4: `frontend/src/admin/dataProvider.ts`

**Issues**:
- Lines 80, 81: snake_case query parameters
- Line 49: snake_case ID field mapping

### Issue 4.1: Query Parameters

**Current Code** (lines 80-81):
```typescript
const query = {
  page: page,
  limit: perPage,
  sort_field: convertSortField(resource, field),  // ❌ WRONG
  sort_order: order,                              // ❌ WRONG
  ...params.filter,
};
```

**Required Fix**:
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

### Issue 4.2: ID Field Mapping

**Current Code** (line 49):
```typescript
const idFieldMap: Record<string, string> = {
  'rss-sources': 'rss_id',        // ❌ WRONG
  'casters': 'caster_id',          // ❌ WRONG
  'podcasts': 'podcast_id',        // ❌ WRONG
  'episodes': 'episode_id',        // ❌ WRONG
  'users': 'user_id',              // ❌ WRONG
  'llm-configs': 'llm_config_id',  // ❌ WRONG
  'task-queue': 'task_id',         // ❌ WRONG
  'scheduled-tasks': 'schedule_id', // ❌ WRONG
};
```

**Required Fix**:
```typescript
const idFieldMap: Record<string, string> = {
  'rss-sources': 'rssId',        // ✅ CORRECT (note: backend may still use snake_case - check contracts)
  'casters': 'casterId',         // ✅ CORRECT
  'podcasts': 'podcastId',       // ✅ CORRECT
  'episodes': 'episodeId',       // ✅ CORRECT
  'users': 'userId',             // ✅ CORRECT
  'llm-configs': 'llmConfigId',  // ✅ CORRECT
  'task-queue': 'taskId',        // ✅ CORRECT
  'scheduled-tasks': 'scheduleId', // ✅ CORRECT
};
```

**Note**: This fix assumes ALL resource contracts use camelCase for ID fields. Verify each contract before applying. For Users API specifically, the contract uses `id` (not `userId`) in AdminUserSummary, so this mapping might not be needed for users resource.

**Alternative** (if backend returns `id`):
```typescript
const idFieldMap: Record<string, string> = {
  // Most resources use 'id' field directly, no mapping needed
  'rss-sources': 'id',  // If contract specifies 'id'
  'casters': 'id',
  'podcasts': 'id',
  'episodes': 'id',
  'users': 'id',
  // ... etc
};
```

---

## Search and Replace Commands

To help automate the updates, use these search patterns:

### 1. Find all snake_case field usages (Users-specific):
```bash
cd /home/user/podforger/frontend

# Find all files with snake_case user field names
rg "created_at|last_login_at|podcast_count|user_id|send_welcome_email|sort_field|sort_order|is_verified" \
   src/admin/resources/users/ \
   src/admin/dataProvider.ts \
   --type ts -l
```

### 2. Replace patterns (use your editor's find/replace):

**Pattern 1: User List/Show Fields**
- Find: `source="created_at"`
- Replace: `source="createdAt"`

- Find: `source="last_login_at"`
- Replace: `source="lastLoginAt"`

- Find: `source="podcast_count"`
- Replace: `source="podcastCount"`

- Find: `source="is_verified"`
- Replace: `source="isVerified"`

**Pattern 2: User Create Fields**
- Find: `source="send_welcome_email"`
- Replace: `source="sendWelcomeEmail"`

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
rg "from '@/types/api/users.generated'" src/ --type ts
```

**Expected**: At least 3 files importing generated types

### 3. No Snake Case Usage
```bash
# Verify no snake_case field access (users fields)
rg "\.created_at|\.last_login_at|\.podcast_count|\.send_welcome_email" src/admin/resources/users/ --type ts
```

**Expected**: 0 results (all converted to camelCase)

### 4. React-Admin Source Attributes
```bash
# Find any remaining snake_case in source attributes (users)
rg 'source="[a-z]+_[a-z_]+"' src/admin/resources/users/ --type tsx
```

**Expected**: 0 results (all converted to camelCase)

---

## Validation Steps

1. **User List View**:
   - Navigate to `/admin/users`
   - User list should display without errors
   - All columns should render correctly (email, name, role, status, podcastCount, createdAt, lastLoginAt, isVerified)
   - Sorting by "createdAt" should work
   - No console errors about missing fields

2. **User Detail View**:
   - Click on a user to view details
   - All fields should display correctly
   - isVerified badge should show
   - No console errors

3. **User Creation**:
   - Click "Create" button
   - Fill form with valid data
   - Password validation should require 12+ chars with complexity
   - sendWelcomeEmail checkbox should work
   - Submit should succeed
   - Backend should accept camelCase fields

4. **Data Provider**:
   - Test pagination (should send `page`, `limit`)
   - Test sorting (should send `sortField`, `sortOrder`)
   - Test filtering (should work correctly)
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
- ✅ Add missing fields (isVerified) where appropriate

---

## Summary of Changes

| File | Changes Required | Fields Updated |
|------|-----------------|----------------|
| UserList.tsx | Fix source attributes, sort field, add isVerified | created_at, last_login_at, podcast_count, is_verified (new) |
| UserShow.tsx | Fix source attributes, add isVerified | created_at, last_login_at, podcast_count, is_verified (new) |
| UserCreate.tsx | Fix field, update password validation | send_welcome_email, password validator |
| dataProvider.ts | Fix query params, ID mapping | sort_field, sort_order, user_id |

**Total Files**: 4
**Total Field Conversions**: 15+

---

## Optional Enhancement: User Profile Management UI

The Users API contract includes user profile endpoints (`/api/v1/users/me/*`) that are not currently implemented in the frontend. Consider creating these components:

### ProfileSettings Component (Optional)

```typescript
// frontend/src/components/UserProfile/ProfileSettings.tsx
import { useEffect, useState } from 'react';
import { UserProfile, UserProfileUpdate } from '@/types/api/users.generated';

export const ProfileSettings = () => {
  const [profile, setProfile] = useState<UserProfile | null>(null);

  useEffect(() => {
    fetch('/api/v1/users/me/profile', {
      headers: { Authorization: `Bearer ${getToken()}` }
    })
    .then(res => res.json())
    .then((data: UserProfile) => setProfile(data));
  }, []);

  const handleUpdate = async (updates: Partial<UserProfileUpdate>) => {
    const response = await fetch('/api/v1/users/me/profile', {
      method: 'PATCH',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${getToken()}`
      },
      body: JSON.stringify(updates)  // TypeScript validates camelCase
    });
    const updated: UserProfile = await response.json();
    setProfile(updated);
  };

  // Render profile form with firstName, lastName, timezone, etc.
};
```

### PreferencesSettings Component (Optional)

```typescript
// frontend/src/components/UserProfile/PreferencesSettings.tsx
import { UserPreferences, UserPreferencesUpdate } from '@/types/api/users.generated';

export const PreferencesSettings = () => {
  // Similar pattern - fetch from /api/v1/users/me/preferences
  // Update with PATCH /api/v1/users/me/preferences
  // Use generated types for type safety
};
```

**Note**: These are optional enhancements. The current task focuses on fixing admin user management. User profile UI can be implemented later.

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
8. ✅ Password validation matches backend requirements

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/users-api.yaml`
- **Generated Types**: `frontend/src/types/api/users.generated.ts`
- **Frontend Mismatches Report**: `docs/reports/contract-extraction/users-frontend-mismatches.md`
- **Backend Updates**: `docs/reports/contract-extraction/users-backend-updates.md`

---

**Agent Instructions**: Read this entire document, then update all 4 frontend files with the exact changes specified above. Use the generated types from `@/types/api/users.generated` and replace all snake_case field names with camelCase equivalents. Pay special attention to password validation requirements (12 chars + complexity).
