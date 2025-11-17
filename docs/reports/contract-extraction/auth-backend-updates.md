# Authentication API - Backend Pydantic Updates

**File**: `backend/app/schemas/user.py`
**Required Changes**: Add Field(alias="...") to 6 models
**Contract**: `api-contracts/v1/auth-api.yaml`
**Purpose**: Enable backend to accept camelCase from frontend while maintaining snake_case internally

---

## Overview

The OpenAPI contract (`api-contracts/v1/auth-api.yaml`) uses **camelCase** for all field names to match frontend conventions. The backend Pydantic models currently use **snake_case** internally.

**Solution**: Add `Field(alias="camelCase")` to all snake_case fields, allowing the backend to:
- ✅ Accept camelCase from frontend: `{ "userId": 123 }`
- ✅ Work internally with snake_case: `user_id`
- ✅ Return camelCase in responses: `{ "userId": 123 }`
- ✅ Maintain compatibility with existing database schema (snake_case columns)

---

## Models Requiring Updates

### 1. UserCreate (Registration Request)

**Current Implementation**:
```python
class UserCreate(BaseModel):
    """User registration schema."""

    email: EmailStr
    password: str = Field(..., min_length=12, max_length=128)
    first_name: Optional[str] = Field(None, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)

    def create_update_dict(self):
        """Compatibility method for FastAPI-Users (Pydantic v1 compatibility)."""
        return self.model_dump(exclude_unset=True)

    def create_update_dict_superuser(self):
        """Compatibility method for FastAPI-Users superuser creation."""
        return self.model_dump(exclude_unset=True)

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        # ... validation logic ...
```

**Required Update** (add aliases):
```python
from pydantic import Field, ConfigDict, field_validator, EmailStr
from typing import Optional

class UserCreate(BaseModel):
    """User registration schema."""

    email: EmailStr
    password: str = Field(..., min_length=12, max_length=128)
    first_name: Optional[str] = Field(None, max_length=100, alias="firstName")
    last_name: Optional[str] = Field(None, max_length=100, alias="lastName")

    # Add ConfigDict for alias support
    model_config = ConfigDict(populate_by_name=True)

    def create_update_dict(self):
        """Compatibility method for FastAPI-Users (Pydantic v1 compatibility)."""
        return self.model_dump(exclude_unset=True)

    def create_update_dict_superuser(self):
        """Compatibility method for FastAPI-Users superuser creation."""
        return self.model_dump(exclude_unset=True)

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        # ... validation logic (unchanged) ...
```

**Changes**:
- ✅ `first_name`: Added `alias="firstName"`
- ✅ `last_name`: Added `alias="lastName"`
- ✅ Added `model_config = ConfigDict(populate_by_name=True)`

**Example Usage** (accepts both snake_case and camelCase):
```python
# Frontend sends camelCase
request_data = {
    "email": "user@example.com",
    "password": "SecureP@ssw0rd123!",
    "firstName": "John",  # ✅ camelCase accepted
    "lastName": "Doe"     # ✅ camelCase accepted
}
user_create = UserCreate(**request_data)
# Internally: user_create.first_name == "John" (snake_case)
```

---

### 2. UserRead (User Response)

**Current Implementation**:
```python
class UserRead(BaseModel):
    """User response schema."""

    user_id: int = Field(..., alias="id")  # ✅ Already has alias
    email: EmailStr
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    role: str
    is_active: bool
    is_verified: bool
    is_superuser: bool

    # User details
    timezone: str = "UTC"
    country: Optional[str] = None
    preferred_language: str = "en"

    # Avatar info (computed fields, not direct database fields)
    has_avatar: bool = False

    # User preferences
    preferences: Optional[UserPreferencesRead] = None

    # Timestamps
    created_date: datetime
    updated_date: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}
```

**Required Update** (add aliases to all snake_case fields):
```python
from pydantic import Field, ConfigDict, EmailStr
from typing import Optional
from datetime import datetime

class UserRead(BaseModel):
    """User response schema."""

    user_id: int = Field(..., alias="id")  # ✅ Already correct
    email: EmailStr
    first_name: Optional[str] = Field(None, alias="firstName")
    last_name: Optional[str] = Field(None, alias="lastName")
    role: str
    is_active: bool = Field(..., alias="isActive")
    is_verified: bool = Field(..., alias="isVerified")
    is_superuser: bool = Field(..., alias="isSuperuser")

    # User details
    timezone: str = Field(default="UTC")
    country: Optional[str] = None
    preferred_language: str = Field(default="en", alias="preferredLanguage")

    # Avatar info (computed fields, not direct database fields)
    has_avatar: bool = Field(default=False, alias="hasAvatar")

    # User preferences
    preferences: Optional[UserPreferencesRead] = None

    # Timestamps
    created_date: datetime = Field(..., alias="createdDate")
    updated_date: datetime = Field(..., alias="updatedDate")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Changes**:
- ✅ `first_name`: Added `alias="firstName"`
- ✅ `last_name`: Added `alias="lastName"`
- ✅ `is_active`: Added `alias="isActive"`
- ✅ `is_verified`: Added `alias="isVerified"`
- ✅ `is_superuser`: Added `alias="isSuperuser"`
- ✅ `preferred_language`: Added `alias="preferredLanguage"`
- ✅ `has_avatar`: Added `alias="hasAvatar"`
- ✅ `created_date`: Added `alias="createdDate"`
- ✅ `updated_date`: Added `alias="updatedDate"`
- ✅ Updated `model_config` to use `ConfigDict`

**Example Response** (returns camelCase):
```json
{
  "id": 123,
  "email": "user@example.com",
  "firstName": "John",
  "lastName": "Doe",
  "role": "regular_user",
  "isActive": true,
  "isVerified": false,
  "isSuperuser": false,
  "timezone": "America/New_York",
  "country": "US",
  "preferredLanguage": "en",
  "hasAvatar": false,
  "preferences": null,
  "createdDate": "2025-10-25T14:30:00Z",
  "updatedDate": "2025-11-14T09:15:00Z"
}
```

---

### 3. UserUpdate (User Update Request)

**Current Implementation**:
```python
class UserUpdate(BaseModel):
    """User update schema."""

    password: Optional[str] = Field(None, min_length=12, max_length=128)
    email: Optional[EmailStr] = None
    first_name: Optional[str] = Field(None, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)

    # User details
    timezone: Optional[str] = Field(None, max_length=50)
    country: Optional[str] = Field(None, min_length=2, max_length=2)  # ISO 3166-1 alpha-2
    preferred_language: Optional[str] = Field(None, max_length=10)  # ISO 639-1

    @field_validator("country")
    @classmethod
    def validate_country_code(cls, v: Optional[str]) -> Optional[str]:
        # ... validation logic ...

    @field_validator("preferred_language")
    @classmethod
    def validate_language_code(cls, v: Optional[str]) -> Optional[str]:
        # ... validation logic ...

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: Optional[str]) -> Optional[str]:
        # ... validation logic ...
```

**Required Update** (add aliases):
```python
from pydantic import Field, ConfigDict, field_validator, EmailStr
from typing import Optional

class UserUpdate(BaseModel):
    """User update schema."""

    password: Optional[str] = Field(None, min_length=12, max_length=128)
    email: Optional[EmailStr] = None
    first_name: Optional[str] = Field(None, max_length=100, alias="firstName")
    last_name: Optional[str] = Field(None, max_length=100, alias="lastName")

    # User details
    timezone: Optional[str] = Field(None, max_length=50)
    country: Optional[str] = Field(None, min_length=2, max_length=2)  # ISO 3166-1 alpha-2
    preferred_language: Optional[str] = Field(None, max_length=10, alias="preferredLanguage")  # ISO 639-1

    # Add ConfigDict for alias support
    model_config = ConfigDict(populate_by_name=True)

    @field_validator("country")
    @classmethod
    def validate_country_code(cls, v: Optional[str]) -> Optional[str]:
        # ... validation logic (unchanged) ...

    @field_validator("preferred_language")
    @classmethod
    def validate_language_code(cls, v: Optional[str]) -> Optional[str]:
        # ... validation logic (unchanged) ...

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: Optional[str]) -> Optional[str]:
        # ... validation logic (unchanged) ...
```

**Changes**:
- ✅ `first_name`: Added `alias="firstName"`
- ✅ `last_name`: Added `alias="lastName"`
- ✅ `preferred_language`: Added `alias="preferredLanguage"`
- ✅ Added `model_config = ConfigDict(populate_by_name=True)`

**Example Usage**:
```python
# Frontend sends camelCase
update_data = {
    "firstName": "Jane",
    "lastName": "Smith",
    "preferredLanguage": "pt-BR"
}
user_update = UserUpdate(**update_data)
# Internally: user_update.first_name == "Jane"
```

---

### 4. UserPreferencesRead (User Preferences Response)

**Current Implementation**:
```python
class UserPreferencesRead(BaseModel):
    """User preferences response schema."""

    theme: str = "system"
    email_on_episode_complete: bool = True
    email_on_episode_error: bool = True
    email_on_podcast_invite: bool = True
    email_weekly_digest: bool = False
    email_marketing: bool = False

    model_config = {"from_attributes": True}
```

**Required Update** (add aliases):
```python
from pydantic import Field, ConfigDict

class UserPreferencesRead(BaseModel):
    """User preferences response schema."""

    theme: str = "system"
    email_on_episode_complete: bool = Field(True, alias="emailOnEpisodeComplete")
    email_on_episode_error: bool = Field(True, alias="emailOnEpisodeError")
    email_on_podcast_invite: bool = Field(True, alias="emailOnPodcastInvite")
    email_weekly_digest: bool = Field(False, alias="emailWeeklyDigest")
    email_marketing: bool = Field(False, alias="emailMarketing")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Changes**:
- ✅ `email_on_episode_complete`: Added `alias="emailOnEpisodeComplete"`
- ✅ `email_on_episode_error`: Added `alias="emailOnEpisodeError"`
- ✅ `email_on_podcast_invite`: Added `alias="emailOnPodcastInvite"`
- ✅ `email_weekly_digest`: Added `alias="emailWeeklyDigest"`
- ✅ `email_marketing`: Added `alias="emailMarketing"`
- ✅ Updated `model_config` to use `ConfigDict` with `populate_by_name=True`

**Example Response**:
```json
{
  "theme": "dark",
  "emailOnEpisodeComplete": true,
  "emailOnEpisodeError": true,
  "emailOnPodcastInvite": false,
  "emailWeeklyDigest": false,
  "emailMarketing": false
}
```

---

### 5. PasswordResetConfirm (Password Reset Request)

**Current Implementation**:
```python
class PasswordResetConfirm(BaseModel):
    """Password reset confirmation schema."""

    token: str
    new_password: str = Field(..., min_length=12, max_length=128)
```

**Required Update** (add alias):
```python
from pydantic import Field, ConfigDict

class PasswordResetConfirm(BaseModel):
    """Password reset confirmation schema."""

    token: str
    new_password: str = Field(..., min_length=12, max_length=128, alias="newPassword")

    model_config = ConfigDict(populate_by_name=True)
```

**Changes**:
- ✅ `new_password`: Added `alias="newPassword"`
- ✅ Added `model_config = ConfigDict(populate_by_name=True)`

**Example Usage**:
```python
# Frontend sends camelCase
reset_data = {
    "token": "a1b2c3d4e5f6",
    "newPassword": "NewSecureP@ssw0rd123!"
}
reset_confirm = PasswordResetConfirm(**reset_data)
# Internally: reset_confirm.new_password == "NewSecureP@ssw0rd123!"
```

---

### 6. LoginResponse (NEW - Create This Model)

**Problem**: FastAPI-Users library returns JWT login response but doesn't use a Pydantic model for the response schema. The response uses snake_case (`access_token`, `token_type`) which doesn't match our camelCase standard.

**Solution**: Create a new `LoginResponse` model to document the login response schema in the contract. However, since this is from the fastapi-users library, we may need to customize the response or document it as-is.

**Option 1: Create Response Model (Documentation Only)**

Add to `backend/app/schemas/user.py`:
```python
class LoginResponse(BaseModel):
    """Login response schema with JWT token."""

    access_token: str = Field(..., alias="accessToken")
    token_type: str = Field(default="bearer", alias="tokenType")

    model_config = ConfigDict(populate_by_name=True)
```

**Option 2: Custom Auth Backend (Advanced)**

To make FastAPI-Users return camelCase, you would need to customize the auth backend:

```python
# backend/app/auth.py
from fastapi_users.authentication import AuthenticationBackend, BearerTransport
from fastapi_users.authentication.strategy.db import DatabaseStrategy
from pydantic import BaseModel, Field, ConfigDict

class LoginResponseCamelCase(BaseModel):
    """Custom login response with camelCase."""
    access_token: str = Field(..., alias="accessToken")
    token_type: str = Field(default="bearer", alias="tokenType")

    model_config = ConfigDict(populate_by_name=True)

# Note: FastAPI-Users doesn't directly support custom response models
# This would require extending the JWTStrategy class
```

**Recommendation**: For now, **document the LoginResponse schema** in the OpenAPI contract as-is (using camelCase), and note that it's from the fastapi-users library. The contract serves as documentation even if the library doesn't perfectly follow it yet.

**Alternative**: The frontend can handle both formats temporarily:
```typescript
const { access_token, accessToken } = await loginResponse.json();
const token = accessToken || access_token;
```

---

## Summary of Changes

### Files to Update
- ✅ `backend/app/schemas/user.py` (1 file, 6 models)

### Field Aliases to Add

| Model | Field Name (snake_case) | Alias (camelCase) | Count |
|-------|------------------------|-------------------|-------|
| UserCreate | `first_name` | `firstName` | 2 |
|  | `last_name` | `lastName` |  |
| UserRead | `first_name` | `firstName` | 9 |
|  | `last_name` | `lastName` |  |
|  | `is_active` | `isActive` |  |
|  | `is_verified` | `isVerified` |  |
|  | `is_superuser` | `isSuperuser` |  |
|  | `preferred_language` | `preferredLanguage` |  |
|  | `has_avatar` | `hasAvatar` |  |
|  | `created_date` | `createdDate` |  |
|  | `updated_date` | `updatedDate` |  |
| UserUpdate | `first_name` | `firstName` | 3 |
|  | `last_name` | `lastName` |  |
|  | `preferred_language` | `preferredLanguage` |  |
| UserPreferencesRead | `email_on_episode_complete` | `emailOnEpisodeComplete` | 5 |
|  | `email_on_episode_error` | `emailOnEpisodeError` |  |
|  | `email_on_podcast_invite` | `emailOnPodcastInvite` |  |
|  | `email_weekly_digest` | `emailWeeklyDigest` |  |
|  | `email_marketing` | `emailMarketing` |  |
| PasswordResetConfirm | `new_password` | `newPassword` | 1 |
| **Total** |  |  | **20 aliases** |

---

## Implementation Steps

### Step 1: Update UserCreate

```bash
# Edit backend/app/schemas/user.py
# Find class UserCreate
# Add aliases to first_name, last_name
# Add model_config = ConfigDict(populate_by_name=True)
```

### Step 2: Update UserRead

```bash
# Edit backend/app/schemas/user.py
# Find class UserRead
# Add aliases to 9 fields (first_name, last_name, is_active, etc.)
# Update model_config to use ConfigDict
```

### Step 3: Update UserUpdate

```bash
# Edit backend/app/schemas/user.py
# Find class UserUpdate
# Add aliases to first_name, last_name, preferred_language
# Add model_config = ConfigDict(populate_by_name=True)
```

### Step 4: Update UserPreferencesRead

```bash
# Edit backend/app/schemas/user.py
# Find class UserPreferencesRead
# Add aliases to 5 email preference fields
# Update model_config to use ConfigDict with populate_by_name=True
```

### Step 5: Update PasswordResetConfirm

```bash
# Edit backend/app/schemas/user.py
# Find class PasswordResetConfirm
# Add alias to new_password
# Add model_config = ConfigDict(populate_by_name=True)
```

### Step 6: (Optional) Create LoginResponse

```bash
# Edit backend/app/schemas/user.py
# Add new class LoginResponse with aliases
# Note: This is for documentation purposes; FastAPI-Users handles actual response
```

---

## Testing

### Unit Tests

Create tests to verify alias functionality:

```python
# backend/tests/unit/schemas/test_user_schemas.py

import pytest
from app.schemas.user import UserCreate, UserRead, UserUpdate, UserPreferencesRead

def test_user_create_accepts_camelCase():
    """Test UserCreate accepts camelCase field names"""
    data = {
        "email": "test@example.com",
        "password": "SecureP@ssw0rd123!",
        "firstName": "John",  # camelCase
        "lastName": "Doe"     # camelCase
    }
    user = UserCreate(**data)
    assert user.first_name == "John"  # Internally snake_case
    assert user.last_name == "Doe"

def test_user_create_accepts_snake_case():
    """Test UserCreate still accepts snake_case (backward compatibility)"""
    data = {
        "email": "test@example.com",
        "password": "SecureP@ssw0rd123!",
        "first_name": "John",  # snake_case
        "last_name": "Doe"
    }
    user = UserCreate(**data)
    assert user.first_name == "John"
    assert user.last_name == "Doe"

def test_user_read_serializes_to_camelCase():
    """Test UserRead serializes to camelCase"""
    from datetime import datetime

    user = UserRead(
        user_id=1,
        email="test@example.com",
        first_name="John",
        last_name="Doe",
        role="regular_user",
        is_active=True,
        is_verified=False,
        is_superuser=False,
        timezone="UTC",
        country="US",
        preferred_language="en",
        has_avatar=False,
        preferences=None,
        created_date=datetime.now(),
        updated_date=datetime.now()
    )

    serialized = user.model_dump(by_alias=True)

    # Should use camelCase in output
    assert "firstName" in serialized
    assert "lastName" in serialized
    assert "isActive" in serialized
    assert "isVerified" in serialized
    assert "preferredLanguage" in serialized
    assert "hasAvatar" in serialized
    assert "createdDate" in serialized
    assert "updatedDate" in serialized

    # Should NOT have snake_case in output when by_alias=True
    assert "first_name" not in serialized
    assert "last_name" not in serialized

def test_user_preferences_serializes_to_camelCase():
    """Test UserPreferencesRead serializes to camelCase"""
    prefs = UserPreferencesRead(
        theme="dark",
        email_on_episode_complete=True,
        email_on_episode_error=False,
        email_on_podcast_invite=True,
        email_weekly_digest=False,
        email_marketing=False
    )

    serialized = prefs.model_dump(by_alias=True)

    assert "emailOnEpisodeComplete" in serialized
    assert "emailOnEpisodeError" in serialized
    assert "emailOnPodcastInvite" in serialized
    assert "emailWeeklyDigest" in serialized
    assert "emailMarketing" in serialized
```

---

### Integration Tests

Test full API endpoints:

```python
# backend/tests/integration/auth/test_auth_api.py

import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_register_with_camelCase(async_client: AsyncClient):
    """Test registration endpoint accepts camelCase"""
    response = await async_client.post("/auth/register", json={
        "email": "newuser@example.com",
        "password": "SecureP@ssw0rd123!",
        "firstName": "Jane",  # camelCase
        "lastName": "Smith"   # camelCase
    })

    assert response.status_code == 201
    data = response.json()

    # Response should use camelCase
    assert data["firstName"] == "Jane"
    assert data["lastName"] == "Smith"
    assert "first_name" not in data  # No snake_case in response

@pytest.mark.asyncio
async def test_get_user_returns_camelCase(async_client: AsyncClient, auth_token: str):
    """Test GET /users/me returns camelCase"""
    response = await async_client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {auth_token}"}
    )

    assert response.status_code == 200
    user = response.json()

    # Verify camelCase fields present
    assert "id" in user
    assert "firstName" in user
    assert "lastName" in user
    assert "isActive" in user
    assert "isVerified" in user
    assert "preferredLanguage" in user
    assert "hasAvatar" in user
    assert "createdDate" in user
    assert "updatedDate" in user

    # Verify snake_case fields NOT present
    assert "first_name" not in user
    assert "last_name" not in user

@pytest.mark.asyncio
async def test_update_user_with_camelCase(async_client: AsyncClient, auth_token: str):
    """Test PATCH /users/me accepts camelCase"""
    response = await async_client.patch(
        "/api/v1/users/me",
        json={
            "firstName": "UpdatedFirst",
            "lastName": "UpdatedLast",
            "preferredLanguage": "pt-BR"
        },
        headers={"Authorization": f"Bearer {auth_token}"}
    )

    assert response.status_code == 200
    user = response.json()

    assert user["firstName"] == "UpdatedFirst"
    assert user["lastName"] == "UpdatedLast"
    assert user["preferredLanguage"] == "pt-BR"
```

---

## Rollback Plan

If issues arise after deployment, the changes can be rolled back:

### Option 1: Revert Commit
```bash
git revert <commit-hash>
git push
```

### Option 2: Remove Aliases Temporarily
```python
# Temporarily remove alias parameters from Field()
# Keep model_config for other purposes
first_name: Optional[str] = Field(None, max_length=100)  # No alias
```

**Note**: The `populate_by_name=True` config ensures backward compatibility - both snake_case and camelCase will work during the transition period.

---

## Benefits

✅ **Contract Compliance**: Backend matches OpenAPI contract (camelCase)
✅ **Frontend Compatibility**: Frontend can send/receive camelCase
✅ **Backward Compatible**: Still accepts snake_case during transition via `populate_by_name=True`
✅ **Database Schema Unchanged**: Internal snake_case preserved
✅ **Type Generation Works**: Generated TypeScript types match API responses
✅ **No Breaking Changes**: Dual support (snake_case + camelCase) during migration

---

## Next Steps

1. **Review Changes**: Review all 6 model updates in this document
2. **Apply Updates**: Update `backend/app/schemas/user.py` with aliases
3. **Run Tests**: Execute unit and integration tests
4. **Validate API**: Test with Postman/curl sending camelCase requests
5. **Deploy to Staging**: Test with frontend integration
6. **Monitor**: Check logs for any field name issues
7. **Deploy to Production**: After successful staging tests

---

**Document Status**: COMPLETE
**Ready For**: Implementation
**Estimated Time**: 30-45 minutes
**Risk Level**: LOW (backward compatible with populate_by_name=True)
