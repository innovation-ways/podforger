# AI Agent Prompt: Update Authentication API Pydantic Models

**Contract**: `api-contracts/v1/auth-api.yaml`
**Target File**: `backend/app/schemas/user.py`
**Task**: Add camelCase aliases to 6 Pydantic models
**Standard**: OpenAPI contract uses camelCase, Pydantic internal uses snake_case

---

## Objective

Update the Authentication API Pydantic models to support camelCase field names (as defined in the OpenAPI contract) while maintaining internal snake_case for database compatibility.

**Key Requirements**:
- ✅ Add `Field(alias="camelCase")` to all snake_case fields
- ✅ Add `model_config = ConfigDict(populate_by_name=True)` to all models
- ✅ Maintain backward compatibility (accepts both snake_case and camelCase)
- ✅ Preserve all existing validation logic
- ✅ Update model_config dictionary syntax to ConfigDict
- ✅ Maintain all existing imports and dependencies

---

## Import Requirements

Ensure these imports are present at the top of `backend/app/schemas/user.py`:

```python
from pydantic import BaseModel, Field, ConfigDict, field_validator, EmailStr
from typing import Optional
from datetime import datetime
```

---

## Models to Update

### 1. UserCreate (Registration Request)

**Location**: `backend/app/schemas/user.py` (class UserCreate)

**Changes Required**:
- Add `alias="firstName"` to `first_name` field
- Add `alias="lastName"` to `last_name` field
- Add `model_config = ConfigDict(populate_by_name=True)`

**Updated Code**:
```python
class UserCreate(BaseModel):
    """User registration schema."""

    email: EmailStr
    password: str = Field(..., min_length=12, max_length=128)
    first_name: Optional[str] = Field(None, max_length=100, alias="firstName")
    last_name: Optional[str] = Field(None, max_length=100, alias="lastName")

    model_config = ConfigDict(populate_by_name=True)

    # Keep all existing methods unchanged
    def create_update_dict(self):
        """Compatibility method for FastAPI-Users (Pydantic v1 compatibility)."""
        return self.model_dump(exclude_unset=True)

    def create_update_dict_superuser(self):
        """Compatibility method for FastAPI-Users superuser creation."""
        return self.model_dump(exclude_unset=True)

    # Keep all existing validators unchanged
    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        # ... existing validation logic (DO NOT MODIFY) ...
        pass
```

---

### 2. UserRead (User Response)

**Location**: `backend/app/schemas/user.py` (class UserRead)

**Changes Required**:
- Add aliases to 9 snake_case fields:
  - `first_name` → `firstName`
  - `last_name` → `lastName`
  - `is_active` → `isActive`
  - `is_verified` → `isVerified`
  - `is_superuser` → `isSuperuser`
  - `preferred_language` → `preferredLanguage`
  - `has_avatar` → `hasAvatar`
  - `created_date` → `createdDate`
  - `updated_date` → `updatedDate`
- Update `model_config` to use `ConfigDict` syntax

**Updated Code**:
```python
class UserRead(BaseModel):
    """User response schema."""

    user_id: int = Field(..., alias="id")  # ✅ Already correct - DO NOT CHANGE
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

---

### 3. UserUpdate (User Update Request)

**Location**: `backend/app/schemas/user.py` (class UserUpdate)

**Changes Required**:
- Add `alias="firstName"` to `first_name` field
- Add `alias="lastName"` to `last_name` field
- Add `alias="preferredLanguage"` to `preferred_language` field
- Add `model_config = ConfigDict(populate_by_name=True)`

**Updated Code**:
```python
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

    model_config = ConfigDict(populate_by_name=True)

    # Keep all existing validators unchanged
    @field_validator("country")
    @classmethod
    def validate_country_code(cls, v: Optional[str]) -> Optional[str]:
        # ... existing validation logic (DO NOT MODIFY) ...
        pass

    @field_validator("preferred_language")
    @classmethod
    def validate_language_code(cls, v: Optional[str]) -> Optional[str]:
        # ... existing validation logic (DO NOT MODIFY) ...
        pass

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: Optional[str]) -> Optional[str]:
        # ... existing validation logic (DO NOT MODIFY) ...
        pass
```

---

### 4. UserPreferencesRead (User Preferences Response)

**Location**: `backend/app/schemas/user.py` (class UserPreferencesRead)

**Changes Required**:
- Add aliases to 5 email preference fields:
  - `email_on_episode_complete` → `emailOnEpisodeComplete`
  - `email_on_episode_error` → `emailOnEpisodeError`
  - `email_on_podcast_invite` → `emailOnPodcastInvite`
  - `email_weekly_digest` → `emailWeeklyDigest`
  - `email_marketing` → `emailMarketing`
- Update `model_config` to use `ConfigDict` syntax

**Updated Code**:
```python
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

---

### 5. PasswordResetConfirm (Password Reset Request)

**Location**: `backend/app/schemas/user.py` (class PasswordResetConfirm)

**Changes Required**:
- Add `alias="newPassword"` to `new_password` field
- Add `model_config = ConfigDict(populate_by_name=True)`

**Updated Code**:
```python
class PasswordResetConfirm(BaseModel):
    """Password reset confirmation schema."""

    token: str
    new_password: str = Field(..., min_length=12, max_length=128, alias="newPassword")

    model_config = ConfigDict(populate_by_name=True)
```

---

### 6. LoginResponse (NEW - Create This Model)

**Location**: `backend/app/schemas/user.py` (add as new class)

**Purpose**: Document login response schema in OpenAPI contract (FastAPI-Users handles actual response)

**New Code to Add**:
```python
class LoginResponse(BaseModel):
    """Login response schema with JWT token.

    Note: FastAPI-Users library handles the actual login response.
    This model is primarily for OpenAPI documentation.
    """

    access_token: str = Field(..., alias="accessToken", description="JWT access token")
    token_type: str = Field(default="bearer", alias="tokenType", description="Token type (always 'bearer')")

    model_config = ConfigDict(populate_by_name=True)
```

---

## Testing Requirements

After making the changes, verify that:

### 1. Import Check
```bash
cd /home/user/podforger/backend
python -c "from app.schemas.user import UserCreate, UserRead, UserUpdate, UserPreferencesRead, PasswordResetConfirm, LoginResponse; print('All imports successful')"
```

### 2. CamelCase Acceptance Test
Create a simple test to verify camelCase works:
```python
# Quick validation
from app.schemas.user import UserCreate

# Test camelCase acceptance
user_data_camel = {
    "email": "test@example.com",
    "password": "SecureP@ssw0rd123!",
    "firstName": "John",  # camelCase
    "lastName": "Doe"     # camelCase
}
user = UserCreate(**user_data_camel)
assert user.first_name == "John"
assert user.last_name == "Doe"
print("✅ CamelCase acceptance works")

# Test snake_case still works (backward compatibility)
user_data_snake = {
    "email": "test@example.com",
    "password": "SecureP@ssw0rd123!",
    "first_name": "Jane",  # snake_case
    "last_name": "Smith"   # snake_case
}
user2 = UserCreate(**user_data_snake)
assert user2.first_name == "Jane"
assert user2.last_name == "Smith"
print("✅ Backward compatibility (snake_case) works")
```

### 3. Serialization Test
```python
from app.schemas.user import UserRead
from datetime import datetime

# Test camelCase serialization
user_read = UserRead(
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

serialized = user_read.model_dump(by_alias=True)

# Should have camelCase keys
assert "firstName" in serialized
assert "lastName" in serialized
assert "isActive" in serialized
assert "preferredLanguage" in serialized
assert "first_name" not in serialized  # snake_case should NOT appear
print("✅ CamelCase serialization works")
```

---

## Critical Rules

**DO NOT**:
- ❌ Remove or modify existing field validators
- ❌ Change field types or constraints
- ❌ Remove existing methods (create_update_dict, etc.)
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

| Model | Fields Updated | Aliases Added | New Config |
|-------|---------------|---------------|------------|
| UserCreate | 2 | firstName, lastName | ✅ |
| UserRead | 9 | firstName, lastName, isActive, isVerified, isSuperuser, preferredLanguage, hasAvatar, createdDate, updatedDate | ✅ |
| UserUpdate | 3 | firstName, lastName, preferredLanguage | ✅ |
| UserPreferencesRead | 5 | emailOnEpisodeComplete, emailOnEpisodeError, emailOnPodcastInvite, emailWeeklyDigest, emailMarketing | ✅ |
| PasswordResetConfirm | 1 | newPassword | ✅ |
| LoginResponse (NEW) | 2 | accessToken, tokenType | ✅ |
| **TOTAL** | **22 fields** | **20 aliases + 2 new** | **6 models** |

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
python -m pytest tests/unit/schemas/test_user_schemas.py -v
python -m pytest tests/integration/auth/ -v
```

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/auth-api.yaml`
- **Backend Update Spec**: `docs/reports/contract-extraction/auth-backend-updates.md`
- **Frontend Mismatches**: `docs/reports/contract-extraction/auth-frontend-mismatches.md`

---

**Agent Instructions**: Read this entire document, then update `backend/app/schemas/user.py` with the exact changes specified above. Preserve all existing code except where explicitly instructed to modify.
