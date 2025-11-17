# Users API - Frontend Compliance Report

**Generated**: 2025-11-14
**Contract**: `api-contracts/v1/users-api.yaml`
**Frontend Scanned**: `frontend/src/admin/resources/users/`
**Extraction Date**: 2025-11-14

---

## Executive Summary

- **Total Endpoints in Contract**: 17
- **Frontend API Calls Found**: 7 (via React-Admin dataProvider)
- **CRITICAL Issues (Field Name Mismatches)**: 5
- **HIGH Issues (Missing Fields)**: 2
- **MEDIUM Issues**: 1
- **Compliance Status**: ❌ **FAILING**

**Impact**: Frontend will experience **400 Bad Request errors** when backend enforces camelCase-only field names. All user management operations are currently broken or will break when backend is updated.

---

## CRITICAL Issues (Field Name Mismatches)

### Issue 1: UserList.tsx - snake_case field references

**File**: `frontend/src/admin/resources/users/UserList.tsx`
**Lines**: 159, 165, 166, 167

**Current Code**:
```typescript
<List filters={userFilters} sort={{ field: 'created_at', order: 'DESC' }}>
  <Datagrid rowClick="edit" bulkActionButtons={<UserBulkActionButtons />}>
    <TextField source="email" />
    <TextField source="name" />
    <FunctionField label="Role" render={(record: any) => <RoleField record={record} />} />
    <FunctionField label="Status" render={(record: any) => <StatusField record={record} />} />
    <NumberField source="podcast_count" label="Podcasts" />  {/* ❌ snake_case */}
    <DateField source="created_at" />                         {/* ❌ snake_case */}
    <DateField source="last_login_at" label="Last Login" showTime />  {/* ❌ snake_case */}
    <EditButton />
    <DeleteButton />
  </Datagrid>
</List>
```

**Required Fix**:
```typescript
<List filters={userFilters} sort={{ field: 'createdAt', order: 'DESC' }}>  {/* ✅ camelCase */}
  <Datagrid rowClick="edit" bulkActionButtons={<UserBulkActionButtons />}>
    <TextField source="email" />
    <TextField source="name" />
    <FunctionField label="Role" render={(record: any) => <RoleField record={record} />} />
    <FunctionField label="Status" render={(record: any) => <StatusField record={record} />} />
    <NumberField source="podcastCount" label="Podcasts" />  {/* ✅ camelCase */}
    <DateField source="createdAt" />                        {/* ✅ camelCase */}
    <DateField source="lastLoginAt" label="Last Login" showTime />  {/* ✅ camelCase */}
    <EditButton />
    <DeleteButton />
  </Datagrid>
</List>
```

**Fields to Update**:
- `created_at` → `createdAt`
- `last_login_at` → `lastLoginAt`
- `podcast_count` → `podcastCount`

**Impact**: 🔴 CRITICAL - List view will not display these fields, sorting by `created_at` will fail
**Severity**: 🔴 CRITICAL
**Must Fix Before**: Backend Field(alias="...") updates

---

### Issue 2: UserShow.tsx - snake_case field references

**File**: `frontend/src/admin/resources/users/UserShow.tsx`
**Lines**: 11, 12, 13

**Current Code**:
```typescript
export const UserShow = () => (
  <Show>
    <SimpleShowLayout>
      <TextField source="id" />
      <EmailField source="email" />
      <TextField source="name" />
      <ChipField source="role" />
      <ChipField source="status" />
      <NumberField source="podcast_count" label="Podcasts" />  {/* ❌ snake_case */}
      <DateField source="created_at" showTime />               {/* ❌ snake_case */}
      <DateField source="last_login_at" showTime />            {/* ❌ snake_case */}
    </SimpleShowLayout>
  </Show>
);
```

**Required Fix**:
```typescript
export const UserShow = () => (
  <Show>
    <SimpleShowLayout>
      <TextField source="id" />
      <EmailField source="email" />
      <TextField source="name" />
      <ChipField source="role" />
      <ChipField source="status" />
      <NumberField source="podcastCount" label="Podcasts" />  {/* ✅ camelCase */}
      <DateField source="createdAt" showTime />               {/* ✅ camelCase */}
      <DateField source="lastLoginAt" showTime />             {/* ✅ camelCase */}
    </SimpleShowLayout>
  </Show>
);
```

**Impact**: 🔴 CRITICAL - Detail view will not display these fields
**Severity**: 🔴 CRITICAL
**Must Fix Before**: Backend Field(alias="...") updates

---

### Issue 3: UserCreate.tsx - snake_case field in request

**File**: `frontend/src/admin/resources/users/UserCreate.tsx`
**Line**: 17

**Current Code**:
```typescript
export const UserCreate = () => (
  <Create>
    <SimpleForm>
      <TextInput source="email" validate={[required(), email()]} fullWidth />
      <TextInput source="name" fullWidth />
      <PasswordInput source="password" validate={[required(), minLength(8)]} fullWidth />
      <SelectInput source="role" choices={[...]} defaultValue="user" validate={required()} />
      <SelectInput source="status" choices={[...]} defaultValue="active" validate={required()} />
      <BooleanInput source="send_welcome_email" defaultValue={true} />  {/* ❌ snake_case */}
    </SimpleForm>
  </Create>
);
```

**Required Fix**:
```typescript
export const UserCreate = () => (
  <Create>
    <SimpleForm>
      <TextInput source="email" validate={[required(), email()]} fullWidth />
      <TextInput source="name" fullWidth />
      <PasswordInput source="password" validate={[required(), minLength(8)]} fullWidth />
      <SelectInput source="role" choices={[...]} defaultValue="user" validate={required()} />
      <SelectInput source="status" choices={[...]} defaultValue="active" validate={required()} />
      <BooleanInput source="sendWelcomeEmail" defaultValue={true} />  {/* ✅ camelCase */}
    </SimpleForm>
  </Create>
);
```

**Impact**: 🔴 CRITICAL - Backend will reject `send_welcome_email` field (400 Bad Request)
**Severity**: 🔴 CRITICAL
**Must Fix Before**: User creation functionality is deployed

---

### Issue 4: dataProvider.ts - snake_case query parameters

**File**: `frontend/src/admin/dataProvider.ts`
**Lines**: 80, 81, 116, 117

**Current Code**:
```typescript
getList: (resource, params) => {
  const { page = 1, perPage = 10 } = params.pagination || {};
  const { field = 'id', order = 'ASC' } = params.sort || {};
  const query = {
    page: page,
    limit: perPage,
    sort_field: convertSortField(resource, field),  // ❌ snake_case
    sort_order: order,                              // ❌ snake_case
    ...params.filter,
  };
  const url = `${apiUrl}/admin/${resource}?${queryString.stringify(query)}`;
  // ...
}
```

**Required Fix**:
```typescript
getList: (resource, params) => {
  const { page = 1, perPage = 10 } = params.pagination || {};
  const { field = 'id', order = 'ASC' } = params.sort || {};
  const query = {
    page: page,
    limit: perPage,
    sortField: convertSortField(resource, field),  // ✅ camelCase
    sortOrder: order,                              // ✅ camelCase
    ...params.filter,
  };
  const url = `${apiUrl}/admin/${resource}?${queryString.stringify(query)}`;
  // ...
}
```

**Note**: Backend contract specifies query parameters as `sortField` and `sortOrder` but backend implementation currently uses `sort_field` and `sort_order`. Backend needs updating.

**Impact**: 🟠 HIGH - Sorting and filtering will fail if backend is updated to camelCase
**Severity**: 🟠 HIGH
**Must Fix Before**: Backend query parameter standardization

---

### Issue 5: dataProvider.ts - user_id mapping

**File**: `frontend/src/admin/dataProvider.ts`
**Line**: 49

**Current Code**:
```typescript
const idFieldMap: Record<string, string> = {
  'rss-sources': 'rss_id',
  'casters': 'caster_id',
  'podcasts': 'podcast_id',
  'episodes': 'episode_id',
  'users': 'user_id',  // ❌ snake_case
  'llm-configs': 'llm_config_id',
  'task-queue': 'task_id',
  'scheduled-tasks': 'schedule_id',
};
```

**Required Fix**:
```typescript
const idFieldMap: Record<string, string> = {
  'rss-sources': 'rssId',        // ✅ camelCase
  'casters': 'casterId',         // ✅ camelCase
  'podcasts': 'podcastId',       // ✅ camelCase
  'episodes': 'episodeId',       // ✅ camelCase
  'users': 'userId',             // ✅ camelCase
  'llm-configs': 'llmConfigId',  // ✅ camelCase
  'task-queue': 'taskId',        // ✅ camelCase
  'scheduled-tasks': 'scheduleId', // ✅ camelCase
};
```

**Impact**: 🔴 CRITICAL - ID field mapping will fail if backend returns camelCase IDs
**Severity**: 🔴 CRITICAL
**Must Fix Before**: Backend standardization across ALL resources

---

## HIGH Issues (Missing Fields)

### Issue 6: UserList/UserShow - Missing user profile fields

**Files**:
- `frontend/src/admin/resources/users/UserList.tsx`
- `frontend/src/admin/resources/users/UserShow.tsx`

**Current State**: Frontend only displays basic user fields:
- ✅ `id`, `email`, `name`, `role`, `status`
- ✅ `podcastCount`, `createdAt`, `lastLoginAt`

**Missing Contract Fields**:
- ❌ `isVerified` (boolean) - Email verification status
- ❌ `firstName` (string) - User first name
- ❌ `lastName` (string) - User last name
- ❌ `timezone` (string) - User timezone
- ❌ `country` (string) - User country code
- ❌ `preferredLanguage` (string) - User language preference
- ❌ `hasAvatar` (boolean) - Avatar status

**Contract Response Fields** (AdminUserSummary):
```yaml
AdminUserSummary:
  properties:
    id: integer
    email: string
    name: string
    role: string
    status: string
    isVerified: boolean       # ❌ Missing in frontend
    podcastCount: integer
    lastLoginAt: string
    createdAt: string
```

**Contract Response Fields** (UserProfile - /api/v1/users/me/profile):
```yaml
UserProfile:
  properties:
    userId: integer
    email: string
    firstName: string         # ❌ Missing in frontend
    lastName: string          # ❌ Missing in frontend
    role: string
    isActive: boolean
    isVerified: boolean       # ❌ Missing in frontend
    timezone: string          # ❌ Missing in frontend
    country: string           # ❌ Missing in frontend
    preferredLanguage: string # ❌ Missing in frontend
    hasAvatar: boolean        # ❌ Missing in frontend
    createdDate: string
    lastLogin: string
```

**Impact**: 🟠 HIGH - Frontend UI is incomplete, users cannot see/edit important profile fields
**Severity**: 🟠 HIGH
**Fix**: Add missing fields to UserList, UserShow, UserEdit components

**Recommendation**: Add columns to UserList:
```typescript
<Datagrid>
  {/* ... existing fields ... */}
  <BooleanField source="isVerified" label="Verified" />
  <TextField source="timezone" />
  <TextField source="country" />
  <TextField source="preferredLanguage" label="Language" />
  <BooleanField source="hasAvatar" label="Avatar" />
</Datagrid>
```

---

### Issue 7: No User Profile Management UI

**Missing Endpoints**: Frontend does not implement User Profile API endpoints:
- ❌ GET `/api/v1/users/me/profile` - Get authenticated user's profile
- ❌ PATCH `/api/v1/users/me/profile` - Update profile
- ❌ GET `/api/v1/users/me/activity` - Activity stats
- ❌ GET `/api/v1/users/me/preferences` - User preferences
- ❌ PATCH `/api/v1/users/me/preferences` - Update preferences
- ❌ POST `/api/v1/users/me/avatar` - Upload avatar
- ❌ GET `/api/v1/users/me/avatar` - Get avatar
- ❌ DELETE `/api/v1/users/me/avatar` - Delete avatar

**Impact**: 🟠 HIGH - Users cannot manage their own profiles, preferences, or avatars
**Severity**: 🟠 HIGH
**Fix**: Create UserProfile component for self-service profile management

**Recommendation**: Create new components:
- `frontend/src/components/UserProfile/ProfileSettings.tsx`
- `frontend/src/components/UserProfile/PreferencesSettings.tsx`
- `frontend/src/components/UserProfile/AvatarUpload.tsx`

---

## MEDIUM Issues

### Issue 8: Password validation mismatch

**File**: `frontend/src/admin/resources/users/UserCreate.tsx`
**Line**: 8

**Current Code**:
```typescript
<PasswordInput source="password" validate={[required(), minLength(8)]} fullWidth />
```

**Contract Requirement**:
```yaml
AdminUserCreate:
  properties:
    password:
      type: string
      minLength: 12  # ❌ Frontend validates 8, contract requires 12
```

**Backend Validation** (`backend/app/schemas/user.py:57`):
```python
password: str = Field(..., min_length=12, max_length=128)

@field_validator("password")
def validate_password_strength(cls, v: str) -> str:
    if len(v) < 12:
        raise ValueError("Password must be at least 12 characters long")
    # Also requires: uppercase, lowercase, digit, special character
```

**Impact**: 🟡 MEDIUM - Frontend allows weak passwords that backend will reject
**Severity**: 🟡 MEDIUM
**Fix**: Update frontend validation to match backend requirements

**Required Fix**:
```typescript
// Add custom password validator
const validatePassword = (value: string) => {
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

<PasswordInput
  source="password"
  validate={[required(), validatePassword]}
  fullWidth
  helperText="Min 12 chars, uppercase, lowercase, digit, special character"
/>
```

---

## Recommendations

### Immediate Actions (CRITICAL Fixes - Must Do First)

#### 1. Fix Field Name Mismatches in Frontend

**Affected Files**:
- `frontend/src/admin/resources/users/UserList.tsx`
- `frontend/src/admin/resources/users/UserShow.tsx`
- `frontend/src/admin/resources/users/UserCreate.tsx`
- `frontend/src/admin/dataProvider.ts`

**Search and Replace**:
```bash
# Find all snake_case occurrences in user files
rg "created_at|last_login_at|podcast_count|user_id|send_welcome_email|sort_field|sort_order" \
   frontend/src/admin/resources/users/ \
   frontend/src/admin/dataProvider.ts \
   --type ts
```

**Replacements**:
- `created_at` → `createdAt`
- `last_login_at` → `lastLoginAt`
- `podcast_count` → `podcastCount`
- `user_id` → `userId`
- `send_welcome_email` → `sendWelcomeEmail`
- `sort_field` → `sortField`
- `sort_order` → `sortOrder`

**Files Affected**: 4 files, ~15 changes

---

#### 2. Update Backend Pydantic Models (See Backend Adaptation Plan)

**Files to Update**:
- `backend/app/schemas/user_profile.py`
- `backend/app/schemas/user_preference.py`
- `backend/app/schemas/user.py`
- `backend/app/api/v1/admin/users.py` (query parameters)

**Changes**: Add `Field(alias="camelCase")` to all snake_case fields

---

### After Contract Validation (Type Generation)

#### 3. Generate TypeScript Types from Contract

```bash
# Install OpenAPI TypeScript generator
npm install --save-dev openapi-typescript

# Generate types
npx openapi-typescript api-contracts/v1/users-api.yaml \
  --output frontend/src/types/api/users.generated.ts
```

**Generated Types** (preview):
```typescript
// Auto-generated from api-contracts/v1/users-api.yaml
// DO NOT EDIT MANUALLY

export interface UserProfile {
  userId: number;         // ✅ camelCase from contract
  email: string;
  firstName: string | null;
  lastName: string | null;
  role: "user" | "admin" | "system_admin";
  isActive: boolean;
  isVerified: boolean;
  timezone: string;
  country: string | null;
  preferredLanguage: string;
  hasAvatar: boolean;
  createdDate: string;    // ISO 8601 date-time
  lastLogin: string | null;
}

export interface AdminUserSummary {
  id: number;
  email: string;
  name: string;
  role: "user" | "admin" | "system_admin";
  status: "active" | "inactive";
  isVerified: boolean;
  podcastCount: number;
  lastLoginAt: string | null;
  createdAt: string | null;
}

export interface UserPreferences {
  preferenceId: number;
  userId: number;
  theme: "light" | "dark" | "system";
  emailOnEpisodeComplete: boolean;
  emailOnEpisodeError: boolean;
  emailOnPodcastInvite: boolean;
  emailWeeklyDigest: boolean;
  emailMarketing: boolean;
  createdDate: string;
  updatedDate: string;
}
```

---

#### 4. Replace Manual Types with Generated Types

**Create Type Module**:
```typescript
// frontend/src/types/api/index.ts
export * from './users.generated';
export * from './podcasts.generated';  // Future
export * from './episodes.generated';  // Future
```

**Usage in Components**:
```typescript
// Before (no types)
const UserList = () => {
  // Any type, no validation
};

// After (with generated types)
import { AdminUserSummary } from '@/types/api';

const UserList = () => {
  const [users, setUsers] = useState<AdminUserSummary[]>([]);
  // TypeScript validates all field names
};
```

---

#### 5. Update All API Client Code

**Create Typed API Client**:
```typescript
// frontend/src/lib/api/users.ts
import { AdminUserSummary, UserProfile, UserPreferences } from '@/types/api';

export const usersApi = {
  // Admin endpoints
  async listUsers(params: {
    page?: number;
    limit?: number;
    sortField?: string;
    sortOrder?: 'ASC' | 'DESC';
    q?: string;
    role?: 'user' | 'admin' | 'system_admin';
    status?: boolean;
  }): Promise<{ items: AdminUserSummary[]; total: number }> {
    const query = new URLSearchParams(params as any).toString();
    const response = await fetch(`/api/v1/admin/users?${query}`, {
      headers: { Authorization: `Bearer ${getToken()}` },
    });
    return response.json();
  },

  async getUser(userId: number): Promise<AdminUserSummary> {
    const response = await fetch(`/api/v1/admin/users/${userId}`, {
      headers: { Authorization: `Bearer ${getToken()}` },
    });
    return response.json();
  },

  // User profile endpoints
  async getMyProfile(): Promise<UserProfile> {
    const response = await fetch('/api/v1/users/me/profile', {
      headers: { Authorization: `Bearer ${getToken()}` },
    });
    return response.json();
  },

  async updateMyProfile(updates: Partial<UserProfile>): Promise<UserProfile> {
    const response = await fetch('/api/v1/users/me/profile', {
      method: 'PATCH',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${getToken()}`,
      },
      body: JSON.stringify(updates),  // TypeScript validates camelCase
    });
    return response.json();
  },

  async getMyPreferences(): Promise<UserPreferences> {
    const response = await fetch('/api/v1/users/me/preferences', {
      headers: { Authorization: `Bearer ${getToken()}` },
    });
    return response.json();
  },
};
```

**Benefits**:
- ✅ TypeScript validates all field names at compile time
- ✅ Autocomplete for all API fields
- ✅ Type errors if using snake_case
- ✅ Contract is single source of truth

---

### Implementation Timeline

**Phase 1: Critical Fixes (1-2 days)**
1. Fix frontend field name mismatches (2 hours)
2. Update backend Pydantic models with Field(alias="...") (3 hours)
3. Test admin user management flows (2 hours)

**Phase 2: Type Generation (1 day)**
1. Install openapi-typescript (5 minutes)
2. Generate types from contract (5 minutes)
3. Update import paths in existing components (1 hour)
4. Validate TypeScript compilation (1 hour)

**Phase 3: Enhanced Features (3-5 days)**
1. Create User Profile Management UI (2 days)
   - ProfileSettings component
   - PreferencesSettings component
   - AvatarUpload component
2. Add missing fields to admin views (1 day)
3. Implement password validation (2 hours)

**Phase 4: Contract-First Development (Ongoing)**
- Update contract FIRST for new endpoints
- Regenerate types after contract changes
- Contract is single source of truth

---

## Testing Strategy

### Backend Contract Compliance Testing

**Manual Testing**:
```bash
# Test camelCase acceptance (with Field(alias="..."))
curl -X POST http://localhost:8000/api/v1/admin/users \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "email": "test@example.com",
    "name": "Test User",
    "role": "user",
    "status": "active",
    "password": "SecurePass123!"
  }'

# Response should have camelCase fields
{
  "id": 123,
  "email": "test@example.com",
  "name": "Test User",
  "role": "user",
  "status": "active",
  "isVerified": true,
  "podcastCount": 0,
  "lastLoginAt": null,
  "createdAt": "2025-11-14T08:15:00Z"
}
```

**Automated Contract Testing** (Schemathesis):
```bash
# Install Schemathesis
pip install schemathesis

# Run contract tests
schemathesis run api-contracts/v1/users-api.yaml \
  --base-url http://localhost:8000 \
  --auth-type bearer \
  --auth $TOKEN \
  --checks all \
  --workers 4

# Expected: 200 requests, 0 failures
```

---

### Frontend Type Safety Testing

**TypeScript Compilation Test**:
```bash
# After updating field names, run TypeScript compiler
cd frontend
npm run type-check

# Should pass with 0 errors
```

**Runtime API Call Test**:
```typescript
// Test that API calls use camelCase
import { usersApi } from '@/lib/api/users';

// This should compile and work
const profile = await usersApi.getMyProfile();
console.log(profile.createdDate);  // ✅ camelCase

// This should fail TypeScript compilation
console.log(profile.created_at);   // ❌ Type error: Property 'created_at' does not exist
```

---

## Backend Adaptation Requirements

See: `docs/reports/contract-extraction/users-backend-updates.md`

**Summary**:
- Add `Field(alias="camelCase")` to ALL Pydantic models
- Add `model_config = ConfigDict(populate_by_name=True)` to ALL models
- Update query parameters in admin endpoints to camelCase
- ~15 models to update, ~50 fields requiring aliases

---

## Contract Coverage

### Endpoints Covered by Contract

**User Profile API** (10 endpoints):
- ✅ GET `/api/v1/users/me/profile`
- ✅ PATCH `/api/v1/users/me/profile`
- ✅ GET `/api/v1/users/me/activity`
- ✅ GET `/api/v1/users/me/preferences`
- ✅ PATCH `/api/v1/users/me/preferences`
- ✅ PUT `/api/v1/users/me/preferences`
- ✅ POST `/api/v1/users/me/avatar`
- ✅ GET `/api/v1/users/me/avatar`
- ✅ GET `/api/v1/users/me/avatar/info`
- ✅ DELETE `/api/v1/users/me/avatar`

**Admin Users API** (7 endpoints):
- ✅ GET `/api/v1/admin/users` (list with pagination/filtering/sorting)
- ✅ POST `/api/v1/admin/users` (create)
- ✅ GET `/api/v1/admin/users/{userId}` (get)
- ✅ PUT `/api/v1/admin/users/{userId}` (update)
- ✅ DELETE `/api/v1/admin/users/{userId}` (delete)
- ✅ PUT `/api/v1/admin/users?ids=...` (bulk update)
- ✅ DELETE `/api/v1/admin/users?ids=...` (bulk delete)

**Total**: 17 endpoints, 13 schemas, 100% coverage

---

## Success Metrics

### Definition of Done

✅ **Contract Quality**:
- [x] All 17 endpoints documented
- [x] All schemas use camelCase
- [x] Contract validates with openapi-spec-validator
- [x] Examples provided for all endpoints

✅ **Backend Compliance**:
- [ ] All Pydantic models accept camelCase (Field(alias="..."))
- [ ] Backend responds with camelCase
- [ ] Schemathesis tests pass (200 requests, 0 failures)

✅ **Frontend Compliance**:
- [ ] All field name mismatches fixed (5 critical issues)
- [ ] TypeScript types generated from contract
- [ ] All components use generated types
- [ ] TypeScript compilation passes with 0 errors
- [ ] Runtime API calls work with camelCase

✅ **Feature Completeness**:
- [ ] Admin user management works (CRUD operations)
- [ ] User profile management UI implemented
- [ ] Avatar upload/download works
- [ ] Preferences management works

---

## Appendix: Field Name Mapping Table

| Backend (snake_case) | Contract (camelCase) | Type | Location |
|---------------------|---------------------|------|----------|
| `user_id` | `userId` | integer | All user schemas |
| `first_name` | `firstName` | string | UserProfile, UserProfileUpdate |
| `last_name` | `lastName` | string | UserProfile, UserProfileUpdate |
| `is_active` | `isActive` | boolean | UserProfile |
| `is_verified` | `isVerified` | boolean | UserProfile, AdminUserSummary |
| `created_date` | `createdDate` | string (date-time) | UserProfile, UserPreferences |
| `created_at` | `createdAt` | string (date-time) | AdminUserSummary |
| `updated_date` | `updatedDate` | string (date-time) | UserPreferences |
| `last_login` | `lastLogin` | string (date-time) | UserProfile |
| `last_login_at` | `lastLoginAt` | string (date-time) | AdminUserSummary |
| `preferred_language` | `preferredLanguage` | string | UserProfile, UserProfileUpdate |
| `has_avatar` | `hasAvatar` | boolean | UserProfile, AvatarUploadResponse, AvatarInfoResponse |
| `avatar_updated_date` | `avatarUpdatedDate` | string (date-time) | AvatarUploadResponse, AvatarInfoResponse |
| `avatar_url` | `avatarUrl` | string | AvatarInfoResponse |
| `preference_id` | `preferenceId` | integer | UserPreferences |
| `email_on_episode_complete` | `emailOnEpisodeComplete` | boolean | UserPreferences, updates |
| `email_on_episode_error` | `emailOnEpisodeError` | boolean | UserPreferences, updates |
| `email_on_podcast_invite` | `emailOnPodcastInvite` | boolean | UserPreferences, updates |
| `email_weekly_digest` | `emailWeeklyDigest` | boolean | UserPreferences, updates |
| `email_marketing` | `emailMarketing` | boolean | UserPreferences, updates |
| `podcast_count` | `podcastCount` | integer | AdminUserSummary |
| `podcasts_created` | `podcastsCreated` | integer | UserActivityStats |
| `podcasts_collaborating` | `podcastsCollaborating` | integer | UserActivityStats |
| `total_episodes` | `totalEpisodes` | integer | UserActivityStats |
| `total_listening_time_minutes` | `totalListeningTimeMinutes` | integer | UserActivityStats |
| `last_active_date` | `lastActiveDate` | string (date-time) | UserActivityStats |
| `send_welcome_email` | `sendWelcomeEmail` | boolean | UserCreate (frontend only) |
| `sort_field` | `sortField` | string | Query parameter |
| `sort_order` | `sortOrder` | string | Query parameter |

**Total**: 28 field mappings

---

## Document Status

**Version**: 1.0
**Status**: ✅ COMPLETE
**Last Updated**: 2025-11-14
**Next Steps**:
1. Fix frontend field name mismatches
2. Update backend Pydantic models (see backend adaptation plan)
3. Generate TypeScript types
4. Implement missing UI features

**Contact**: Contract Extractor Agent
**Related Documents**:
- `api-contracts/v1/users-api.yaml` - OpenAPI contract (source of truth)
- `docs/reports/contract-extraction/users-backend-updates.md` - Backend adaptation plan
