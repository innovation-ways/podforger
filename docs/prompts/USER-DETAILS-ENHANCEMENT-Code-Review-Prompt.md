# USER-DETAILS-ENHANCEMENT Code Review Prompt: User Profile & Preferences System

## Role & Context

**Elite Code Review Agent** reviewing **User Details Enhancement** for PodForger. Ensure comprehensive user profile system with avatar storage, theme preferences, notification settings, split name fields, and full-stack integration with 80%+ test coverage and production-ready quality.

## Required Reading

1. `docs/db_datamodel.md` - Lines 801-872 (users and user_preferences tables)
2. `backend/alembic/versions/2025_11_06_0831_0208a9ac0c9a_split_name_add_user_details_and_.py` - Database migration
3. `CLAUDE.md` - Lines 122-131 (Common Pitfalls, including user model changes)
4. `backend/requirements.txt` - Pillow 10.1.0 dependency
5. All implementation files listed in sections below

## Review Checklist

### 1. Database Migration Review (CRITICAL)

**Migration File** (`backend/alembic/versions/2025_11_06_0831_0208a9ac0c9a_split_name_add_user_details_and_.py`):

**Data Migration Verification**:
- [ ] Migration adds new columns BEFORE dropping `full_name` (preserves data)
- [ ] SQL migration splits `full_name` correctly:
  - [ ] Uses `SPLIT_PART(full_name, ' ', 1)` for first_name
  - [ ] Uses `SUBSTRING(full_name FROM POSITION(' ' IN full_name) + 1)` for last_name
  - [ ] Handles single-word names (no space) correctly
  - [ ] NULL handling is correct
- [ ] Migration is reversible with `downgrade()` function
- [ ] Downgrade properly restores `full_name` from split names

**New User Fields**:
- [ ] `first_name` - VARCHAR(100), nullable
- [ ] `last_name` - VARCHAR(100), nullable
- [ ] `timezone` - VARCHAR(50), NOT NULL, default='UTC'
- [ ] `country` - CHAR(2), nullable (ISO 3166-1 alpha-2)
- [ ] `preferred_language` - VARCHAR(10), NOT NULL, default='en' (ISO 639-1)
- [ ] `avatar_data` - BYTEA (LargeBinary), nullable
- [ ] `avatar_mime_type` - VARCHAR(50), nullable
- [ ] `avatar_updated_date` - TIMESTAMP, nullable
- [ ] `full_name` column dropped after data migration

**User Preferences Table Creation**:
- [ ] `user_preferences` table created with proper structure
- [ ] `preference_id` - INTEGER PRIMARY KEY autoincrement
- [ ] `user_id` - INTEGER FOREIGN KEY to users(user_id) ON DELETE CASCADE
- [ ] UNIQUE constraint on `user_id` (one-to-one relationship)
- [ ] `theme` - VARCHAR(20), NOT NULL, default='system'
- [ ] Email notification booleans with correct defaults (see schema)
- [ ] Timestamps: `created_date`, `updated_date` with NOW() defaults
- [ ] Default preferences created for all existing users

**Verification Commands**:
```bash
# Test migration upgrade
docker-compose exec backend alembic upgrade head

# Verify users table schema
docker-compose exec backend psql -U podforger -d podforger -c "\d users"

# Verify user_preferences table exists
docker-compose exec backend psql -U podforger -d podforger -c "\d user_preferences"

# Check data migration (if test users exist)
docker-compose exec backend psql -U podforger -d podforger -c "SELECT email, first_name, last_name FROM users LIMIT 5;"

# Test migration downgrade (in test environment only!)
docker-compose exec backend alembic downgrade -1
docker-compose exec backend alembic upgrade head
```

---

### 2. Backend Models Review

#### User Model (`backend/app/models/user.py`)

**Field Updates**:
- [ ] `full_name` column removed entirely
- [ ] `first_name` added: `Column(String(100), nullable=True)`
- [ ] `last_name` added: `Column(String(100), nullable=True)`
- [ ] `timezone` added: `Column(String(50), nullable=False, server_default="UTC")`
- [ ] `country` added: `Column(CHAR(2), nullable=True)` with comment about ISO 3166-1
- [ ] `preferred_language` added: `Column(String(10), nullable=False, server_default="en")` with comment about ISO 639-1
- [ ] `avatar_data` added: `Column(LargeBinary, nullable=True)`
- [ ] `avatar_mime_type` added: `Column(String(50), nullable=True)`
- [ ] `avatar_updated_date` added: `Column(TIMESTAMP(timezone=True), nullable=True)`

**Relationships**:
- [ ] `preferences` relationship added to UserPreference model
- [ ] Relationship is `uselist=False` (one-to-one)
- [ ] Cascade is `"all, delete-orphan"` (preferences deleted with user)

**Computed Properties**:
- [ ] `@property full_name` returns computed full name:
  - [ ] Returns "FirstName LastName" if both exist
  - [ ] Returns first_name if only first_name exists
  - [ ] Returns last_name if only last_name exists
  - [ ] Returns None if both are None
- [ ] `@property has_avatar` returns `self.avatar_data is not None`

**Backward Compatibility**:
- [ ] `full_name` property maintains backward compatibility for existing code
- [ ] Property is read-only (no setter)

#### UserPreference Model (`backend/app/models/user_preference.py`)

**Model Structure**:
- [ ] Table name is `user_preferences`
- [ ] `preference_id` - Primary key autoincrement
- [ ] `user_id` - Foreign key to users(user_id), NOT NULL, unique=True
- [ ] Theme preference field with correct default
- [ ] Five email notification boolean fields with correct defaults
- [ ] Timestamps with proper server defaults
- [ ] Relationship to User model with `back_populates="preferences"`

**Verification**:
```bash
# Check model imports work
cd backend && python -c "from app.models.user import User; from app.models.user_preference import UserPreference; print('Models imported successfully')"

# Verify __init__.py exports UserPreference
cd backend && python -c "from app.models import User, UserPreference; print('Exports work')"
```

---

### 3. Backend Schemas Review

#### User Schemas (`backend/app/schemas/user.py`)

**UserRead Schema**:
- [ ] `full_name` removed
- [ ] `first_name: Optional[str] = None` added
- [ ] `last_name: Optional[str] = None` added
- [ ] `timezone: str = "UTC"` added
- [ ] `country: Optional[str] = None` added
- [ ] `preferred_language: str = "en"` added
- [ ] `has_avatar: bool = False` added
- [ ] All other fields preserved (email, role, is_active, etc.)

**UserCreate Schema**:
- [ ] Updated with split name fields
- [ ] Validation rules appropriate for registration

**UserUpdate Schema**:
- [ ] `full_name` removed
- [ ] `first_name: Optional[str]` added with max_length=100 validation
- [ ] `last_name: Optional[str]` added with max_length=100 validation
- [ ] `timezone: Optional[str]` added with max_length=50 validation
- [ ] `country: Optional[str]` added with min/max length=2 validation
- [ ] `preferred_language: Optional[str]` added with max_length=10 validation
- [ ] `@field_validator("country")` validates ISO 3166-1 alpha-2 format:
  - [ ] Checks length == 2
  - [ ] Checks all alphabetic
  - [ ] Checks uppercase
  - [ ] Raises ValueError with clear message if invalid

#### UserPreference Schemas (`backend/app/schemas/user_preference.py`)

**ThemeType**:
- [ ] `ThemeType = Literal["light", "dark", "system"]` defined

**UserPreferencesRead**:
- [ ] All fields from database model included
- [ ] `theme: ThemeType` with proper type annotation
- [ ] All email notification booleans with correct defaults
- [ ] Timestamps included
- [ ] Proper field ordering

**UserPreferencesUpdate**:
- [ ] All fields Optional
- [ ] No required fields (partial updates supported)

**UserPreferencesReplace**:
- [ ] PUT endpoint support (full replacement)
- [ ] Omits system-managed fields (preference_id, user_id, timestamps)

**Avatar Schemas**:
- [ ] `AvatarUploadResponse` with success, message, has_avatar, avatar_updated_date
- [ ] `AvatarInfoResponse` with has_avatar, avatar_url, avatar_updated_date

**Verification**:
```bash
# Validate schemas
cd backend && python -c "
from app.schemas.user import UserRead, UserUpdate
from app.schemas.user_preference import UserPreferencesRead, ThemeType
print('Schemas validated')
"
```

---

### 4. Service Layer Review

#### UserProfileService (`backend/app/services/user_profile_service.py`)

**Profile Management**:
- [ ] `get_user_profile()` returns updated User object with all new fields
- [ ] `update_user_profile()` handles new fields:
  - [ ] `first_name` update
  - [ ] `last_name` update
  - [ ] `timezone` update with validation
  - [ ] `country` update with ISO validation
  - [ ] `preferred_language` update
  - [ ] Updates `updated_date` timestamp
  - [ ] Commits transaction properly

**Preferences Management**:
- [ ] `get_user_preferences()` implementation:
  - [ ] Queries user_preferences by user_id
  - [ ] Creates default preferences if none exist (important!)
  - [ ] Returns UserPreferences object
  - [ ] Handles async properly
- [ ] `update_user_preferences()` implementation:
  - [ ] Supports partial updates (only provided fields)
  - [ ] Updates `updated_date` timestamp
  - [ ] Validates theme values against ThemeType
  - [ ] Returns updated preferences

**Avatar Management**:
- [ ] `upload_avatar()` implementation:
  - [ ] Validates file size (max 5MB) with clear error message
  - [ ] Validates MIME type (image/jpeg, image/png, image/webp)
  - [ ] Uses Pillow (PIL) for image processing
  - [ ] Opens image and calls `img.verify()` to validate
  - [ ] Converts to RGB mode (removes transparency)
  - [ ] Crops to square from center if not square:
    - [ ] Calculates min(width, height)
    - [ ] Centers crop properly
  - [ ] Resizes to exactly 512x512 using `Image.Resampling.LANCZOS`
  - [ ] Saves as JPEG with quality=85, optimize=True
  - [ ] Stores binary data in `avatar_data`
  - [ ] Stores MIME type as "image/jpeg" (always JPEG after processing)
  - [ ] Updates `avatar_updated_date` to current UTC time
  - [ ] Commits transaction
  - [ ] Returns dict with success, message, has_avatar, avatar_updated_date
- [ ] `get_avatar()` implementation:
  - [ ] Returns tuple (avatar_data: bytes, mime_type: str)
  - [ ] Raises ValueError if no avatar exists
- [ ] `delete_avatar()` implementation:
  - [ ] Sets avatar_data to NULL
  - [ ] Sets avatar_mime_type to NULL
  - [ ] Sets avatar_updated_date to NULL
  - [ ] Commits transaction
  - [ ] Returns success dict

**Error Handling**:
- [ ] File too large → ValueError with "Maximum size is 5MB"
- [ ] Invalid format → ValueError listing allowed types
- [ ] Invalid image → ValueError with PIL exception details
- [ ] No avatar exists → ValueError when retrieving

**Dependencies**:
- [ ] Pillow imported: `from PIL import Image`
- [ ] BytesIO imported: `from io import BytesIO`
- [ ] datetime imported for avatar_updated_date

**Verification**:
```bash
# Check Pillow installed
docker-compose exec backend pip list | grep -i pillow
# Expected: Pillow==10.1.0

# Run service layer tests (when they exist)
docker-compose exec backend pytest tests/unit/services/test_user_profile_service.py -v
```

---

### 5. API Endpoints Review

#### User Profile API (`backend/app/api/v1/user_profile.py`)

**Profile Endpoints**:
- [ ] `GET /users/me/profile` returns UserProfile with all new fields
- [ ] `PATCH /users/me/profile` updates profile:
  - [ ] Accepts first_name, last_name, timezone, country, preferred_language
  - [ ] Validates inputs via Pydantic schema
  - [ ] Returns updated UserProfile
  - [ ] Requires authentication
  - [ ] Returns 401 if not authenticated
  - [ ] Returns 422 for validation errors

**Preferences Endpoints**:
- [ ] `GET /users/me/preferences` returns UserPreferences:
  - [ ] Creates defaults if none exist
  - [ ] Requires authentication
- [ ] `PATCH /users/me/preferences` updates preferences:
  - [ ] Accepts partial updates (any field optional)
  - [ ] Validates theme against ThemeType
  - [ ] Returns updated preferences
- [ ] `PUT /users/me/preferences` replaces preferences:
  - [ ] Full replacement (all fields required except system fields)
  - [ ] Returns updated preferences

**Avatar Endpoints**:
- [ ] `POST /users/me/avatar` uploads avatar:
  - [ ] Accepts multipart/form-data with `file` field
  - [ ] Uses `UploadFile = File(...)` from FastAPI
  - [ ] Reads file bytes: `await file.read()`
  - [ ] Passes bytes and content_type to service
  - [ ] Returns AvatarUploadResponse
  - [ ] Returns 400 for validation errors (size, format, invalid image)
  - [ ] Returns 413 if file too large
- [ ] `GET /users/me/avatar` retrieves avatar:
  - [ ] Returns actual image bytes (not JSON)
  - [ ] Sets Content-Type header from avatar_mime_type
  - [ ] Uses `Response(content=bytes, media_type=mime_type)`
  - [ ] Returns 404 if no avatar exists
  - [ ] Includes cache control headers
- [ ] `GET /users/me/avatar/info` returns metadata:
  - [ ] Returns AvatarInfoResponse JSON
  - [ ] Includes has_avatar, avatar_url, avatar_updated_date
  - [ ] avatar_url format: `/users/me/avatar?t={timestamp}` for cache busting
- [ ] `DELETE /users/me/avatar` removes avatar:
  - [ ] Returns success message
  - [ ] Returns 404 if no avatar to delete

**Security**:
- [ ] All endpoints require authentication: `current_user: User = Depends(get_current_user)`
- [ ] Users can only access their own data
- [ ] No authorization bypass possible

**Verification**:
```bash
# Test endpoints with curl (after backend is running)
# Get profile
curl -X GET http://localhost:8000/users/me/profile \
  -H "Authorization: Bearer YOUR_TOKEN"

# Update profile
curl -X PATCH http://localhost:8000/users/me/profile \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"first_name":"John","last_name":"Doe","timezone":"America/New_York"}'

# Upload avatar
curl -X POST http://localhost:8000/users/me/avatar \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@avatar.jpg"

# Get avatar
curl -X GET http://localhost:8000/users/me/avatar \
  -H "Authorization: Bearer YOUR_TOKEN" \
  --output avatar.jpg
```

---

### 6. Frontend Types & API Client Review

#### Types (`frontend/lib/api/types.ts`)

**User Interface Updates**:
- [ ] `full_name` removed
- [ ] `first_name: string | null` added
- [ ] `last_name: string | null` added
- [ ] `timezone: string` added
- [ ] `country: string | null` added
- [ ] `preferred_language: string` added
- [ ] `has_avatar: boolean` added
- [ ] `created_at: string` renamed from `created_date` (API returns created_at)

**UserUpdateRequest**:
- [ ] Updated with split name fields
- [ ] All new fields included as optional

**New Types**:
- [ ] `ThemeType = 'light' | 'dark' | 'system'` type alias
- [ ] `UserPreferences` interface with all fields
- [ ] `UserPreferencesUpdate` interface with optional fields
- [ ] `AvatarUploadResponse` interface
- [ ] `AvatarInfoResponse` interface

#### Endpoints (`frontend/lib/api/endpoints.ts`)

**USER_ENDPOINTS Object**:
- [ ] `PROFILE: '/users/me/profile'` added
- [ ] `UPDATE_PROFILE: '/users/me/profile'` added
- [ ] `PREFERENCES: '/users/me/preferences'` added
- [ ] `AVATAR: '/users/me/avatar'` added
- [ ] `AVATAR_INFO: '/users/me/avatar/info'` added
- [ ] Exported as const

#### API Client (`frontend/lib/api/userProfile.ts`)

**Profile Functions**:
- [ ] `getUserProfile(): Promise<User>` implemented
- [ ] `updateUserProfile(updates: UserUpdateRequest): Promise<User>` implemented
- [ ] Both use apiClient with proper error handling

**Preferences Functions**:
- [ ] `getUserPreferences(): Promise<UserPreferences>` implemented
- [ ] `updateUserPreferences(updates: UserPreferencesUpdate): Promise<UserPreferences>` implemented
- [ ] `replaceUserPreferences(preferences): Promise<UserPreferences>` implemented

**Avatar Functions**:
- [ ] `uploadAvatar(file: File): Promise<AvatarUploadResponse>` implemented:
  - [ ] Creates FormData: `formData.append('file', file)`
  - [ ] Uses apiClient with method: 'POST'
  - [ ] IMPORTANT: Headers set to `{} as HeadersInit` (browser sets Content-Type with boundary)
  - [ ] Does NOT manually set Content-Type (common mistake!)
- [ ] `getAvatarUrl(userId: number): string` implemented:
  - [ ] Returns URL with cache-busting query param: `?t=${Date.now()}`
  - [ ] Returns endpoint path, not full URL
- [ ] `getAvatarInfo(): Promise<AvatarInfoResponse>` implemented
- [ ] `deleteAvatar(): Promise<{success: boolean; message: string}>` implemented

**Verification**:
```bash
# Check types compile
cd frontend && npx tsc --noEmit

# Check imports work
cd frontend && node -e "
const types = require('./lib/api/types.ts');
const client = require('./lib/api/userProfile.ts');
console.log('Imports successful');
"
```

---

### 7. React Query Hooks Review

#### Hooks File (`frontend/lib/hooks/useUserProfile.ts`)

**Query Key Factory**:
- [ ] `userProfileKeys` object exported with:
  - [ ] `profile: ['user', 'profile']`
  - [ ] `preferences: ['user', 'preferences']`
  - [ ] `avatar: ['user', 'avatar']`

**Profile Hooks**:
- [ ] `useUserProfile()` query hook:
  - [ ] Uses `userProfileKeys.profile` as queryKey
  - [ ] Calls `getUserProfile` as queryFn
  - [ ] Sets staleTime: 5 minutes
  - [ ] Returns { data, isLoading, error }
- [ ] `useUpdateUserProfile()` mutation hook:
  - [ ] Uses `updateUserProfile` as mutationFn
  - [ ] `onSuccess` updates cache with setQueryData:
    - [ ] Updates `userProfileKeys.profile`
    - [ ] Updates `['auth', 'me']` (if auth cache exists)
  - [ ] Returns { mutate, mutateAsync, isPending }

**Preferences Hooks**:
- [ ] `useUserPreferences()` query hook:
  - [ ] Uses `userProfileKeys.preferences` as queryKey
  - [ ] Calls `getUserPreferences` as queryFn
  - [ ] Sets staleTime: 5 minutes
- [ ] `useUpdateUserPreferences()` mutation hook:
  - [ ] Uses `updateUserPreferences` as mutationFn
  - [ ] `onSuccess` updates cache with setQueryData for preferences
  - [ ] Optimistic updates NOT implemented (okay for preferences)

**Avatar Hooks**:
- [ ] `useAvatarInfo()` query hook:
  - [ ] Uses `userProfileKeys.avatar` as queryKey
  - [ ] Calls `getAvatarInfo` as queryFn
  - [ ] Sets staleTime: 5 minutes
- [ ] `useUploadAvatar()` mutation hook:
  - [ ] Uses `uploadAvatar` as mutationFn
  - [ ] `onSuccess` invalidates queries (triggers refetch):
    - [ ] Invalidates `userProfileKeys.avatar`
    - [ ] Invalidates `userProfileKeys.profile`
    - [ ] Invalidates `['auth', 'me']`
  - [ ] Returns mutation result
- [ ] `useDeleteAvatar()` mutation hook:
  - [ ] Uses `deleteAvatar` as mutationFn
  - [ ] `onSuccess` invalidates same queries as upload

**Cache Management**:
- [ ] setQueryData used for immediate updates (preferences, profile)
- [ ] invalidateQueries used when data needs refetch (avatar changes)
- [ ] Proper cache key coordination across related data

**Verification**:
```bash
# Check React Query setup
cd frontend && grep -r "QueryClient" app/
# Should find QueryClientProvider in layout or provider

# Verify hooks are used correctly
cd frontend && grep -r "useUserProfile\|useUserPreferences" app/
```

---

### 8. Theme Context Review

#### ThemeContext (`frontend/lib/contexts/ThemeContext.tsx`)

**Context Structure**:
- [ ] `ThemeContextType` interface defines:
  - [ ] `theme: ThemeType` (user's selected theme)
  - [ ] `effectiveTheme: 'light' | 'dark'` (actual applied theme)
  - [ ] `setTheme: (theme: ThemeType) => void` (theme setter)
  - [ ] `isLoading: boolean` (loading state)
- [ ] Context created with `createContext<ThemeContextType | undefined>(undefined)`
- [ ] `useTheme()` hook throws error if used outside provider

**ThemeProvider Implementation**:
- [ ] Fetches preferences with `useUserPreferences()`
- [ ] Gets update mutation with `useUpdateUserPreferences()`
- [ ] State: `effectiveTheme` initialized to 'light'
- [ ] Derives `theme` from preferences: `preferences?.theme || 'system'`

**Theme Application Logic**:
- [ ] `useEffect` with `[theme]` dependency implements:
  - [ ] `determineTheme()` function:
    - [ ] If theme is 'system', check `window.matchMedia('(prefers-color-scheme: dark)').matches`
    - [ ] If theme is 'light' or 'dark', return as-is
  - [ ] Applies theme to DOM:
    - [ ] If dark: `document.documentElement.classList.add('dark')`
    - [ ] If light: `document.documentElement.classList.remove('dark')`
  - [ ] System theme listener (when theme === 'system'):
    - [ ] Creates mediaQuery: `window.matchMedia('(prefers-color-scheme: dark)')`
    - [ ] Adds event listener: `mediaQuery.addEventListener('change', handleChange)`
    - [ ] handleChange updates effectiveTheme and applies dark class
    - [ ] Cleanup: returns function to remove event listener

**setTheme Implementation**:
- [ ] Calls `updatePreferences.mutate({ theme: newTheme })`
- [ ] Updates backend immediately
- [ ] React Query handles cache update
- [ ] useEffect reacts to theme change

**Edge Cases**:
- [ ] Works in SSR (Next.js): uses 'use client' directive
- [ ] Handles loading state properly
- [ ] Default theme before preferences load
- [ ] Handles preference creation for new users

**Verification**:
```bash
# Test theme switching in browser DevTools
# 1. Select "System" theme
# 2. Open DevTools > Rendering > Emulate CSS media feature prefers-color-scheme
# 3. Toggle between light/dark
# 4. Verify document.documentElement.classList contains/removes 'dark'
# 5. Verify theme persists after page reload
```

---

### 9. Settings Page UI Review

#### Settings Page (`frontend/app/(dashboard)/dashboard/settings/page.tsx`)

**Component Structure**:
- [ ] Uses multiple hooks: useAuth, useUserProfile, useUserPreferences, useAvatarInfo, mutations
- [ ] State management for formData with all new fields
- [ ] State for avatar preview and selected file
- [ ] useEffect to initialize formData from profile

**Profile Picture Section**:
- [ ] Avatar display:
  - [ ] Shows preview if file selected (avatarPreview)
  - [ ] Shows current avatar if exists (currentAvatarUrl from avatarInfo)
  - [ ] Shows UserIcon placeholder if no avatar
  - [ ] Uses Next.js Image component with fill, object-cover
  - [ ] Circular: w-24 h-24 rounded-full
- [ ] File input (hidden):
  - [ ] Accepts `image/*`
  - [ ] Triggered by "Choose Photo" button
  - [ ] onChange calls handleFileChange
- [ ] handleFileChange validation:
  - [ ] Checks file type starts with 'image/'
  - [ ] Checks file size <= 5MB (5 * 1024 * 1024)
  - [ ] Shows toast errors for validation failures
  - [ ] Creates preview with FileReader and base64
- [ ] Upload button (when file selected):
  - [ ] Calls handleAvatarUpload
  - [ ] Shows loading state with Loader2 icon
  - [ ] Clears preview and file after success
- [ ] Remove button (when avatar exists):
  - [ ] Calls handleAvatarDelete
  - [ ] Shows confirmation (or just deletes - check UX)
  - [ ] Shows loading state
- [ ] Helper text: "JPG, PNG or WebP. Max 5MB. Will be resized to 512x512."

**Account Information Section**:
- [ ] Email input (unchanged functionality)
- [ ] Split name fields:
  - [ ] Two-column grid: grid-cols-2 gap-4
  - [ ] First name input with formData.first_name
  - [ ] Last name input with formData.last_name
- [ ] Timezone selector:
  - [ ] Uses Select component from shadcn/ui
  - [ ] Lists TIMEZONES array (UTC, America/New_York, Europe/London, etc.)
  - [ ] Shows IANA timezone strings
- [ ] Country selector:
  - [ ] Two-column grid with language
  - [ ] Uses Select component
  - [ ] Lists COUNTRIES array with {code, name}
  - [ ] Shows country names, stores 2-letter codes
- [ ] Language selector:
  - [ ] Uses Select component
  - [ ] Lists LANGUAGES array with {code, name}
  - [ ] Shows language names, stores ISO 639-1 codes
- [ ] Account status display (read-only, unchanged)

**Appearance Section (NEW)**:
- [ ] Section title: "Appearance"
- [ ] Description: "Customize how PodForger looks on your device"
- [ ] Theme selector:
  - [ ] Three buttons in grid-cols-3
  - [ ] Light, Dark, System buttons
  - [ ] Active button has variant="default", others "outline"
  - [ ] onClick calls handleThemeChange(theme)
  - [ ] Disabled during updatePreferences.isPending
  - [ ] Shows loading state appropriately

**Notification Preferences Section (NEW)**:
- [ ] Section title: "Notification Preferences"
- [ ] Description: "Choose which notifications you want to receive"
- [ ] Five notification toggles:
  - [ ] Episode Complete: "Get notified when an episode finishes generating"
  - [ ] Episode Error: "Get notified when an episode generation fails"
  - [ ] Podcast Invite: "Get notified when invited to podcast"
  - [ ] Weekly Digest: "Receive a weekly summary of your podcast activity"
  - [ ] Marketing Emails: "Receive news, updates, and special offers"
- [ ] Each toggle:
  - [ ] Uses Switch component from shadcn/ui
  - [ ] Label and description properly associated
  - [ ] Checked state from preferences?.email_on_*
  - [ ] onCheckedChange calls handleNotificationToggle(key, value)
  - [ ] Disabled during updatePreferences.isPending
  - [ ] Defaults to true/false per spec

**Password Section** (unchanged):
- [ ] New password and confirm password inputs
- [ ] Validation on form submit

**Form Submission**:
- [ ] handleSubmit builds updates object with only changed fields
- [ ] Compares formData against profile data
- [ ] Includes password if provided
- [ ] Shows "No changes to save" if empty
- [ ] Calls updateProfile.mutateAsync(updates)
- [ ] Shows success toast
- [ ] Clears password fields after success
- [ ] Shows error toast on failure

**Data Arrays**:
- [ ] TIMEZONES: Common timezones including UTC, major US/Europe/Asia
- [ ] COUNTRIES: {code, name} with major countries, ISO 3166-1 alpha-2
- [ ] LANGUAGES: {code, name} with major languages, ISO 639-1

**Verification**:
```bash
# Visual inspection in browser
# Test all form inputs work
# Test avatar upload with various file types and sizes
# Test theme switching applies immediately
# Test notification toggles update backend
# Test form validation (country must be 2 uppercase letters)
# Test cancel button resets form
```

---

### 10. Navigation Components Review

#### Sidebar (`frontend/components/layout/Sidebar.tsx`)

**New Imports**:
- [ ] `useAuth` from hooks
- [ ] `useAvatarInfo` from hooks
- [ ] `User as UserIcon` from lucide-react
- [ ] `Image` from next/image

**User Data**:
- [ ] Calls `useAuth()` to get user
- [ ] Calls `useAvatarInfo()` to get avatar data
- [ ] Derives avatarUrl: `avatarInfo?.has_avatar ? avatarInfo.avatar_url : null`
- [ ] Derives displayName: `user?.first_name || user?.email?.split('@')[0] || 'User'`

**User Profile Section** (at bottom of sidebar):
- [ ] Bordered top: `border-t border-slate-200 dark:border-slate-800`
- [ ] Padding: `px-3 py-4`
- [ ] Link to `/dashboard/settings`
- [ ] Avatar display:
  - [ ] w-8 h-8 rounded-full
  - [ ] Shows Next.js Image if avatarUrl exists
  - [ ] Shows UserIcon if no avatar
  - [ ] Proper fallback styling
- [ ] When not collapsed:
  - [ ] Shows displayName (first name or email username)
  - [ ] Shows full email below name
  - [ ] Text is truncated with ellipsis
  - [ ] Name is font-medium
  - [ ] Email is text-xs and muted color
- [ ] When collapsed:
  - [ ] Only shows avatar
  - [ ] Title attribute shows displayName on hover

**Styling**:
- [ ] Consistent with existing sidebar styling
- [ ] Dark mode support
- [ ] Hover states
- [ ] Responsive behavior

#### AuthenticatedHeader (`frontend/components/layout/AuthenticatedHeader.tsx`)

**New Imports**:
- [ ] `useAvatarInfo` from hooks
- [ ] `User as UserIcon` from lucide-react
- [ ] `AvatarImage` from ui/avatar (in addition to Avatar, AvatarFallback)

**User Data**:
- [ ] Calls `useAuth()` and `useAvatarInfo()`
- [ ] Derives avatarUrl, displayName, initials:
  - [ ] avatarUrl from avatarInfo
  - [ ] displayName: first_name || email username || 'User'
  - [ ] initials: first_name[0] || email[0] || 'U', uppercased

**Desktop Profile Menu**:
- [ ] Avatar component with Image:
  - [ ] Uses AvatarImage with src={avatarUrl} when avatar exists
  - [ ] AvatarFallback shows initials
  - [ ] w-8 h-8 size
- [ ] Shows displayName (not full email)
- [ ] ChevronDown icon
- [ ] Dropdown menu unchanged (Settings, Billing, Log Out)

**Mobile Menu**:
- [ ] Profile section at bottom after navigation links
- [ ] Border top separator
- [ ] Flex layout with avatar and text:
  - [ ] Avatar w-10 h-10
  - [ ] Shows AvatarImage if exists, else initials
  - [ ] displayName in font-medium
  - [ ] Full email in text-xs below
- [ ] Log Out button below

**Consistency**:
- [ ] Desktop and mobile show same user data
- [ ] Avatar display logic consistent
- [ ] Dark mode support
- [ ] Proper spacing and alignment

**Verification**:
```bash
# Visual testing in browser:
# 1. Desktop view (>= 768px): Check header dropdown shows avatar and first name
# 2. Mobile view (< 768px): Check mobile menu shows avatar and name
# 3. Sidebar: Check bottom section shows avatar with click to settings
# 4. Test with avatar uploaded: verify image displays
# 5. Test without avatar: verify initials show in colored circle
# 6. Test with no first name: verify email username shows
# 7. Dark mode: verify all avatar areas have proper contrast
```

---

### 11. Documentation Review

#### Database Documentation (`docs/db_datamodel.md`)

**Header Updates**:
- [ ] Last Updated date is current (2025-11-06)
- [ ] Status shows latest migration revision: 0208a9ac0c9a
- [ ] Table count updated to 39 tables (was 38)
- [ ] Authentication & User Management count is 5 tables (was 4)
- [ ] Lists: users, user_preferences, user_sessions, user_api_keys, user_roles

**Users Table Documentation**:
- [ ] `full_name` removed from fields table
- [ ] `first_name` added with VARCHAR(100), nullable
- [ ] `last_name` added with VARCHAR(100), nullable
- [ ] `timezone` added with VARCHAR(50), NOT NULL, default 'UTC'
- [ ] `country` added with CHAR(2), nullable, with ISO comment
- [ ] `preferred_language` added with VARCHAR(10), NOT NULL, default 'en'
- [ ] `avatar_data` added with BYTEA, nullable, with description
- [ ] `avatar_mime_type` added with VARCHAR(50), nullable
- [ ] `avatar_updated_date` added with TIMESTAMP, nullable
- [ ] All descriptions are clear and accurate
- [ ] Referenced By section includes `user_preferences`

**User Preferences Table Documentation (NEW)**:
- [ ] Full section added after users table, before user_sessions
- [ ] Table name, type, description correct
- [ ] All fields documented in table format:
  - [ ] preference_id, user_id, theme
  - [ ] Five email notification booleans
  - [ ] Timestamps
  - [ ] Correct types, nullable, defaults
- [ ] Indexes documented:
  - [ ] PRIMARY KEY on preference_id
  - [ ] UNIQUE constraint on user_id
- [ ] Foreign Key documented: user_id → users(user_id) ON DELETE CASCADE
- [ ] Theme values documented: (light/dark/system)

#### CLAUDE.md Updates

**Common Pitfalls Section** (lines 122-131):
- [ ] Item 7 added: User model changes note
- [ ] References migration 0208a9ac0c9a
- [ ] Mentions full_name → first_name/last_name split
- [ ] Item 8 added: User preferences note
- [ ] References user_preferences table usage

**Verification**:
```bash
# Check documentation consistency
cd docs && grep -n "0208a9ac0c9a" db_datamodel.md CLAUDE.md
# Should find references in both files

# Verify table count
cd docs && grep "39 tables" db_datamodel.md
```

---

## Cross-Cutting Concerns

### Security Review

**Authentication**:
- [ ] All profile/preferences/avatar endpoints require authentication
- [ ] Users can only access their own data (no user_id in URL)
- [ ] JWT tokens properly validated
- [ ] No session hijacking possible

**Avatar Security**:
- [ ] File size limit enforced (5MB) - prevents DoS
- [ ] File type validation (image/* only) - prevents malware upload
- [ ] Image verification with Pillow - prevents malicious files
- [ ] Binary data properly handled - no injection possible
- [ ] MIME type from processing, not client - prevents spoofing

**Data Validation**:
- [ ] Country code validation (2 uppercase letters)
- [ ] Language code validation (ISO 639-1 format)
- [ ] Timezone validation (IANA format, though not strictly enforced)
- [ ] Email format validated by Pydantic
- [ ] SQL injection prevented by SQLAlchemy ORM

**Privacy**:
- [ ] Avatar images not publicly accessible without authentication
- [ ] User preferences private
- [ ] Email notification settings respected

### Performance Review

**Database**:
- [ ] user_preferences has UNIQUE constraint on user_id (prevents duplicates)
- [ ] Foreign key indexes exist for joins
- [ ] No N+1 query issues (user + preferences loaded separately, okay for profile)
- [ ] Migration is efficient (single ALTER TABLE for multiple columns)

**Avatar Storage**:
- [ ] Database storage acceptable for 5MB max, 512x512 images
- [ ] JPEG compression with quality=85 reduces size
- [ ] Consider adding file size column for monitoring
- [ ] Consider migration to S3/blob storage if scale issues

**Frontend**:
- [ ] React Query caching reduces API calls (5 min staleTime)
- [ ] Optimistic updates not used (okay for infrequent operations)
- [ ] Avatar cached with query param for cache busting
- [ ] Image component uses Next.js optimization

**Theme Switching**:
- [ ] Immediate DOM update (no flash)
- [ ] System preference listener efficient
- [ ] Cleanup prevents memory leaks

### Error Handling Review

**Backend Errors**:
- [ ] ValueError used consistently for validation errors
- [ ] Clear error messages for users
- [ ] HTTP status codes correct (400, 404, 413, 422)
- [ ] Database errors logged properly
- [ ] No sensitive data in error messages

**Frontend Errors**:
- [ ] Toast notifications for all error states
- [ ] Loading states during async operations
- [ ] Disabled buttons during mutations
- [ ] Form validation before submission
- [ ] Network error handling

**Edge Cases**:
- [ ] No avatar case handled
- [ ] No preferences case handled (creates defaults)
- [ ] Large file upload rejected gracefully
- [ ] Invalid image format rejected gracefully
- [ ] Concurrent updates handled by database constraints

---

## Test Coverage Requirements

### Backend Tests (80%+ Coverage Required)

**Unit Tests**:
- [ ] `tests/unit/services/test_user_profile_service.py`:
  - [ ] Profile CRUD operations
  - [ ] Preferences with default creation
  - [ ] Avatar upload validation and processing
  - [ ] Avatar retrieval and deletion
  - [ ] Error cases for all operations
- [ ] `tests/unit/models/test_user.py`:
  - [ ] full_name computed property logic
  - [ ] has_avatar property
  - [ ] Relationship to preferences
- [ ] `tests/unit/schemas/test_user_schemas.py`:
  - [ ] Country code validation
  - [ ] Field validation rules
  - [ ] Schema serialization

**Integration Tests**:
- [ ] `tests/integration/api/test_user_profile_api.py`:
  - [ ] All API endpoints
  - [ ] Authentication requirements
  - [ ] Multipart form data (avatar upload)
  - [ ] Error responses (401, 404, 422)
- [ ] `tests/integration/test_user_preferences.py`:
  - [ ] Default preference creation
  - [ ] Theme updates
  - [ ] Notification toggle updates

**Migration Tests**:
- [ ] Test upgrade/downgrade in test database
- [ ] Verify data migration preserves names
- [ ] Verify default preferences created

### Frontend Tests

**Component Tests**:
- [ ] Settings page rendering
- [ ] Avatar upload flow
- [ ] Theme selector
- [ ] Notification toggles
- [ ] Form validation
- [ ] Error states

**Hook Tests**:
- [ ] React Query hooks behavior
- [ ] Cache invalidation
- [ ] Error handling

**Integration Tests** (Playwright):
- [ ] Complete user profile update flow
- [ ] Avatar upload and display
- [ ] Theme switching persistence
- [ ] Settings page navigation

---

## Migration & Deployment Checklist

**Pre-Deployment**:
- [ ] Backup production database
- [ ] Test migration on staging database
- [ ] Verify rollback works (downgrade migration)
- [ ] Check Pillow installed in requirements.txt

**Deployment Steps**:
```bash
# 1. Deploy backend code
git pull origin main

# 2. Run migration
docker-compose exec backend alembic upgrade head

# 3. Verify migration success
docker-compose exec backend alembic current

# 4. Check users table schema
docker-compose exec backend psql -U podforger -d podforger -c "\d users"

# 5. Check user_preferences created
docker-compose exec backend psql -U podforger -d podforger -c "\d user_preferences"

# 6. Verify existing users have preferences
docker-compose exec backend psql -U podforger -d podforger -c "SELECT COUNT(*) FROM user_preferences;"

# 7. Deploy frontend
cd frontend && npm run build && npm start

# 8. Test key flows:
#    - Login
#    - View settings page
#    - Update profile
#    - Upload avatar
#    - Switch theme
```

**Rollback Plan**:
```bash
# If issues found after deployment:
docker-compose exec backend alembic downgrade -1

# This will:
# - Drop user_preferences table
# - Restore full_name column
# - Restore full_name data from first_name + last_name
# - Remove new user detail columns
```

**Post-Deployment Monitoring**:
- [ ] Check error logs for avatar upload failures
- [ ] Monitor database size (BYTEA storage)
- [ ] Verify theme switching works
- [ ] Check email notification settings persist
- [ ] Monitor API response times

---

## Final Review Output

**Generate Report**: `docs/reports/USER-DETAILS-ENHANCEMENT-CODE-REVIEW-REPORT.md`

**Report Structure**:
1. Executive Summary
   - Implementation completeness score
   - Critical issues found
   - Recommendation (APPROVE / CONDITIONAL APPROVE / REJECT)

2. Detailed Findings
   - Category-by-category review results
   - Issues by severity (Critical, High, Medium, Low)
   - Security concerns
   - Performance concerns

3. Test Coverage Analysis
   - Current coverage percentage
   - Missing test cases
   - Test quality assessment

4. Documentation Quality
   - Completeness check
   - Accuracy verification
   - Suggested improvements

5. Migration Safety
   - Data migration analysis
   - Rollback plan verification
   - Deployment risk assessment

6. Action Items
   - Required fixes before merge
   - Recommended improvements
   - Future enhancements

**Review Standards**:
- **APPROVE**: 0 critical issues, 80%+ test coverage, all security checks pass
- **CONDITIONAL APPROVE**: Minor issues only, >70% coverage, security acceptable with notes
- **REJECT**: Any critical issues, <70% coverage, or security vulnerabilities

---

## Additional Context

**Why This Feature**:
- Personalization: Users want to see their name and avatar
- Preferences: Dark mode and notifications improve UX
- Scheduling: Timezone critical for podcast scheduling features
- Billing: Country needed for future payment integration
- i18n: Language reserved for future internationalization

**Design Decisions**:
- **Name Split**: Enables better personalization ("Hi John" vs "Hi john.doe@email.com")
- **Database Avatar Storage**: Simpler than S3 for MVP, acceptable for 512x512 JPEG
- **Theme System Preference**: Respects user's OS setting, common UX pattern
- **Separate Preferences Table**: Isolates settings from core auth, easier to extend
- **JPEG Conversion**: Consistent format, good compression, removes transparency issues

**Known Limitations**:
- Avatar max 5MB in database (not scalable to thousands of high-res uploads)
- No avatar compression ratio tracking
- No multi-avatar/profile picture history
- Timezone not validated against IANA database
- Country/language lists hardcoded (should be from database for production)

---

## Review Completion

After completing this review, create the report at:
`docs/reports/USER-DETAILS-ENHANCEMENT-CODE-REVIEW-REPORT.md`

Include:
- ✅ All checklist items status
- 🔍 Detailed findings for each section
- ⚠️ Security and performance concerns
- 📊 Test coverage analysis
- 🚀 Deployment readiness assessment
- 📝 Action items and recommendations

**Time Estimate**: 4-6 hours for thorough review
