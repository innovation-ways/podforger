# AI Agent Prompt: Update Users API Pydantic Models

**Contract**: `api-contracts/v1/users-api.yaml`
**Target Files**: 3 backend schema files + 1 API file
**Task**: Add camelCase aliases to 11 Pydantic models (~50 fields)
**Standard**: OpenAPI contract uses camelCase, Pydantic internal uses snake_case

---

## Objective

Update the Users API Pydantic models to support camelCase field names (as defined in the OpenAPI contract) while maintaining internal snake_case for database compatibility.

**Key Requirements**:
- ✅ Add `Field(alias="camelCase")` to all snake_case fields
- ✅ Add `model_config = ConfigDict(populate_by_name=True)` to all models
- ✅ Maintain backward compatibility (accepts both snake_case and camelCase)
- ✅ Preserve all existing validation logic
- ✅ Update model_config dictionary syntax to ConfigDict
- ✅ Maintain all existing imports and dependencies

---

## Files to Update

### File 1: `backend/app/schemas/user_profile.py` (5 models, 33 fields)
### File 2: `backend/app/schemas/user_preference.py` (5 models, 24 fields)
### File 3: `backend/app/schemas/admin_user.py` (NEW - create this file, 3 models)
### File 4: `backend/app/api/v1/admin/users.py` (query parameters update)

---

## Import Requirements

Ensure these imports are present in all schema files:

```python
from pydantic import BaseModel, Field, ConfigDict, field_validator, EmailStr
from typing import Optional
from datetime import datetime
```

---

## File 1: backend/app/schemas/user_profile.py

**Location**: `/home/user/podforger/backend/app/schemas/user_profile.py`

### Model 1.1: UserProfile

**Changes Required**: Add aliases to 10 fields

**Updated Code**:
```python
from pydantic import Field, ConfigDict

class UserProfile(BaseModel):
    """Schema for user profile information."""

    user_id: int = Field(..., alias="userId")
    email: str
    first_name: str | None = Field(None, alias="firstName")
    last_name: str | None = Field(None, alias="lastName")
    role: str
    is_active: bool = Field(..., alias="isActive")
    is_verified: bool = Field(..., alias="isVerified")

    # User details
    timezone: str
    country: str | None
    preferred_language: str = Field(..., alias="preferredLanguage")
    has_avatar: bool = Field(..., alias="hasAvatar")

    # Timestamps
    created_date: datetime = Field(..., alias="createdDate")
    last_login: datetime | None = Field(None, alias="lastLogin")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Fields Updated**: 10
- `user_id` → `userId`
- `first_name` → `firstName`
- `last_name` → `lastName`
- `is_active` → `isActive`
- `is_verified` → `isVerified`
- `preferred_language` → `preferredLanguage`
- `has_avatar` → `hasAvatar`
- `created_date` → `createdDate`
- `last_login` → `lastLogin`

---

### Model 1.2: UserProfileUpdate

**Changes Required**: Add aliases to 3 fields

**Updated Code**:
```python
class UserProfileUpdate(BaseModel):
    """Schema for updating user profile."""

    email: EmailStr | None = Field(None, description="New email address")
    first_name: str | None = Field(None, alias="firstName", max_length=100, description="First name")
    last_name: str | None = Field(None, alias="lastName", max_length=100, description="Last name")

    # User details
    timezone: str | None = Field(None, max_length=50, description="IANA timezone (e.g., 'America/New_York')")
    country: str | None = Field(None, min_length=2, max_length=2, description="ISO 3166-1 alpha-2 country code")
    preferred_language: str | None = Field(None, alias="preferredLanguage", max_length=10, description="ISO 639-1 language code")

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 3
- `first_name` → `firstName`
- `last_name` → `lastName`
- `preferred_language` → `preferredLanguage`

---

### Model 1.3: UserActivityStats

**Changes Required**: Add aliases to 5 fields

**Updated Code**:
```python
class UserActivityStats(BaseModel):
    """Schema for user activity statistics."""

    podcasts_created: int = Field(..., alias="podcastsCreated", description="Number of podcasts user owns")
    podcasts_collaborating: int = Field(..., alias="podcastsCollaborating", description="Number of podcasts user collaborates on")
    total_episodes: int = Field(..., alias="totalEpisodes", description="Total episodes across all podcasts")
    total_listening_time_minutes: int = Field(..., alias="totalListeningTimeMinutes", description="Estimated total listening time")
    last_active_date: datetime | None = Field(None, alias="lastActiveDate", description="Last activity timestamp")

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 5
- `podcasts_created` → `podcastsCreated`
- `podcasts_collaborating` → `podcastsCollaborating`
- `total_episodes` → `totalEpisodes`
- `total_listening_time_minutes` → `totalListeningTimeMinutes`
- `last_active_date` → `lastActiveDate`

---

### Model 1.4 & 1.5: NotificationPreferences (Deprecated - Update for Compatibility)

**Note**: These models are deprecated but should be updated for backward compatibility.

**NotificationPreferences** - Add aliases to 5 fields:
```python
class NotificationPreferences(BaseModel):
    """Schema for user notification preferences (DEPRECATED)."""

    email_on_episode_complete: bool = Field(True, alias="emailOnEpisodeComplete", description="Email when episode completes")
    email_on_episode_error: bool = Field(True, alias="emailOnEpisodeError", description="Email when episode generation fails")
    email_on_podcast_invite: bool = Field(True, alias="emailOnPodcastInvite", description="Email when invited to podcast")
    email_weekly_digest: bool = Field(False, alias="emailWeeklyDigest", description="Weekly digest email")
    email_marketing: bool = Field(False, alias="emailMarketing", description="Marketing and promotional emails")

    model_config = ConfigDict(populate_by_name=True)
```

**NotificationPreferencesUpdate** - Add aliases to 5 fields:
```python
class NotificationPreferencesUpdate(BaseModel):
    """Schema for updating notification preferences (DEPRECATED)."""

    email_on_episode_complete: bool | None = Field(None, alias="emailOnEpisodeComplete")
    email_on_episode_error: bool | None = Field(None, alias="emailOnEpisodeError")
    email_on_podcast_invite: bool | None = Field(None, alias="emailOnPodcastInvite")
    email_weekly_digest: bool | None = Field(None, alias="emailWeeklyDigest")
    email_marketing: bool | None = Field(None, alias="emailMarketing")

    model_config = ConfigDict(populate_by_name=True)
```

---

**File 1 Summary**: 5 models updated, 33 fields with aliases

---

## File 2: backend/app/schemas/user_preference.py

**Location**: `/home/user/podforger/backend/app/schemas/user_preference.py`

### Model 2.1: UserPreferencesRead

**Changes Required**: Add aliases to 9 fields

**Updated Code**:
```python
from pydantic import ConfigDict

class UserPreferencesRead(BaseModel):
    """User preferences response schema."""

    preference_id: int = Field(..., alias="preferenceId")
    user_id: int = Field(..., alias="userId")

    # Display preferences
    theme: ThemeType = "system"

    # Email notification preferences
    email_on_episode_complete: bool = Field(True, alias="emailOnEpisodeComplete")
    email_on_episode_error: bool = Field(True, alias="emailOnEpisodeError")
    email_on_podcast_invite: bool = Field(True, alias="emailOnPodcastInvite")
    email_weekly_digest: bool = Field(False, alias="emailWeeklyDigest")
    email_marketing: bool = Field(False, alias="emailMarketing")

    # Timestamps
    created_date: datetime = Field(..., alias="createdDate")
    updated_date: datetime = Field(..., alias="updatedDate")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Fields Updated**: 9

---

### Model 2.2: UserPreferencesUpdate

**Changes Required**: Add aliases to 5 fields

**Updated Code**:
```python
class UserPreferencesUpdate(BaseModel):
    """User preferences partial update schema (PATCH)."""

    theme: Optional[ThemeType] = None

    email_on_episode_complete: Optional[bool] = Field(None, alias="emailOnEpisodeComplete")
    email_on_episode_error: Optional[bool] = Field(None, alias="emailOnEpisodeError")
    email_on_podcast_invite: Optional[bool] = Field(None, alias="emailOnPodcastInvite")
    email_weekly_digest: Optional[bool] = Field(None, alias="emailWeeklyDigest")
    email_marketing: Optional[bool] = Field(None, alias="emailMarketing")

    model_config = ConfigDict(populate_by_name=True)
```

---

### Model 2.3: UserPreferencesReplace

**Changes Required**: Add aliases to 5 fields

**Updated Code**:
```python
class UserPreferencesReplace(BaseModel):
    """User preferences full replace schema (PUT)."""

    theme: ThemeType = "system"

    email_on_episode_complete: bool = Field(True, alias="emailOnEpisodeComplete")
    email_on_episode_error: bool = Field(True, alias="emailOnEpisodeError")
    email_on_podcast_invite: bool = Field(True, alias="emailOnPodcastInvite")
    email_weekly_digest: bool = Field(False, alias="emailWeeklyDigest")
    email_marketing: bool = Field(False, alias="emailMarketing")

    model_config = ConfigDict(populate_by_name=True)
```

---

### Model 2.4: AvatarUploadResponse

**Changes Required**: Add aliases to 2 fields

**Updated Code**:
```python
class AvatarUploadResponse(BaseModel):
    """Response schema for avatar upload."""

    success: bool
    message: str
    has_avatar: bool = Field(..., alias="hasAvatar")
    avatar_updated_date: datetime = Field(..., alias="avatarUpdatedDate")

    model_config = ConfigDict(populate_by_name=True)
```

---

### Model 2.5: AvatarInfoResponse

**Changes Required**: Add aliases to 3 fields

**Updated Code**:
```python
class AvatarInfoResponse(BaseModel):
    """Response schema for avatar information."""

    has_avatar: bool = Field(..., alias="hasAvatar")
    avatar_url: Optional[str] = Field(None, alias="avatarUrl")
    avatar_updated_date: Optional[datetime] = Field(None, alias="avatarUpdatedDate")

    model_config = ConfigDict(populate_by_name=True)
```

---

**File 2 Summary**: 5 models updated, 24 fields with aliases

---

## File 3: backend/app/schemas/admin_user.py (NEW FILE - CREATE THIS)

**Location**: `/home/user/podforger/backend/app/schemas/admin_user.py`

**Purpose**: Dedicated schemas for admin user management endpoints

**Full File Content**:
```python
"""Admin user management schemas."""
from pydantic import BaseModel, EmailStr, Field, ConfigDict


class AdminUserSummary(BaseModel):
    """User summary for admin list/detail views."""

    id: int
    email: str
    name: str
    role: str
    status: str
    is_verified: bool = Field(..., alias="isVerified")
    podcast_count: int = Field(0, alias="podcastCount")
    last_login_at: str | None = Field(None, alias="lastLoginAt")
    created_at: str | None = Field(None, alias="createdAt")

    model_config = ConfigDict(populate_by_name=True)


class AdminUserCreate(BaseModel):
    """Create user request (admin)."""

    email: EmailStr
    name: str | None = None
    role: str = "user"
    status: str = "active"
    password: str | None = Field(None, min_length=12)

    model_config = ConfigDict(populate_by_name=True)


class AdminUserUpdate(BaseModel):
    """Update user request (admin)."""

    email: EmailStr | None = None
    name: str | None = None
    role: str | None = None
    status: str | None = None

    model_config = ConfigDict(populate_by_name=True)
```

**Models Created**: 3
**Fields with Aliases**: 4
- `is_verified` → `isVerified`
- `podcast_count` → `podcastCount`
- `last_login_at` → `lastLoginAt`
- `created_at` → `createdAt`

---

## File 4: backend/app/api/v1/admin/users.py

**Location**: `/home/user/podforger/backend/app/api/v1/admin/users.py`

### Update 4.1: Query Parameter Aliases

**Find the list_users function** and update query parameters:

**Current Code** (approximate lines 29-36):
```python
async def list_users(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    sort_field: str = Query("created_date"),  # ❌ no alias
    sort_order: str = Query("DESC"),          # ❌ no alias
    q: Optional[str] = Query(None),
    role: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None, alias="status"),
```

**Required Update**:
```python
async def list_users(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    sort_field: str = Query("created_date", alias="sortField"),  # ✅ add alias
    sort_order: str = Query("DESC", alias="sortOrder"),          # ✅ add alias
    q: Optional[str] = Query(None),
    role: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None, alias="status"),
```

**Changes**: Add aliases to 2 query parameters
- `sort_field` → accepts `sortField` from frontend
- `sort_order` → accepts `sortOrder` from frontend

---

### Update 4.2: Import AdminUserSummary Schema

**Add import** at the top of the file:

```python
from app.schemas.admin_user import AdminUserSummary, AdminUserCreate, AdminUserUpdate
```

---

### Update 4.3: Use AdminUserSummary for Response

**Find the response building code** (approximate lines 96-106):

**Current Code**:
```python
user_data.append({
    "id": user.user_id,
    "email": user.email,
    "name": user.full_name or "",
    "role": user.role,
    "status": "active" if user.is_active else "inactive",
    "is_verified": user.is_verified,  # ❌ snake_case
    "podcast_count": podcast_counts.get(user.user_id, 0),  # ❌ snake_case
    "last_login_at": user.last_login.isoformat() if user.last_login else None,  # ❌ snake_case
    "created_at": user.created_date.isoformat() if user.created_date else None,  # ❌ snake_case
})
```

**Required Update**:
```python
# Use AdminUserSummary schema for proper serialization
user_summary = AdminUserSummary(
    id=user.user_id,
    email=user.email,
    name=user.full_name or "",
    role=user.role,
    status="active" if user.is_active else "inactive",
    is_verified=user.is_verified,
    podcast_count=podcast_counts.get(user.user_id, 0),
    last_login_at=user.last_login.isoformat() if user.last_login else None,
    created_at=user.created_date.isoformat() if user.created_date else None,
)
user_data.append(user_summary.model_dump(by_alias=True))  # Serialize as camelCase
```

**Alternative (Quick Fix)** - Manually use camelCase:
```python
user_data.append({
    "id": user.user_id,
    "email": user.email,
    "name": user.full_name or "",
    "role": user.role,
    "status": "active" if user.is_active else "inactive",
    "isVerified": user.is_verified,  # ✅ camelCase
    "podcastCount": podcast_counts.get(user.user_id, 0),  # ✅ camelCase
    "lastLoginAt": user.last_login.isoformat() if user.last_login else None,  # ✅ camelCase
    "createdAt": user.created_date.isoformat() if user.created_date else None,  # ✅ camelCase
})
```

---

## Testing Requirements

After making the changes, verify that:

### 1. Import Check
```bash
cd /home/user/podforger/backend
python -c "from app.schemas.user_profile import UserProfile, UserProfileUpdate, UserActivityStats; from app.schemas.user_preference import UserPreferencesRead, UserPreferencesUpdate; from app.schemas.admin_user import AdminUserSummary; print('All imports successful')"
```

### 2. CamelCase Acceptance Test
```python
from app.schemas.user_profile import UserProfile
from app.schemas.user_preference import UserPreferencesRead
from app.schemas.admin_user import AdminUserSummary

# Test UserProfile accepts camelCase
user_data = {
    "userId": 123,
    "email": "test@example.com",
    "firstName": "John",
    "lastName": "Doe",
    "role": "user",
    "isActive": True,
    "isVerified": False,
    "timezone": "UTC",
    "country": "US",
    "preferredLanguage": "en",
    "hasAvatar": False,
    "createdDate": "2025-01-15T10:30:00Z",
    "lastLogin": None,
}
profile = UserProfile(**user_data)
assert profile.user_id == 123
assert profile.first_name == "John"
print("✅ UserProfile camelCase acceptance works")

# Test AdminUserSummary accepts camelCase
admin_data = {
    "id": 123,
    "email": "test@example.com",
    "name": "John Doe",
    "role": "user",
    "status": "active",
    "isVerified": True,
    "podcastCount": 5,
    "lastLoginAt": "2025-11-14T08:15:00Z",
    "createdAt": "2025-01-15T10:30:00Z",
}
admin_user = AdminUserSummary(**admin_data)
assert admin_user.is_verified is True
assert admin_user.podcast_count == 5
print("✅ AdminUserSummary camelCase acceptance works")
```

### 3. Serialization Test
```python
# Test camelCase serialization
serialized = profile.model_dump(by_alias=True)
assert "userId" in serialized
assert "firstName" in serialized
assert "isActive" in serialized
assert "preferredLanguage" in serialized
assert "hasAvatar" in serialized
assert "user_id" not in serialized  # snake_case should NOT appear
print("✅ CamelCase serialization works")
```

---

## Critical Rules

**DO NOT**:
- ❌ Remove or modify existing field validators
- ❌ Change field types or constraints
- ❌ Remove existing methods
- ❌ Modify database field names
- ❌ Change default values
- ❌ Remove backward compatibility (populate_by_name=True is required)

**DO**:
- ✅ Only add `alias="camelCase"` parameters to Field()
- ✅ Only update `model_config` syntax
- ✅ Preserve all existing validation logic
- ✅ Keep all existing imports
- ✅ Maintain exact field order

---

## Summary of Changes

| File | Models Updated | Fields with Aliases | New Config |
|------|---------------|-------------------|------------|
| user_profile.py | 5 | 33 | ✅ |
| user_preference.py | 5 | 24 | ✅ |
| admin_user.py (NEW) | 3 | 4 | ✅ |
| admin/users.py | Query params | 2 | N/A |
| **TOTAL** | **13** | **63 fields** | **11 models** |

---

## Expected Outcome

After applying these changes:

1. ✅ Backend accepts camelCase requests from frontend
2. ✅ Backend returns camelCase responses to frontend
3. ✅ Backend still accepts snake_case (backward compatibility)
4. ✅ Internal code still uses snake_case (database compatibility)
5. ✅ OpenAPI contract matches actual API behavior
6. ✅ TypeScript type generation will produce correct types
7. ✅ No breaking changes (dual support during migration)

---

## Validation Command

After making changes, run:
```bash
cd /home/user/podforger/backend
python -m pytest tests/unit/schemas/ -v -k user
python -m pytest tests/integration/api/v1/test_users.py -v
```

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/users-api.yaml`
- **Backend Update Spec**: `docs/reports/contract-extraction/users-backend-updates.md`
- **Frontend Mismatches**: `docs/reports/contract-extraction/users-frontend-mismatches.md`

---

**Agent Instructions**: Read this entire document, then update the 3 schema files and 1 API file with the exact changes specified above. Create the new `admin_user.py` file. Preserve all existing code except where explicitly instructed to modify.
