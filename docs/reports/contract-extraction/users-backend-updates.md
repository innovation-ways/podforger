# Users API - Backend Pydantic Adaptation Plan

**Generated**: 2025-11-14
**Contract**: `api-contracts/v1/users-api.yaml`
**Backend Schemas**: `backend/app/schemas/user*.py`
**Purpose**: Update Pydantic models to accept camelCase from frontend

---

## Executive Summary

**Files Requiring Updates**: 3
- `backend/app/schemas/user_profile.py` (5 models)
- `backend/app/schemas/user_preference.py` (6 models)
- `backend/app/api/v1/admin/users.py` (query parameters)

**Total Models to Update**: 11
**Total Fields Requiring Aliases**: ~50
**Estimated Time**: 3-4 hours

---

## Overview: Field Alias Pattern

### Problem

**Frontend sends camelCase**:
```json
{
  "userId": 123,
  "firstName": "John",
  "lastName": "Doe",
  "emailOnEpisodeComplete": true
}
```

**Backend expects snake_case** (current):
```python
class UserProfile(BaseModel):
    user_id: int
    first_name: str
    last_name: str
    email_on_episode_complete: bool
```

**Result**: 400 Bad Request - Fields not recognized

---

### Solution: Field Aliases

**Update Pydantic models** to accept both:
```python
from pydantic import Field, ConfigDict

class UserProfile(BaseModel):
    user_id: int = Field(..., alias="userId")
    first_name: str | None = Field(None, alias="firstName")
    last_name: str | None = Field(None, alias="lastName")
    email_on_episode_complete: bool = Field(True, alias="emailOnEpisodeComplete")

    model_config = ConfigDict(populate_by_name=True)
```

**Benefits**:
- ✅ Accepts camelCase from frontend: `{ "userId": 123 }`
- ✅ Still works internally with snake_case: `user.user_id`
- ✅ Contract uses camelCase: `userId`
- ✅ TypeScript types match contract: `userId: number`
- ✅ Backward compatible (if needed)

**Response Serialization**:
```python
# By default, Pydantic serializes using field names (snake_case)
user.model_dump()  # {"user_id": 123, "first_name": "John"}

# To serialize as camelCase, use alias:
user.model_dump(by_alias=True)  # {"userId": 123, "firstName": "John"}
```

**Note**: FastAPI response_model automatically uses aliases when serializing, so responses will be camelCase.

---

## File 1: backend/app/schemas/user_profile.py

**Location**: `/home/user/podforger/backend/app/schemas/user_profile.py`
**Models to Update**: 5

---

### Model 1.1: UserProfile

**Current** (lines 12-33):
```python
class UserProfile(BaseModel):
    """Schema for user profile information."""

    user_id: int
    email: str
    first_name: str | None
    last_name: str | None
    role: str
    is_active: bool
    is_verified: bool

    # User details
    timezone: str
    country: str | None
    preferred_language: str
    has_avatar: bool

    # Timestamps
    created_date: datetime
    last_login: datetime | None

    model_config = {"from_attributes": True}
```

**Required**:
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

**Current** (lines 36-47):
```python
class UserProfileUpdate(BaseModel):
    """Schema for updating user profile."""

    email: EmailStr | None = Field(None, description="New email address")
    first_name: str | None = Field(None, max_length=100, description="First name")
    last_name: str | None = Field(None, max_length=100, description="Last name")

    # User details
    timezone: str | None = Field(None, max_length=50, description="IANA timezone (e.g., 'America/New_York')")
    country: str | None = Field(None, min_length=2, max_length=2, description="ISO 3166-1 alpha-2 country code")
    preferred_language: str | None = Field(None, max_length=10, description="ISO 639-1 language code")
```

**Required**:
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

**Current** (lines 49-57):
```python
class UserActivityStats(BaseModel):
    """Schema for user activity statistics."""

    podcasts_created: int = Field(..., description="Number of podcasts user owns")
    podcasts_collaborating: int = Field(..., description="Number of podcasts user collaborates on")
    total_episodes: int = Field(..., description="Total episodes across all podcasts")
    total_listening_time_minutes: int = Field(..., description="Estimated total listening time")
    last_active_date: datetime | None = Field(..., description="Last activity timestamp")
```

**Required**:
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

### Model 1.4: NotificationPreferences (Deprecated but update for compatibility)

**Current** (lines 59-71):
```python
class NotificationPreferences(BaseModel):
    """Schema for user notification preferences.

    NOTE: This schema is deprecated in favor of UserPreferencesRead in user_preference.py
    Kept for backward compatibility only.
    """

    email_on_episode_complete: bool = Field(True, description="Email when episode completes")
    email_on_episode_error: bool = Field(True, description="Email when episode generation fails")
    email_on_podcast_invite: bool = Field(True, description="Email when invited to podcast")
    email_weekly_digest: bool = Field(False, description="Weekly digest email")
    email_marketing: bool = Field(False, description="Marketing and promotional emails")
```

**Required**:
```python
class NotificationPreferences(BaseModel):
    """Schema for user notification preferences.

    NOTE: This schema is deprecated in favor of UserPreferencesRead in user_preference.py
    Kept for backward compatibility only.
    """

    email_on_episode_complete: bool = Field(True, alias="emailOnEpisodeComplete", description="Email when episode completes")
    email_on_episode_error: bool = Field(True, alias="emailOnEpisodeError", description="Email when episode generation fails")
    email_on_podcast_invite: bool = Field(True, alias="emailOnPodcastInvite", description="Email when invited to podcast")
    email_weekly_digest: bool = Field(False, alias="emailWeeklyDigest", description="Weekly digest email")
    email_marketing: bool = Field(False, alias="emailMarketing", description="Marketing and promotional emails")

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 5

---

### Model 1.5: NotificationPreferencesUpdate (Deprecated but update for compatibility)

**Current** (lines 73-85):
```python
class NotificationPreferencesUpdate(BaseModel):
    """Schema for updating notification preferences.

    NOTE: This schema is deprecated in favor of UserPreferencesUpdate in user_preference.py
    Kept for backward compatibility only.
    """

    email_on_episode_complete: bool | None = None
    email_on_episode_error: bool | None = None
    email_on_podcast_invite: bool | None = None
    email_weekly_digest: bool | None = None
    email_marketing: bool | None = None
```

**Required**:
```python
class NotificationPreferencesUpdate(BaseModel):
    """Schema for updating notification preferences.

    NOTE: This schema is deprecated in favor of UserPreferencesUpdate in user_preference.py
    Kept for backward compatibility only.
    """

    email_on_episode_complete: bool | None = Field(None, alias="emailOnEpisodeComplete")
    email_on_episode_error: bool | None = Field(None, alias="emailOnEpisodeError")
    email_on_podcast_invite: bool | None = Field(None, alias="emailOnPodcastInvite")
    email_weekly_digest: bool | None = Field(None, alias="emailWeeklyDigest")
    email_marketing: bool | None = Field(None, alias="emailMarketing")

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 5

---

**File 1 Summary**:
- Models Updated: 5
- Total Fields: 33
- ConfigDict Added: 5

---

## File 2: backend/app/schemas/user_preference.py

**Location**: `/home/user/podforger/backend/app/schemas/user_preference.py`
**Models to Update**: 6

---

### Model 2.1: UserPreferencesRead

**Current** (lines 10-30):
```python
class UserPreferencesRead(BaseModel):
    """User preferences response schema."""

    preference_id: int
    user_id: int

    # Display preferences
    theme: ThemeType = "system"

    # Email notification preferences
    email_on_episode_complete: bool = True
    email_on_episode_error: bool = True
    email_on_podcast_invite: bool = True
    email_weekly_digest: bool = False
    email_marketing: bool = False

    # Timestamps
    created_date: datetime
    updated_date: datetime

    model_config = {"from_attributes": True}
```

**Required**:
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
- `preference_id` → `preferenceId`
- `user_id` → `userId`
- `email_on_episode_complete` → `emailOnEpisodeComplete`
- `email_on_episode_error` → `emailOnEpisodeError`
- `email_on_podcast_invite` → `emailOnPodcastInvite`
- `email_weekly_digest` → `emailWeeklyDigest`
- `email_marketing` → `emailMarketing`
- `created_date` → `createdDate`
- `updated_date` → `updatedDate`

---

### Model 2.2: UserPreferencesUpdate

**Current** (lines 33-48):
```python
class UserPreferencesUpdate(BaseModel):
    """User preferences partial update schema.

    All fields are optional for PATCH operations.
    """

    # Display preferences
    theme: Optional[ThemeType] = None

    # Email notification preferences
    email_on_episode_complete: Optional[bool] = None
    email_on_episode_error: Optional[bool] = None
    email_on_podcast_invite: Optional[bool] = None
    email_weekly_digest: Optional[bool] = None
    email_marketing: Optional[bool] = None
```

**Required**:
```python
class UserPreferencesUpdate(BaseModel):
    """User preferences partial update schema.

    All fields are optional for PATCH operations.
    """

    # Display preferences
    theme: Optional[ThemeType] = None

    # Email notification preferences
    email_on_episode_complete: Optional[bool] = Field(None, alias="emailOnEpisodeComplete")
    email_on_episode_error: Optional[bool] = Field(None, alias="emailOnEpisodeError")
    email_on_podcast_invite: Optional[bool] = Field(None, alias="emailOnPodcastInvite")
    email_weekly_digest: Optional[bool] = Field(None, alias="emailWeeklyDigest")
    email_marketing: Optional[bool] = Field(None, alias="emailMarketing")

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 5

---

### Model 2.3: UserPreferencesReplace

**Current** (lines 50-65):
```python
class UserPreferencesReplace(BaseModel):
    """User preferences full replace schema for PUT operations.

    All fields required - replaces entire preferences object.
    """

    # Display preferences
    theme: ThemeType = "system"

    # Email notification preferences
    email_on_episode_complete: bool = True
    email_on_episode_error: bool = True
    email_on_podcast_invite: bool = True
    email_weekly_digest: bool = False
    email_marketing: bool = False
```

**Required**:
```python
class UserPreferencesReplace(BaseModel):
    """User preferences full replace schema for PUT operations.

    All fields required - replaces entire preferences object.
    """

    # Display preferences
    theme: ThemeType = "system"

    # Email notification preferences
    email_on_episode_complete: bool = Field(True, alias="emailOnEpisodeComplete")
    email_on_episode_error: bool = Field(True, alias="emailOnEpisodeError")
    email_on_podcast_invite: bool = Field(True, alias="emailOnPodcastInvite")
    email_weekly_digest: bool = Field(False, alias="emailWeeklyDigest")
    email_marketing: bool = Field(False, alias="emailMarketing")

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 5

---

### Model 2.4: AvatarUploadResponse

**Current** (lines 67-74):
```python
class AvatarUploadResponse(BaseModel):
    """Response schema for avatar upload."""

    success: bool
    message: str
    has_avatar: bool
    avatar_updated_date: datetime
```

**Required**:
```python
class AvatarUploadResponse(BaseModel):
    """Response schema for avatar upload."""

    success: bool
    message: str
    has_avatar: bool = Field(..., alias="hasAvatar")
    avatar_updated_date: datetime = Field(..., alias="avatarUpdatedDate")

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 2
- `has_avatar` → `hasAvatar`
- `avatar_updated_date` → `avatarUpdatedDate`

---

### Model 2.5: AvatarInfoResponse

**Current** (lines 76-82):
```python
class AvatarInfoResponse(BaseModel):
    """Response schema for avatar information."""

    has_avatar: bool
    avatar_url: Optional[str] = None
    avatar_updated_date: Optional[datetime] = None
```

**Required**:
```python
class AvatarInfoResponse(BaseModel):
    """Response schema for avatar information."""

    has_avatar: bool = Field(..., alias="hasAvatar")
    avatar_url: Optional[str] = Field(None, alias="avatarUrl")
    avatar_updated_date: Optional[datetime] = Field(None, alias="avatarUpdatedDate")

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 3
- `has_avatar` → `hasAvatar`
- `avatar_url` → `avatarUrl`
- `avatar_updated_date` → `avatarUpdatedDate`

---

**File 2 Summary**:
- Models Updated: 5
- Total Fields: 24
- ConfigDict Added: 5

---

## File 3: backend/app/api/v1/admin/users.py

**Location**: `/home/user/podforger/backend/app/api/v1/admin/users.py`
**Updates Required**: Query parameter standardization

---

### Update 3.1: List Users Endpoint - Query Parameters

**Current** (lines 29-36):
```python
async def list_users(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    sort_field: str = Query("created_date"),  # ❌ snake_case
    sort_order: str = Query("DESC"),          # ❌ snake_case
    q: Optional[str] = Query(None, description="Search query"),
    role: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None, alias="status"),
```

**Required**:
```python
async def list_users(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    sort_field: str = Query("created_date", alias="sortField"),  # ✅ accepts camelCase
    sort_order: str = Query("DESC", alias="sortOrder"),          # ✅ accepts camelCase
    q: Optional[str] = Query(None, description="Search query"),
    role: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None, alias="status"),
```

**Changes**:
- Add `alias="sortField"` to `sort_field` parameter
- Add `alias="sortOrder"` to `sort_order` parameter

**Note**: Keep internal variable names as snake_case for consistency with Python conventions.

---

### Update 3.2: Response Field Mapping

**Current** (lines 96-106):
```python
user_data.append({
    "id": user.user_id,
    "email": user.email,
    "name": user.full_name or "",
    "role": user.role,
    "status": "active" if user.is_active else "inactive",
    "is_verified": user.is_verified,
    "podcast_count": podcast_counts.get(user.user_id, 0),
    "last_login_at": user.last_login.isoformat() if user.last_login else None,
    "created_at": user.created_date.isoformat() if user.created_date else None,
})
```

**Required**: Use Pydantic schema for response (recommended):
```python
# Create AdminUserSummary schema in backend/app/schemas/admin_user.py
from pydantic import BaseModel, Field, ConfigDict

class AdminUserSummary(BaseModel):
    """Admin user list/detail response schema."""

    id: int
    email: str
    name: str
    role: str
    status: str
    is_verified: bool = Field(..., alias="isVerified")
    podcast_count: int = Field(..., alias="podcastCount")
    last_login_at: str | None = Field(None, alias="lastLoginAt")
    created_at: str | None = Field(None, alias="createdAt")

    model_config = ConfigDict(populate_by_name=True)

# Then use in endpoint
from app.schemas.admin_user import AdminUserSummary

@router.get("", response_model=dict)
async def list_users(...):
    # ... existing code ...

    user_data = []
    for user in users:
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

    return {
        "items": user_data,
        "total": total,
    }
```

**Alternative (Quick Fix)**: Manually map field names in response dict:
```python
user_data.append({
    "id": user.user_id,
    "email": user.email,
    "name": user.full_name or "",
    "role": user.role,
    "status": "active" if user.is_active else "inactive",
    "isVerified": user.is_verified,         # ✅ camelCase
    "podcastCount": podcast_counts.get(user.user_id, 0),  # ✅ camelCase
    "lastLoginAt": user.last_login.isoformat() if user.last_login else None,  # ✅ camelCase
    "createdAt": user.created_date.isoformat() if user.created_date else None,  # ✅ camelCase
})
```

---

**File 3 Summary**:
- Endpoints Updated: 3 (list, get, create/update responses)
- Query Parameters: 2
- Response Fields: 4

---

## Additional File: backend/app/schemas/admin_user.py (NEW)

**Create New File**: `backend/app/schemas/admin_user.py`

**Purpose**: Dedicated schemas for admin user management endpoints

**Content**:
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

**Update Import** in `backend/app/api/v1/admin/users.py`:
```python
from app.schemas.admin_user import AdminUserSummary, AdminUserCreate, AdminUserUpdate
```

---

## Implementation Checklist

### Phase 1: Update Pydantic Schemas

- [ ] **File 1**: `backend/app/schemas/user_profile.py`
  - [ ] UserProfile (10 fields)
  - [ ] UserProfileUpdate (3 fields)
  - [ ] UserActivityStats (5 fields)
  - [ ] NotificationPreferences (5 fields)
  - [ ] NotificationPreferencesUpdate (5 fields)

- [ ] **File 2**: `backend/app/schemas/user_preference.py`
  - [ ] UserPreferencesRead (9 fields)
  - [ ] UserPreferencesUpdate (5 fields)
  - [ ] UserPreferencesReplace (5 fields)
  - [ ] AvatarUploadResponse (2 fields)
  - [ ] AvatarInfoResponse (3 fields)

- [ ] **File 3**: Create `backend/app/schemas/admin_user.py`
  - [ ] AdminUserSummary (4 fields)
  - [ ] AdminUserCreate
  - [ ] AdminUserUpdate

### Phase 2: Update API Endpoints

- [ ] **File 4**: `backend/app/api/v1/admin/users.py`
  - [ ] Update query parameters (sortField, sortOrder)
  - [ ] Update response serialization (use AdminUserSummary schema)
  - [ ] Update all endpoints (list, get, create, update)

### Phase 3: Testing

- [ ] Unit tests for Pydantic model serialization
  ```python
  def test_user_profile_accepts_camelcase():
      data = {
          "userId": 123,
          "email": "test@example.com",
          "firstName": "John",
          "lastName": "Doe",
          "isActive": True,
          # ... all camelCase fields
      }
      profile = UserProfile(**data)
      assert profile.user_id == 123
      assert profile.first_name == "John"

  def test_user_profile_serializes_to_camelcase():
      profile = UserProfile(
          user_id=123,
          email="test@example.com",
          first_name="John",
          # ... all fields
      )
      serialized = profile.model_dump(by_alias=True)
      assert "userId" in serialized
      assert "firstName" in serialized
      assert "user_id" not in serialized
  ```

- [ ] Integration tests for API endpoints
  ```python
  async def test_list_users_camelcase_params():
      response = await client.get(
          "/api/v1/admin/users",
          params={"sortField": "createdAt", "sortOrder": "DESC"}
      )
      assert response.status_code == 200
      data = response.json()
      assert "items" in data
      # Check response uses camelCase
      assert "userId" in data["items"][0]
      assert "firstName" in data["items"][0]
  ```

- [ ] Contract testing with Schemathesis
  ```bash
  schemathesis run api-contracts/v1/users-api.yaml \
    --base-url http://localhost:8000 \
    --auth-type bearer \
    --auth $TOKEN \
    --checks all
  ```

### Phase 4: Documentation

- [ ] Update OpenAPI spec comments in code
- [ ] Update API documentation
- [ ] Create migration guide for other developers

---

## Automated Update Script (Optional)

**Script**: `scripts/add-field-aliases.py`

```python
"""
Automated script to add Field(alias="...") to Pydantic models.
Use with caution - review changes before committing.
"""
import re
from pathlib import Path


def snake_to_camel(snake_str: str) -> str:
    """Convert snake_case to camelCase."""
    components = snake_str.split('_')
    return components[0] + ''.join(x.title() for x in components[1:])


def add_aliases_to_file(file_path: Path):
    """Add Field(alias="...") to snake_case fields in Pydantic models."""
    content = file_path.read_text()

    # Pattern: field_name: type = value
    # Replace with: field_name: type = Field(value, alias="fieldName")
    pattern = r'(\s+)([a-z][a-z0-9_]*): ([^\n]+?)(\s*=\s*(?!Field\()([^\n]+))?'

    def replacement(match):
        indent = match.group(1)
        field_name = match.group(2)
        field_type = match.group(3)
        has_default = match.group(4) is not None
        default_value = match.group(5) if has_default else None

        # Skip if already has Field
        if 'Field(' in (default_value or ''):
            return match.group(0)

        # Skip if no underscore (already camelCase or single word)
        if '_' not in field_name:
            return match.group(0)

        camel_name = snake_to_camel(field_name)

        if has_default:
            return f'{indent}{field_name}: {field_type} = Field({default_value}, alias="{camel_name}")'
        else:
            return f'{indent}{field_name}: {field_type} = Field(..., alias="{camel_name}")'

    updated_content = re.sub(pattern, replacement, content)

    # Add ConfigDict if not present
    if 'model_config' not in updated_content and 'Field(' in updated_content:
        # Find class definitions and add ConfigDict after
        class_pattern = r'(class \w+\(BaseModel\):(?:\n    """[^"]*""")?\n)'
        updated_content = re.sub(
            class_pattern,
            r'\1    model_config = ConfigDict(populate_by_name=True)\n',
            updated_content
        )

    file_path.write_text(updated_content)
    print(f"Updated: {file_path}")


if __name__ == "__main__":
    # Files to update
    files = [
        Path("backend/app/schemas/user_profile.py"),
        Path("backend/app/schemas/user_preference.py"),
    ]

    for file_path in files:
        if file_path.exists():
            print(f"Processing: {file_path}")
            add_aliases_to_file(file_path)
        else:
            print(f"File not found: {file_path}")
```

**Usage**:
```bash
# IMPORTANT: Review changes before committing!
python scripts/add-field-aliases.py

# Review changes
git diff backend/app/schemas/

# If good, commit
git add backend/app/schemas/
git commit -m "Add Field(alias=...) for camelCase support"
```

**Note**: This script is a starting point. Manual review is REQUIRED as it may not handle all edge cases (Field with multiple arguments, complex types, etc.).

---

## Testing Strategy

### 1. Unit Tests

**File**: `tests/unit/schemas/test_user_schemas.py`

```python
import pytest
from datetime import datetime
from backend.app.schemas.user_profile import UserProfile, UserProfileUpdate
from backend.app.schemas.user_preference import UserPreferencesRead


class TestUserProfileCamelCase:
    """Test UserProfile accepts and serializes camelCase."""

    def test_accepts_camelcase_input(self):
        """Should accept camelCase field names from frontend."""
        data = {
            "userId": 123,
            "email": "test@example.com",
            "firstName": "John",
            "lastName": "Doe",
            "role": "user",
            "isActive": True,
            "isVerified": True,
            "timezone": "America/New_York",
            "country": "US",
            "preferredLanguage": "en",
            "hasAvatar": True,
            "createdDate": "2025-01-15T10:30:00Z",
            "lastLogin": "2025-11-14T08:15:00Z",
        }
        profile = UserProfile(**data)
        assert profile.user_id == 123
        assert profile.first_name == "John"
        assert profile.is_active is True

    def test_accepts_snake_case_input(self):
        """Should still accept snake_case for backward compatibility."""
        data = {
            "user_id": 123,
            "email": "test@example.com",
            "first_name": "John",
            "last_name": "Doe",
            "role": "user",
            "is_active": True,
            "is_verified": True,
            "timezone": "America/New_York",
            "country": "US",
            "preferred_language": "en",
            "has_avatar": True,
            "created_date": datetime(2025, 1, 15, 10, 30),
            "last_login": datetime(2025, 11, 14, 8, 15),
        }
        profile = UserProfile(**data)
        assert profile.user_id == 123
        assert profile.first_name == "John"

    def test_serializes_to_camelcase(self):
        """Should serialize to camelCase for frontend."""
        profile = UserProfile(
            user_id=123,
            email="test@example.com",
            first_name="John",
            last_name="Doe",
            role="user",
            is_active=True,
            is_verified=True,
            timezone="America/New_York",
            country="US",
            preferred_language="en",
            has_avatar=True,
            created_date=datetime(2025, 1, 15, 10, 30),
            last_login=datetime(2025, 11, 14, 8, 15),
        )
        serialized = profile.model_dump(by_alias=True)

        # Check camelCase fields present
        assert "userId" in serialized
        assert "firstName" in serialized
        assert "isActive" in serialized
        assert "hasAvatar" in serialized
        assert "createdDate" in serialized

        # Check snake_case fields NOT present
        assert "user_id" not in serialized
        assert "first_name" not in serialized
```

### 2. Integration Tests

**File**: `tests/integration/api/v1/test_users_api.py`

```python
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestAdminUsersAPI:
    """Test Admin Users API with camelCase."""

    async def test_list_users_camelcase_response(
        self, client: AsyncClient, admin_token: str
    ):
        """List users should return camelCase fields."""
        response = await client.get(
            "/api/v1/admin/users",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        data = response.json()

        # Check response structure
        assert "items" in data
        assert "total" in data

        # Check first user has camelCase fields
        if data["items"]:
            user = data["items"][0]
            assert "id" in user
            assert "email" in user
            assert "isVerified" in user  # camelCase
            assert "podcastCount" in user  # camelCase
            assert "lastLoginAt" in user  # camelCase
            assert "createdAt" in user  # camelCase

            # Check snake_case NOT present
            assert "is_verified" not in user
            assert "podcast_count" not in user

    async def test_list_users_camelcase_params(
        self, client: AsyncClient, admin_token: str
    ):
        """List users should accept camelCase query parameters."""
        response = await client.get(
            "/api/v1/admin/users",
            params={"sortField": "createdAt", "sortOrder": "DESC"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200

    async def test_create_user_camelcase_request(
        self, client: AsyncClient, admin_token: str
    ):
        """Create user should accept camelCase request body."""
        response = await client.post(
            "/api/v1/admin/users",
            json={
                "email": "newuser@example.com",
                "name": "New User",
                "role": "user",
                "status": "active",
                "password": "SecurePassword123!",
            },
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 201
        data = response.json()

        # Check response has camelCase
        assert "isVerified" in data


@pytest.mark.asyncio
class TestUserProfileAPI:
    """Test User Profile API with camelCase."""

    async def test_get_profile_camelcase_response(
        self, client: AsyncClient, user_token: str
    ):
        """Get profile should return camelCase fields."""
        response = await client.get(
            "/api/v1/users/me/profile",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 200
        data = response.json()

        # Check camelCase fields
        assert "userId" in data
        assert "firstName" in data
        assert "lastName" in data
        assert "isActive" in data
        assert "hasAvatar" in data
        assert "createdDate" in data

    async def test_update_profile_camelcase_request(
        self, client: AsyncClient, user_token: str
    ):
        """Update profile should accept camelCase request body."""
        response = await client.patch(
            "/api/v1/users/me/profile",
            json={
                "firstName": "John",
                "lastName": "Updated",
                "preferredLanguage": "en-US",
            },
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["firstName"] == "John"
        assert data["lastName"] == "Updated"
```

### 3. Contract Testing

**Schemathesis**:
```bash
# Run contract tests
schemathesis run api-contracts/v1/users-api.yaml \
  --base-url http://localhost:8000 \
  --auth-type bearer \
  --auth $TOKEN \
  --checks all \
  --workers 4 \
  --hypothesis-max-examples 200

# Expected output:
# ====================================== Hypothesis Statistics =======================================
# 200 requests, 0 failures, 0 errors
```

---

## Rollback Plan

If issues occur after deployment:

### Option 1: Revert Pydantic Changes

```bash
# Revert to previous commit
git revert HEAD

# Redeploy
docker-compose up -d --build backend
```

### Option 2: Support Both snake_case and camelCase (Already Implemented)

With `populate_by_name=True`, both formats work:
```python
# Both work:
UserProfile(user_id=123, first_name="John")  # snake_case
UserProfile(userId=123, firstName="John")    # camelCase
```

No rollback needed - backward compatible.

---

## Success Metrics

### Deployment Checklist

- [ ] All Pydantic models updated with Field(alias="...")
- [ ] All models have ConfigDict(populate_by_name=True)
- [ ] Unit tests pass (100% for updated schemas)
- [ ] Integration tests pass (100% for user endpoints)
- [ ] Contract tests pass (Schemathesis 0 failures)
- [ ] Frontend field name mismatches fixed
- [ ] Frontend TypeScript types generated
- [ ] Manual testing completed
- [ ] Deployed to staging
- [ ] Smoke tested in staging
- [ ] Deployed to production

---

## Estimated Timeline

**Phase 1: Pydantic Updates** (3-4 hours)
- Update user_profile.py (1 hour)
- Update user_preference.py (1 hour)
- Create admin_user.py (30 minutes)
- Update admin/users.py (1 hour)

**Phase 2: Testing** (2-3 hours)
- Write unit tests (1 hour)
- Write integration tests (1 hour)
- Run contract tests (30 minutes)
- Manual testing (30 minutes)

**Phase 3: Deployment** (1 hour)
- Deploy to staging (15 minutes)
- Smoke test staging (30 minutes)
- Deploy to production (15 minutes)

**Total**: 6-8 hours (1 working day)

---

## Document Status

**Version**: 1.0
**Status**: ✅ COMPLETE
**Last Updated**: 2025-11-14
**Related Documents**:
- `api-contracts/v1/users-api.yaml` - OpenAPI contract (source of truth)
- `docs/reports/contract-extraction/users-frontend-mismatches.md` - Frontend mismatch report

**Next Steps**:
1. Implement Pydantic Field(alias="...") updates
2. Run tests
3. Deploy to staging
4. Fix frontend field name mismatches
5. Generate TypeScript types
