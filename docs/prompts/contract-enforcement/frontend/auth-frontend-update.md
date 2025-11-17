# AI Agent Prompt: Update Frontend for Authentication API Contract Compliance

**Contract**: `api-contracts/v1/auth-api.yaml`
**Generated Types**: `frontend/src/types/api/auth.generated.ts`
**Task**: Fix all snake_case field name mismatches and use generated types
**Standard**: OpenAPI contract uses camelCase, frontend must match

---

## Objective

Update the frontend code to use camelCase field names (as defined in the OpenAPI contract) and replace all manual type definitions with auto-generated types from the contract.

**Key Requirements**:
- ✅ Import and use generated types from `@/types/api/auth.generated`
- ✅ Replace all `snake_case` field names with `camelCase`
- ✅ Remove manual type definitions (use generated types)
- ✅ Update all API calls to use correct field names
- ✅ Maintain all existing functionality
- ✅ Fix React-Admin data provider integration

---

## Generated Types Location

After running the type generation script, types are available at:
```typescript
import {
  UserRegisterRequest,
  LoginRequest,
  LoginResponse,
  UserResponse,
  UserPreferences,
  ForgotPasswordRequest,
  ResetPasswordRequest,
  VerifyEmailRequest,
  ErrorResponse
} from '@/types/api/auth.generated';
```

---

## Files to Update

### 1. `frontend/src/admin/authProvider.ts`

**Issues**:
- Line 29: Uses `access_token` instead of `accessToken`
- Line 98-99: Uses `user_id` and `full_name` instead of `id`, `firstName`, `lastName`

**Current Code** (lines 25-35):
```typescript
const loginResponse = await fetch(`${API_URL}/auth/jwt/login`, {
  method: 'POST',
  body: formData,
  headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
});

const { access_token } = await loginResponse.json();  // ❌ WRONG
localStorage.setItem('token', access_token);
```

**Required Fix**:
```typescript
import { LoginResponse } from '@/types/api/auth.generated';

const loginResponse = await fetch(`${API_URL}/auth/jwt/login`, {
  method: 'POST',
  body: formData,
  headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
});

const loginData: LoginResponse = await loginResponse.json();
const { accessToken, tokenType } = loginData;  // ✅ CORRECT (camelCase)
localStorage.setItem('token', accessToken);
```

---

**Current Code** (lines 95-105):
```typescript
const getIdentity = async (): Promise<UserIdentity> => {
  const userResponse = await authenticatedFetch(`/api/v1/users/me`);
  const userData = await userResponse.json();
  return Promise.resolve({
    id: userData.id || userData.user_id,  // ❌ WRONG (dual support)
    fullName: userData.full_name || userData.email,  // ❌ WRONG (deprecated field)
    avatar: undefined,
  });
};
```

**Required Fix**:
```typescript
import { UserResponse } from '@/types/api/auth.generated';

const getIdentity = async (): Promise<UserIdentity> => {
  const userResponse = await authenticatedFetch(`/api/v1/users/me`);
  const userData: UserResponse = await userResponse.json();

  return Promise.resolve({
    id: userData.id,  // ✅ CORRECT (contract guarantees 'id')
    fullName: userData.firstName && userData.lastName  // ✅ CORRECT (camelCase)
      ? `${userData.firstName} ${userData.lastName}`
      : userData.email,
    avatar: undefined,
  });
};
```

---

### 2. `frontend/src/admin/resources/auditSecurity/types.ts`

**Issues**:
- All interfaces use snake_case field names
- Manual type definitions should be replaced with generated types

**Current Code** (lines 28-33):
```typescript
export interface AuditLogUser {
  id: number;
  email: string;
  first_name: string | null;  // ❌ WRONG (snake_case)
  last_name: string | null;   // ❌ WRONG (snake_case)
}
```

**Required Fix**:
```typescript
// Remove manual AuditLogUser interface
// Use generated UserResponse type instead
import { UserResponse } from '@/types/api/auth.generated';

// If you need a subset, create a type alias:
export type AuditLogUser = Pick<UserResponse, 'id' | 'email' | 'firstName' | 'lastName'>;
```

---

**Current Code** (lines 36-46):
```typescript
export interface AuditLog {
  id: number;
  user: AuditLogUser | null;
  action_type: ActionType;         // ❌ WRONG (snake_case)
  resource_type: ResourceType;     // ❌ WRONG (snake_case)
  resource_id: number | null;      // ❌ WRONG (snake_case)
  details: Record<string, any>;
  ip_address: string | null;       // ❌ WRONG (snake_case)
  user_agent: string | null;       // ❌ WRONG (snake_case)
  created_at: string;              // ❌ WRONG (snake_case)
}
```

**Required Fix**:
```typescript
import { UserResponse } from '@/types/api/auth.generated';

export interface AuditLog {
  id: number;
  user: Pick<UserResponse, 'id' | 'email' | 'firstName' | 'lastName'> | null;
  actionType: ActionType;          // ✅ CORRECT (camelCase)
  resourceType: ResourceType;      // ✅ CORRECT (camelCase)
  resourceId: number | null;       // ✅ CORRECT (camelCase)
  details: Record<string, any>;
  ipAddress: string | null;        // ✅ CORRECT (camelCase)
  userAgent: string | null;        // ✅ CORRECT (camelCase)
  createdAt: string;               // ✅ CORRECT (camelCase)
}
```

---

**Current Code** (lines 49-55):
```typescript
export interface AuditLogListResponse {
  data: AuditLog[];
  total: number;
  page: number;
  page_size: number;       // ❌ WRONG (snake_case)
  total_pages: number;     // ❌ WRONG (snake_case)
}
```

**Required Fix**:
```typescript
export interface AuditLogListResponse {
  data: AuditLog[];
  total: number;
  page: number;
  pageSize: number;        // ✅ CORRECT (camelCase)
  totalPages: number;      // ✅ CORRECT (camelCase)
}
```

---

**Current Code** (lines 58-70):
```typescript
export interface SecurityEvent {
  id: number;
  event_type: SecurityEventType;   // ❌ WRONG (snake_case)
  severity: SecuritySeverity;
  user: AuditLogUser | null;
  ip_address: string | null;       // ❌ WRONG (snake_case)
  user_agent: string | null;       // ❌ WRONG (snake_case)
  details: Record<string, any>;
  resolved: boolean;
  resolved_by: AuditLogUser | null;  // ❌ WRONG (snake_case)
  resolved_at: string | null;      // ❌ WRONG (snake_case)
  created_at: string;              // ❌ WRONG (snake_case)
}
```

**Required Fix**:
```typescript
import { UserResponse } from '@/types/api/auth.generated';

type AuditLogUser = Pick<UserResponse, 'id' | 'email' | 'firstName' | 'lastName'>;

export interface SecurityEvent {
  id: number;
  eventType: SecurityEventType;    // ✅ CORRECT (camelCase)
  severity: SecuritySeverity;
  user: AuditLogUser | null;
  ipAddress: string | null;        // ✅ CORRECT (camelCase)
  userAgent: string | null;        // ✅ CORRECT (camelCase)
  details: Record<string, any>;
  resolved: boolean;
  resolvedBy: AuditLogUser | null; // ✅ CORRECT (camelCase)
  resolvedAt: string | null;       // ✅ CORRECT (camelCase)
  createdAt: string;               // ✅ CORRECT (camelCase)
}
```

---

### 3. `frontend/src/admin/resources/auditSecurity/AuditLogList.tsx`

**Issues**:
- Uses snake_case field names in JSX

**Current Code** (example lines 8-10):
```typescript
<TextField source="action_type" />      {/* ❌ WRONG */}
<TextField source="resource_type" />    {/* ❌ WRONG */}
<DateField source="created_at" />       {/* ❌ WRONG */}
```

**Required Fix**:
```typescript
<TextField source="actionType" />       {/* ✅ CORRECT */}
<TextField source="resourceType" />     {/* ✅ CORRECT */}
<DateField source="createdAt" />        {/* ✅ CORRECT */}
```

**Search Pattern** to find all occurrences:
```bash
# Find all snake_case source attributes
grep -n 'source="[a-z_]*_[a-z_]*"' frontend/src/admin/resources/auditSecurity/AuditLogList.tsx
```

**Replace All**:
- `action_type` → `actionType`
- `resource_type` → `resourceType`
- `resource_id` → `resourceId`
- `ip_address` → `ipAddress`
- `user_agent` → `userAgent`
- `created_at` → `createdAt`

---

### 4. `frontend/src/admin/resources/auditSecurity/AuditLogShow.tsx`

**Issues**:
- Same as AuditLogList.tsx - uses snake_case field names

**Current Code** (example lines 4-5):
```typescript
<TextField source="action_type" />      {/* ❌ WRONG */}
<TextField source="ip_address" />       {/* ❌ WRONG */}
```

**Required Fix**:
```typescript
<TextField source="actionType" />       {/* ✅ CORRECT */}
<TextField source="ipAddress" />        {/* ✅ CORRECT */}
```

**Replace All** (same as AuditLogList.tsx):
- `action_type` → `actionType`
- `resource_type` → `resourceType`
- `resource_id` → `resourceId`
- `ip_address` → `ipAddress`
- `user_agent` → `userAgent`
- `created_at` → `createdAt`

---

### 5. `frontend/src/admin/resources/auditSecurity/SecurityEventList.tsx`

**Issues**:
- Uses snake_case field names in SecurityEvent interface

**Current Code** (example):
```typescript
<TextField source="event_type" />       {/* ❌ WRONG */}
<TextField source="ip_address" />       {/* ❌ WRONG */}
<TextField source="resolved_by" />      {/* ❌ WRONG */}
<DateField source="resolved_at" />      {/* ❌ WRONG */}
```

**Required Fix**:
```typescript
<TextField source="eventType" />        {/* ✅ CORRECT */}
<TextField source="ipAddress" />        {/* ✅ CORRECT */}
<TextField source="resolvedBy" />       {/* ✅ CORRECT */}
<DateField source="resolvedAt" />       {/* ✅ CORRECT */}
```

**Replace All**:
- `event_type` → `eventType`
- `ip_address` → `ipAddress`
- `user_agent` → `userAgent`
- `resolved_by` → `resolvedBy`
- `resolved_at` → `resolvedAt`
- `created_at` → `createdAt`

---

### 6. `frontend/src/admin/resources/auditSecurity/SecurityEventShow.tsx`

**Issues**:
- Same as SecurityEventList.tsx

**Required Fix**:
Apply same replacements as SecurityEventList.tsx

---

### 7. `frontend/src/admin/dataProvider.ts`

**Issues**:
- Uses `user_id` instead of `id`

**Current Code** (example):
```typescript
const resourceIdMap: Record<string, string> = {
  'users': 'user_id',  // ❌ WRONG (snake_case)
  // ...
};
```

**Required Fix**:
```typescript
const resourceIdMap: Record<string, string> = {
  'users': 'id',  // ✅ CORRECT (contract uses 'id')
  // ...
};
```

**Explanation**: The OpenAPI contract defines the user ID field as `id` (with `user_id` as the internal database field aliased to `id`). The frontend should always use `id`.

---

## Search and Replace Commands

To help automate the updates, use these search patterns:

### 1. Find all snake_case API field usages:
```bash
cd /home/user/podforger/frontend

# Find all files with snake_case field names (auth-related)
rg "access_token|first_name|last_name|full_name|user_id|is_active|is_verified|created_date|updated_date|preferred_language|has_avatar|email_on_" src/ --type ts -l

# Find all files with snake_case in React-Admin source attributes
rg 'source="[a-z_]*_[a-z_]*"' src/admin/resources/auditSecurity/ --type tsx
```

### 2. Replace patterns (use your editor's find/replace):

**Pattern 1: Login Response**
- Find: `access_token`
- Replace: `accessToken`
- Find: `token_type`
- Replace: `tokenType`

**Pattern 2: User Fields**
- Find: `first_name`
- Replace: `firstName`
- Find: `last_name`
- Replace: `lastName`
- Find: `full_name` (deprecated - compute from firstName + lastName)
- Replace: `firstName && lastName ? \`\${firstName} \${lastName}\` : email`

**Pattern 3: User Status Fields**
- Find: `is_active`
- Replace: `isActive`
- Find: `is_verified`
- Replace: `isVerified`
- Find: `is_superuser`
- Replace: `isSuperuser`

**Pattern 4: Timestamp Fields**
- Find: `created_date`
- Replace: `createdDate`
- Find: `updated_date`
- Replace: `updatedDate`

**Pattern 5: Other Fields**
- Find: `preferred_language`
- Replace: `preferredLanguage`
- Find: `has_avatar`
- Replace: `hasAvatar`

**Pattern 6: Preferences Fields**
- Find: `email_on_episode_complete`
- Replace: `emailOnEpisodeComplete`
- Find: `email_on_episode_error`
- Replace: `emailOnEpisodeError`
- Find: `email_on_podcast_invite`
- Replace: `emailOnPodcastInvite`
- Find: `email_weekly_digest`
- Replace: `emailWeeklyDigest`
- Find: `email_marketing`
- Replace: `emailMarketing`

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
rg "from '@/types/api/auth.generated'" src/ --type ts
```

**Expected**: At least 2 files importing generated types

### 3. No Snake Case Usage
```bash
# Verify no snake_case field access (should return 0 results for auth fields)
rg "\.first_name|\.last_name|\.access_token|\.is_active|\.created_date" src/ --type ts
```

**Expected**: 0 results (all converted to camelCase)

### 4. React-Admin Source Attributes
```bash
# Find any remaining snake_case in source attributes
rg 'source="[a-z]+_[a-z_]+"' src/admin/resources/auditSecurity/ --type tsx
```

**Expected**: 0 results (all converted to camelCase)

---

## Validation Steps

1. **Login Flow**:
   - Login should work and receive `accessToken` and `tokenType`
   - Token should be stored correctly
   - No `access_token` references in console

2. **Get User Identity**:
   - User identity should display correct name from `firstName` + `lastName`
   - Should work even if firstName/lastName are null (falls back to email)
   - No `full_name` or `user_id` references

3. **Audit Logs**:
   - Audit log list should display without errors
   - All fields should render correctly (actionType, resourceType, createdAt, etc.)
   - No console errors about missing fields

4. **Security Events**:
   - Security events list should display without errors
   - All camelCase fields should work (eventType, ipAddress, resolvedAt, etc.)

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
| authProvider.ts | Import LoginResponse, UserResponse; fix field names | access_token, first_name, last_name, full_name, user_id |
| types.ts | Use generated UserResponse; fix all interfaces | 20+ snake_case → camelCase |
| AuditLogList.tsx | Fix source attributes | action_type, resource_type, created_at, etc. |
| AuditLogShow.tsx | Fix source attributes | Same as AuditLogList |
| SecurityEventList.tsx | Fix source attributes | event_type, ip_address, resolved_at, etc. |
| SecurityEventShow.tsx | Fix source attributes | Same as SecurityEventList |
| dataProvider.ts | Fix ID field mapping | user_id → id |

**Total Files**: 7
**Total Field Conversions**: 50+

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

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/auth-api.yaml`
- **Generated Types**: `frontend/src/types/api/auth.generated.ts`
- **Frontend Mismatches Report**: `docs/reports/contract-extraction/auth-frontend-mismatches.md`
- **Backend Updates**: `docs/reports/contract-extraction/auth-backend-updates.md`

---

**Agent Instructions**: Read this entire document, then update all 7 frontend files with the exact changes specified above. Use the generated types from `@/types/api/auth.generated` and replace all snake_case field names with camelCase equivalents.
