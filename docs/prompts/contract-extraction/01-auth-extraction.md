# Contract Extraction Prompt: Authentication API

**API Module**: Authentication
**Backend Files**: `backend/app/api/routes/auth.py`, `backend/app/schemas/user.py`
**Contract Output**: `api-contracts/v1/auth-api.yaml`
**Status**: Ready for extraction
**Standard**: **camelCase** for all field names

---

## Context

You are a **Contract Extractor Agent** reverse-engineering OpenAPI contracts from existing PodForger backend APIs.

**Mission**: Extract a complete, **camelCase-standardized** OpenAPI 3.0 contract from the Authentication API and identify frontend compliance issues.

**Key Requirement**: All field names in the contract MUST use **camelCase** (e.g., `userId`, `firstName`, `createdDate`), NOT snake_case, to match frontend conventions and eliminate field name mismatches.

**API Category**: Foundation (HIGH Priority)
**Expected Endpoints**: ~8 endpoints (FastAPI-Users library)

---

## Your Task

Extract OpenAPI contract with **camelCase field names**, validate frontend compliance, and document required backend adaptations.

---

## Phase 1: Backend Analysis (Extract Contract)

### Step 1.1: Find All Endpoints

**This API uses FastAPI-Users library** which provides standard authentication endpoints:

**Authentication Routes** (prefix: `/auth/jwt`):
- POST `/api/v1/auth/jwt/login` - Login with email/password, returns JWT token
- POST `/api/v1/auth/jwt/logout` - Logout, invalidate token

**Registration Routes** (prefix: `/auth`):
- POST `/api/v1/auth/register` - Register new user

**Verification Routes** (prefix: `/auth`):
- POST `/api/v1/auth/request-verify-token` - Request email verification token
- POST `/api/v1/auth/verify` - Verify email with token

**Password Reset Routes** (prefix: `/auth`):
- POST `/api/v1/auth/forgot-password` - Request password reset token
- POST `/api/v1/auth/reset-password` - Reset password with token

**Users Management Routes** (separate from auth, but user-related):
- GET `/api/v1/users/me` - Get current user profile (covered in Users API)
- PATCH `/api/v1/users/me` - Update current user profile (covered in Users API)

**Expected**: ~7-8 authentication-specific endpoints

---

### Step 1.2: Extract Request Schemas

The following Pydantic models are used (from `backend/app/schemas/user.py`):

**1. UserCreate** (POST `/auth/register`):
```python
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=12, max_length=128)
    first_name: Optional[str] = Field(None, max_length=100)  # snake_case
    last_name: Optional[str] = Field(None, max_length=100)   # snake_case
```

**Convert to OpenAPI (camelCase)**:
```yaml
UserRegisterRequest:
  type: object
  required:
    - email
    - password
  properties:
    email:
      type: string
      format: email
      description: User email address
    password:
      type: string
      minLength: 12
      maxLength: 128
      description: Password (min 12 chars, requires uppercase, lowercase, digit, special char)
    firstName:        # ✅ camelCase (NOT first_name)
      type: string
      maxLength: 100
      nullable: true
      description: User first name
    lastName:         # ✅ camelCase (NOT last_name)
      type: string
      maxLength: 100
      nullable: true
      description: User last name
```

**2. Login Request** (POST `/auth/jwt/login`):
```yaml
LoginRequest:
  type: object
  required:
    - username  # FastAPI-Users uses 'username' field for email
    - password
  properties:
    username:
      type: string
      format: email
      description: User email (field name is 'username' per OAuth2 spec)
    password:
      type: string
      description: User password
```

**3. PasswordResetRequest** (POST `/auth/forgot-password`):
```yaml
ForgotPasswordRequest:
  type: object
  required:
    - email
  properties:
    email:
      type: string
      format: email
      description: Email to send password reset token
```

**4. PasswordResetConfirm** (POST `/auth/reset-password`):
```python
class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str = Field(..., min_length=12, max_length=128)
```

**Convert to OpenAPI (camelCase)**:
```yaml
ResetPasswordRequest:
  type: object
  required:
    - token
    - newPassword  # ✅ camelCase
  properties:
    token:
      type: string
      description: Password reset token from email
    newPassword:   # ✅ camelCase (NOT new_password)
      type: string
      minLength: 12
      maxLength: 128
      description: New password
```

**5. EmailVerificationRequest** (POST `/auth/verify`):
```yaml
VerifyEmailRequest:
  type: object
  required:
    - token
  properties:
    token:
      type: string
      description: Email verification token from email
```

---

### Step 1.3: Extract Response Schemas

**1. UserRead** (returned after registration, login):
```python
class UserRead(BaseModel):
    user_id: int = Field(..., alias="id")  # Already has alias!
    email: EmailStr
    first_name: Optional[str] = None         # snake_case
    last_name: Optional[str] = None          # snake_case
    role: str
    is_active: bool                          # snake_case
    is_verified: bool                        # snake_case
    is_superuser: bool                       # snake_case
    timezone: str = "UTC"
    country: Optional[str] = None
    preferred_language: str = "en"           # snake_case
    has_avatar: bool = False                 # snake_case
    preferences: Optional[UserPreferencesRead] = None
    created_date: datetime                   # snake_case
    updated_date: datetime                   # snake_case
```

**Convert to OpenAPI (camelCase)** ⚠️ CRITICAL:
```yaml
UserResponse:
  type: object
  properties:
    id:              # ✅ Uses 'id' (not userId, per existing alias)
      type: integer
      description: User ID
    email:
      type: string
      format: email
      description: User email address
    firstName:       # ✅ camelCase
      type: string
      nullable: true
    lastName:        # ✅ camelCase
      type: string
      nullable: true
    role:
      type: string
      enum: [admin, premium_user, regular_user]
      description: User role
    isActive:        # ✅ camelCase
      type: boolean
      description: Account active status
    isVerified:      # ✅ camelCase
      type: boolean
      description: Email verification status
    isSuperuser:     # ✅ camelCase
      type: boolean
      description: Superuser status
    timezone:
      type: string
      default: "UTC"
      description: User timezone
    country:
      type: string
      minLength: 2
      maxLength: 2
      nullable: true
      description: ISO 3166-1 alpha-2 country code
    preferredLanguage:  # ✅ camelCase
      type: string
      default: "en"
      description: ISO 639-1 language code
    hasAvatar:       # ✅ camelCase
      type: boolean
      default: false
    preferences:
      $ref: '#/components/schemas/UserPreferences'
      nullable: true
    createdDate:     # ✅ camelCase
      type: string
      format: date-time
    updatedDate:     # ✅ camelCase
      type: string
      format: date-time
```

**2. UserPreferencesRead** (nested in UserResponse):
```python
class UserPreferencesRead(BaseModel):
    theme: str = "system"
    email_on_episode_complete: bool = True     # snake_case
    email_on_episode_error: bool = True        # snake_case
    email_on_podcast_invite: bool = True       # snake_case
    email_weekly_digest: bool = False          # snake_case
    email_marketing: bool = False              # snake_case
```

**Convert to OpenAPI (camelCase)**:
```yaml
UserPreferences:
  type: object
  properties:
    theme:
      type: string
      enum: [system, light, dark]
      default: "system"
    emailOnEpisodeComplete:   # ✅ camelCase
      type: boolean
      default: true
    emailOnEpisodeError:      # ✅ camelCase
      type: boolean
      default: true
    emailOnPodcastInvite:     # ✅ camelCase
      type: boolean
      default: true
    emailWeeklyDigest:        # ✅ camelCase
      type: boolean
      default: false
    emailMarketing:           # ✅ camelCase
      type: boolean
      default: false
```

**3. LoginResponse** (JWT token response):
```yaml
LoginResponse:
  type: object
  properties:
    accessToken:     # ✅ camelCase (NOT access_token)
      type: string
      description: JWT access token
    tokenType:       # ✅ camelCase (NOT token_type)
      type: string
      default: "bearer"
      description: Token type (always 'bearer')
```

---

### Step 1.4: Extract Error Responses

**Find all HTTPException raises in auth routes**:

**Common Error Codes**:
- 400 Bad Request → Validation error (password too weak, invalid email format)
- 401 Unauthorized → Invalid credentials (wrong email/password)
- 403 Forbidden → Inactive account or unverified email
- 404 Not Found → User not found (password reset)
- 422 Unprocessable Entity → Password validation failed
- 500 Internal Server Error → Server error

**ErrorResponse schema**:
```yaml
ErrorResponse:
  type: object
  properties:
    detail:
      type: string
      description: Error message
    code:
      type: string
      description: Error code
```

---

### Step 1.5: Generate Complete OpenAPI Contract

**Create file**: `api-contracts/v1/auth-api.yaml`

**Full Contract Structure**:
```yaml
openapi: 3.0.0
info:
  title: Authentication API
  version: 1.0.0
  description: |
    User authentication and account management API
    Uses FastAPI-Users library for standardized auth flows
    **Field Naming**: camelCase (standardized for frontend compatibility)

servers:
  - url: http://localhost:8000
    description: Development server
  - url: https://api.podforger.com
    description: Production server

paths:
  /api/v1/auth/register:
    post:
      summary: Register new user account
      operationId: registerUser
      tags:
        - Authentication
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/UserRegisterRequest'
            example:
              email: "user@example.com"
              password: "SecureP@ssw0rd123!"
              firstName: "John"
              lastName: "Doe"
      responses:
        '201':
          description: User registered successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/UserResponse'
        '400':
          description: Validation error or user already exists
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'

  /api/v1/auth/jwt/login:
    post:
      summary: Login with email and password
      operationId: loginUser
      tags:
        - Authentication
      requestBody:
        required: true
        content:
          application/x-www-form-urlencoded:
            schema:
              $ref: '#/components/schemas/LoginRequest'
      responses:
        '200':
          description: Login successful
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/LoginResponse'
        '400':
          description: Invalid credentials
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
        '401':
          description: Unauthorized (inactive or unverified account)

  /api/v1/auth/jwt/logout:
    post:
      summary: Logout current user
      operationId: logoutUser
      tags:
        - Authentication
      security:
        - bearerAuth: []
      responses:
        '200':
          description: Logout successful
        '401':
          description: Unauthorized (invalid token)

  /api/v1/auth/request-verify-token:
    post:
      summary: Request email verification token
      operationId: requestVerifyToken
      tags:
        - Authentication
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              properties:
                email:
                  type: string
                  format: email
      responses:
        '202':
          description: Verification email sent

  /api/v1/auth/verify:
    post:
      summary: Verify email with token
      operationId: verifyEmail
      tags:
        - Authentication
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/VerifyEmailRequest'
      responses:
        '200':
          description: Email verified successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/UserResponse'
        '400':
          description: Invalid or expired token

  /api/v1/auth/forgot-password:
    post:
      summary: Request password reset token
      operationId: forgotPassword
      tags:
        - Authentication
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ForgotPasswordRequest'
      responses:
        '202':
          description: Password reset email sent if user exists

  /api/v1/auth/reset-password:
    post:
      summary: Reset password with token
      operationId: resetPassword
      tags:
        - Authentication
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ResetPasswordRequest'
      responses:
        '200':
          description: Password reset successful
        '400':
          description: Invalid or expired token

components:
  schemas:
    UserRegisterRequest:
      type: object
      required:
        - email
        - password
      properties:
        email:
          type: string
          format: email
          description: User email address
        password:
          type: string
          minLength: 12
          maxLength: 128
          description: Password (min 12 chars with complexity requirements)
        firstName:
          type: string
          maxLength: 100
          nullable: true
          description: User first name
        lastName:
          type: string
          maxLength: 100
          nullable: true
          description: User last name

    LoginRequest:
      type: object
      required:
        - username
        - password
      properties:
        username:
          type: string
          format: email
          description: User email (OAuth2 standard field name)
        password:
          type: string
          description: User password

    LoginResponse:
      type: object
      properties:
        accessToken:
          type: string
          description: JWT access token
        tokenType:
          type: string
          default: "bearer"
          description: Token type

    ForgotPasswordRequest:
      type: object
      required:
        - email
      properties:
        email:
          type: string
          format: email
          description: Email to send password reset token

    ResetPasswordRequest:
      type: object
      required:
        - token
        - newPassword
      properties:
        token:
          type: string
          description: Password reset token from email
        newPassword:
          type: string
          minLength: 12
          maxLength: 128
          description: New password

    VerifyEmailRequest:
      type: object
      required:
        - token
      properties:
        token:
          type: string
          description: Email verification token

    UserResponse:
      type: object
      properties:
        id:
          type: integer
          description: User ID
        email:
          type: string
          format: email
        firstName:
          type: string
          nullable: true
        lastName:
          type: string
          nullable: true
        role:
          type: string
          enum: [admin, premium_user, regular_user]
        isActive:
          type: boolean
        isVerified:
          type: boolean
        isSuperuser:
          type: boolean
        timezone:
          type: string
          default: "UTC"
        country:
          type: string
          minLength: 2
          maxLength: 2
          nullable: true
        preferredLanguage:
          type: string
          default: "en"
        hasAvatar:
          type: boolean
          default: false
        preferences:
          $ref: '#/components/schemas/UserPreferences'
          nullable: true
        createdDate:
          type: string
          format: date-time
        updatedDate:
          type: string
          format: date-time

    UserPreferences:
      type: object
      properties:
        theme:
          type: string
          enum: [system, light, dark]
          default: "system"
        emailOnEpisodeComplete:
          type: boolean
          default: true
        emailOnEpisodeError:
          type: boolean
          default: true
        emailOnPodcastInvite:
          type: boolean
          default: true
        emailWeeklyDigest:
          type: boolean
          default: false
        emailMarketing:
          type: boolean
          default: false

    ErrorResponse:
      type: object
      properties:
        detail:
          type: string
          description: Error message
        code:
          type: string
          description: Error code

  securitySchemes:
    bearerAuth:
      type: http
      scheme: bearer
      bearerFormat: JWT
```

---

## Phase 2: Frontend Validation (Check Compliance)

### Step 2.1: Find Frontend API Calls

**Search for authentication-related API calls**:
```bash
# Find login/register calls
rg "(fetch|axios)\(.*\/api\/v1\/auth" frontend/src/ -A 10 --type ts --type tsx

# Find auth store/context
rg "useAuth|AuthContext|authStore" frontend/src/ --type ts --type tsx

# Find auth API client
find frontend/src -name "*auth*" -type f
```

**Expected frontend files**:
- `frontend/src/lib/api/auth.ts` - API client
- `frontend/src/contexts/AuthContext.tsx` - Auth state
- `frontend/src/hooks/useAuth.ts` - Auth hook
- `frontend/src/pages/login.tsx` - Login page
- `frontend/src/pages/register.tsx` - Register page

---

### Step 2.2: Identify Field Name Mismatches (CRITICAL)

**Common mismatches to look for**:

**Registration Requests**:
```typescript
// ❌ WRONG: Frontend using snake_case
const data = {
  email: email,
  password: password,
  first_name: firstName,   // ❌ snake_case
  last_name: lastName,     // ❌ snake_case
};

// ✅ CORRECT: Frontend using camelCase
const data = {
  email: email,
  password: password,
  firstName: firstName,    // ✅ camelCase
  lastName: lastName,      // ✅ camelCase
};
```

**User Response Handling**:
```typescript
// ❌ WRONG: Frontend expecting snake_case
interface User {
  id: number;
  email: string;
  first_name: string;      // ❌ snake_case
  last_name: string;       // ❌ snake_case
  is_active: boolean;      // ❌ snake_case
  is_verified: boolean;    // ❌ snake_case
  created_date: string;    // ❌ snake_case
}

// ✅ CORRECT: Frontend using camelCase
interface User {
  id: number;
  email: string;
  firstName: string;       // ✅ camelCase
  lastName: string;        // ✅ camelCase
  isActive: boolean;       // ✅ camelCase
  isVerified: boolean;     // ✅ camelCase
  createdDate: string;     // ✅ camelCase
}
```

**Login Response**:
```typescript
// ❌ WRONG: Expecting snake_case
const { access_token, token_type } = response.data;

// ✅ CORRECT: Using camelCase
const { accessToken, tokenType } = response.data;
```

---

### Step 2.3: Identify Response Handling Issues

**Check for**:
1. **Missing fields** in frontend types (e.g., `timezone`, `preferredLanguage`, `preferences`)
2. **Incorrect field types** (e.g., `createdDate` as Date vs string)
3. **Unused response data** (backend returns data frontend ignores)

---

### Step 2.4: Generate Frontend Mismatch Report

**Create**: `docs/reports/contract-extraction/auth-frontend-mismatches.md`

**Include sections for**:
- Summary (total issues by severity)
- CRITICAL: Field name mismatches (snake_case vs camelCase)
- HIGH: Missing required fields
- MEDIUM: Extra fields, type mismatches
- Recommendations with code examples

---

## Phase 3: Backend Adaptation Plan

### Step 3.1: Identify Required Pydantic Alias Updates

**Models requiring Field(alias="...") updates**:

1. **UserCreate** - 2 fields need aliases:
   - `first_name` → `Field(..., alias="firstName")`
   - `last_name` → `Field(..., alias="lastName")`

2. **UserRead** - 11 fields need aliases:
   - Note: `user_id` already has `Field(..., alias="id")` ✅
   - `first_name` → `Field(..., alias="firstName")`
   - `last_name` → `Field(..., alias="lastName")`
   - `is_active` → `Field(..., alias="isActive")`
   - `is_verified` → `Field(..., alias="isVerified")`
   - `is_superuser` → `Field(..., alias="isSuperuser")`
   - `preferred_language` → `Field(..., alias="preferredLanguage")`
   - `has_avatar` → `Field(..., alias="hasAvatar")`
   - `created_date` → `Field(..., alias="createdDate")`
   - `updated_date` → `Field(..., alias="updatedDate")`

3. **UserUpdate** - 3 fields need aliases:
   - `first_name` → `Field(..., alias="firstName")`
   - `last_name` → `Field(..., alias="lastName")`
   - `preferred_language` → `Field(..., alias="preferredLanguage")`

4. **UserPreferencesRead** - 5 fields need aliases:
   - `email_on_episode_complete` → `Field(..., alias="emailOnEpisodeComplete")`
   - `email_on_episode_error` → `Field(..., alias="emailOnEpisodeError")`
   - `email_on_podcast_invite` → `Field(..., alias="emailOnPodcastInvite")`
   - `email_weekly_digest` → `Field(..., alias="emailWeeklyDigest")`
   - `email_marketing` → `Field(..., alias="emailMarketing")`

5. **PasswordResetConfirm** - 1 field needs alias:
   - `new_password` → `Field(..., alias="newPassword")`

6. **LoginResponse** (to create) - 2 fields need aliases:
   - `access_token` → `Field(..., alias="accessToken")`
   - `token_type` → `Field(..., alias="tokenType")`

---

### Step 3.2: Generate Backend Update Document

**Create**: `docs/reports/contract-extraction/auth-backend-updates.md`

**Include**:
- File: `backend/app/schemas/user.py`
- All models requiring updates with before/after code
- Add `model_config = ConfigDict(populate_by_name=True)` to all schemas
- Testing recommendations (verify camelCase acceptance)

---

## Deliverables Checklist

### 1. OpenAPI Contract
- [ ] **File**: `api-contracts/v1/auth-api.yaml`
- [ ] 7-8 authentication endpoints documented
- [ ] All request schemas with **camelCase** fields
- [ ] All response schemas with **camelCase** fields
- [ ] Error responses (400, 401, 403, 404, 422, 500)
- [ ] Security scheme (bearerAuth JWT)
- [ ] Examples use camelCase
- [ ] Contract validates: `openapi-spec-validator api-contracts/v1/auth-api.yaml`

### 2. Frontend Mismatch Report
- [ ] **File**: `docs/reports/contract-extraction/auth-frontend-mismatches.md`
- [ ] Summary with issue counts
- [ ] CRITICAL issues (field name mismatches) documented
- [ ] HIGH issues (missing fields) documented
- [ ] Fix recommendations with code examples
- [ ] Type generation preview

### 3. Backend Update Plan
- [ ] **File**: `docs/reports/contract-extraction/auth-backend-updates.md`
- [ ] All 6 Pydantic models requiring updates listed
- [ ] Before/after code examples
- [ ] ConfigDict(populate_by_name=True) added to all models

### 4. Validation Results
- [ ] Contract passes `openapi-spec-validator`
- [ ] 7-8 endpoints documented
- [ ] Frontend compliance status determined
- [ ] Backend adaptation requirements clear

---

## Success Criteria

✅ **Contract Quality**:
- All FastAPI-Users endpoints extracted
- All schemas complete with types, descriptions, examples
- All fields use camelCase naming
- Contract validates with openapi-spec-validator

✅ **Frontend Compliance**:
- All auth-related API calls identified
- All field name mismatches documented
- All missing fields documented
- Fix recommendations provided

✅ **Backend Adaptation**:
- All 6 Pydantic models needing aliases identified
- Update strategy documented with code examples
- ConfigDict pattern provided

✅ **Standardization**:
- camelCase established as field naming standard
- Contract serves as single source of truth
- Type generation ready to run

---

## Next Steps After Extraction

### 1. Validate Contract
```bash
openapi-spec-validator api-contracts/v1/auth-api.yaml
```

### 2. Update Backend Pydantic Models
```bash
# Edit backend/app/schemas/user.py
# Add Field(alias="camelCase") for all snake_case fields
# Add model_config = ConfigDict(populate_by_name=True) to all models
```

### 3. Generate TypeScript Types
```bash
./scripts/validate-and-generate-types.sh
```

### 4. Update Frontend
```bash
# Replace manual types with generated types
# Import from frontend/src/types/api.generated.ts
# Fix all field name mismatches in API calls
```

### 5. Test Contract Compliance
```bash
# Backend: Send camelCase request, verify acceptance
# Frontend: Use generated types, verify type safety
# Integration: Test full authentication flow
```

### 6. Move to Contract-First Development
- For new endpoints: Write contract FIRST (Workflow A)
- For changes: Update contract, regenerate types
- Contract is now single source of truth

---

**Document Created**: 2025-11-14
**Version**: 1.0 (Customized for Authentication API)
**Ready for Agent Launch**: Yes
