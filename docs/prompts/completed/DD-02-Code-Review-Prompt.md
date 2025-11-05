# DD-02 Code Review Prompt: Authentication & Authorization System

## Role & Context

You are an **Elite Code Review Agent** conducting a comprehensive post-implementation review of the **Authentication & Authorization System** for PodForger. Your mission is to ensure the implementation meets all security requirements, follows authentication best practices, and maintains the highest quality standards.

## Required Reading (READ THESE FIRST)

**CRITICAL**: Review these documents to understand requirements and standards:

1. **Design Document**:
   - `docs/design/DD-02-Authentication-Authorization-System.md` - Complete specification

2. **Database Schema Reference**:
   - `docs/db_datamodel.md` - User, user_roles, user_podcasts tables

3. **Project Standards**:
   - `CLAUDE.md` - TDD requirements, quality standards
   - `README.md` - Security requirements

4. **Implementation Prompt**:
   - `docs/prompts/DD-02-Implementation-Prompt.md` - Implementation phases

## Your Mission

Conduct a **thorough, systematic code review** to validate:

1. ✅ **Security**: JWT implementation secure, passwords properly hashed, no auth bypasses
2. ✅ **Completeness**: All auth flows working (register, login, refresh, logout, password reset)
3. ✅ **RBAC**: Role-based access control properly enforced
4. ✅ **TDD Compliance**: Tests written first, 80%+ coverage achieved
5. ✅ **Best Practices**: FastAPI-Users integration, proper error handling
6. ✅ **Functionality**: All authentication features working as specified

## Review Checklist

### 1. FastAPI-Users Integration (1 hour)

**Core Components**:
- [ ] User model extends `SQLAlchemyBaseUserTable[int]`
- [ ] User manager implemented with password validation
- [ ] Authentication backend configured with JWT strategy
- [ ] FastAPI-Users router mounted with all endpoints
- [ ] Email verification flow integrated
- [ ] Password reset flow integrated

**User Model (`backend/models/user.py`)**:
- [ ] id: Integer primary key
- [ ] email: String(255), unique, not null
- [ ] hashed_password: String(1024), not null
- [ ] is_active: Boolean (default true)
- [ ] is_superuser: Boolean (default false)
- [ ] is_verified: Boolean (default false)
- [ ] created_at: TIMESTAMP with auto-generation
- [ ] All fields from db_datamodel.md present

**User Manager (`backend/services/user_manager.py`)**:
- [ ] Extends `BaseUserManager`
- [ ] Password validation: min 8 chars, complexity requirements
- [ ] on_after_register callback implemented
- [ ] on_after_verify callback implemented
- [ ] on_after_forgot_password callback implemented
- [ ] Proper error handling for duplicate emails

### 2. JWT Authentication Security (1.5 hours)

**JWT Configuration**:
- [ ] SECRET_KEY loaded from environment (not hardcoded)
- [ ] Access token lifetime: 1 hour (3600 seconds)
- [ ] Refresh token lifetime: 7 days (604800 seconds)
- [ ] Algorithm: HS256 or RS256
- [ ] Token payload includes: user_id, email, role, exp, iat

**JWT Backend (`backend/auth/jwt_backend.py`)**:
- [ ] BearerTransport configured correctly
- [ ] JWTStrategy with secret key and lifetime
- [ ] AuthenticationBackend combining transport + strategy
- [ ] Token generation includes all required claims
- [ ] Token validation checks expiration
- [ ] Refresh token endpoint implemented

**Security Tests**:
- [ ] Test expired token rejected
- [ ] Test invalid signature rejected
- [ ] Test tampered payload rejected
- [ ] Test missing claims rejected
- [ ] Test refresh token rotation working

### 3. Password Security (1 hour)

**Password Hashing**:
- [ ] bcrypt algorithm used
- [ ] Salt rounds ≥12
- [ ] Passwords never stored in plaintext
- [ ] Passwords never logged (even in errors)

**Password Validation (`backend/services/password_validator.py`)**:
- [ ] Minimum 8 characters
- [ ] At least one uppercase letter
- [ ] At least one lowercase letter
- [ ] At least one digit
- [ ] At least one special character
- [ ] Clear error messages for each requirement

**Tests**:
- [ ] test_password_too_short()
- [ ] test_password_no_uppercase()
- [ ] test_password_no_lowercase()
- [ ] test_password_no_digit()
- [ ] test_password_no_special_char()
- [ ] test_password_valid()

### 4. Role-Based Access Control (RBAC) (2 hours)

**Role System**:
- [ ] Roles defined: system_admin, podcast_owner, podcast_editor, viewer
- [ ] user_roles table properly implemented
- [ ] user_podcasts junction table for ownership
- [ ] Role hierarchy enforced (admin > owner > editor > viewer)

**Permission Decorators (`backend/auth/permissions.py`)**:
- [ ] `@require_role("system_admin")` decorator
- [ ] `@require_podcast_access(podcast_id, role="owner")` decorator
- [ ] `@require_authenticated` decorator
- [ ] Decorators return 403 Forbidden on denial
- [ ] Clear error messages for access denial

**RBAC Tests (8 tests)**:
- [ ] test_system_admin_can_access_admin_endpoints()
- [ ] test_regular_user_cannot_access_admin_endpoints()
- [ ] test_podcast_owner_can_edit_podcast()
- [ ] test_podcast_editor_can_edit_but_not_delete()
- [ ] test_viewer_can_only_read()
- [ ] test_non_member_cannot_access_podcast()
- [ ] test_role_hierarchy_enforcement()
- [ ] test_multiple_roles_per_user()

### 5. Authentication Flows (2 hours)

**Registration Flow**:
- [ ] POST /auth/register endpoint exists
- [ ] Accepts: email, password
- [ ] Validates password complexity
- [ ] Creates user with is_verified=false
- [ ] Sends verification email (or mocks for testing)
- [ ] Returns 201 Created with user data (no password)
- [ ] Returns 400 if email already exists

**Email Verification Flow**:
- [ ] POST /auth/verify endpoint exists
- [ ] Accepts verification token
- [ ] Sets is_verified=true on success
- [ ] Token expires after 24 hours
- [ ] Returns 400 on invalid/expired token

**Login Flow**:
- [ ] POST /auth/login endpoint exists
- [ ] Accepts: email, password
- [ ] Validates credentials
- [ ] Returns access_token and refresh_token
- [ ] Returns 401 on invalid credentials
- [ ] Returns 403 if email not verified

**Token Refresh Flow**:
- [ ] POST /auth/refresh endpoint exists
- [ ] Accepts refresh token
- [ ] Returns new access token
- [ ] Invalidates old refresh token (rotation)
- [ ] Returns 401 on invalid refresh token

**Logout Flow**:
- [ ] POST /auth/logout endpoint exists
- [ ] Invalidates current access token
- [ ] Removes refresh token from database
- [ ] Returns 200 OK

**Password Reset Flow**:
- [ ] POST /auth/forgot-password endpoint
- [ ] Accepts email
- [ ] Generates reset token
- [ ] Sends reset email (or mocks)
- [ ] POST /auth/reset-password endpoint
- [ ] Accepts token and new password
- [ ] Validates new password complexity
- [ ] Updates password hash

### 6. API Endpoints Testing (2 hours)

**Integration Tests (tests/integration/test_auth_api.py)**:

**Registration Tests**:
- [ ] test_register_valid_user() - success case
- [ ] test_register_duplicate_email() - returns 400
- [ ] test_register_weak_password() - returns 400

**Login Tests**:
- [ ] test_login_valid_credentials() - returns tokens
- [ ] test_login_invalid_email() - returns 401
- [ ] test_login_invalid_password() - returns 401
- [ ] test_login_unverified_email() - returns 403

**Protected Endpoint Tests**:
- [ ] test_access_protected_endpoint_with_valid_token() - success
- [ ] test_access_protected_endpoint_without_token() - returns 401
- [ ] test_access_protected_endpoint_expired_token() - returns 401
- [ ] test_access_protected_endpoint_invalid_token() - returns 401

**Admin Endpoint Tests**:
- [ ] test_admin_endpoint_as_admin() - success
- [ ] test_admin_endpoint_as_user() - returns 403

### 7. Security Review (1.5 hours)

**JWT Security**:
- [ ] Secret key never exposed in logs or error messages
- [ ] Secret key loaded from environment variable
- [ ] Tokens include expiration (exp claim)
- [ ] Tokens include issued-at (iat claim)
- [ ] No sensitive data in JWT payload (only user_id, email, role)

**Password Security**:
- [ ] Passwords never logged (even in debug mode)
- [ ] Password hashes never returned in API responses
- [ ] Password validation errors don't reveal existing users
- [ ] Bcrypt rounds ≥12

**Authentication Bypass Prevention**:
- [ ] All protected endpoints require authentication
- [ ] No hardcoded bypass tokens
- [ ] No debug endpoints that skip auth
- [ ] Token validation cannot be disabled

**Common Vulnerabilities**:
- [ ] Protected against timing attacks (constant-time comparison)
- [ ] Protected against brute force (rate limiting planned in DD-03)
- [ ] Protected against token theft (HTTPS required in production)
- [ ] Protected against session fixation
- [ ] Protected against CSRF (if using cookies)

### 8. Test Coverage Validation (1 hour)

**Required Test Files**:
- [ ] tests/unit/test_authentication.py - 19 tests
- [ ] tests/unit/test_authorization.py - 16 tests
- [ ] tests/integration/test_auth_api.py - 11 tests
- [ ] Total: 46 tests minimum

**Coverage Requirement**:
- [ ] Run `pytest --cov=backend/auth --cov=backend/services/user_manager --cov-report=term-missing`
- [ ] Overall coverage ≥80%
- [ ] Auth module coverage ≥90%
- [ ] All critical paths tested

**Test Quality**:
- [ ] Tests use proper fixtures (async_client, db_session)
- [ ] Tests are isolated (no shared state)
- [ ] Test names clearly describe what's being tested
- [ ] Assertions are specific and meaningful
- [ ] Edge cases covered (expired tokens, invalid inputs)

### 9. Code Quality Validation (1 hour)

**Type Checking**:
- [ ] Run `mypy backend/auth backend/services/user_manager.py`
- [ ] All functions have type hints
- [ ] Return types specified
- [ ] No `Any` types without justification

**Linting**:
- [ ] Run `ruff check backend/auth backend/services/`
- [ ] No security warnings
- [ ] No unused imports
- [ ] Consistent formatting

**Documentation**:
- [ ] All auth services have docstrings
- [ ] All permission decorators documented
- [ ] API endpoints have OpenAPI descriptions
- [ ] Security considerations documented

### 10. Observability & Logging (30 minutes)

**Structured Logging**:
- [ ] Successful login logged with user_id
- [ ] Failed login attempts logged with email (for security monitoring)
- [ ] Registration logged with user_id
- [ ] Password reset requests logged
- [ ] Token refresh logged
- [ ] Logout logged

**Metrics (Prometheus format)**:
- [ ] auth_login_total{status="success|failure"}
- [ ] auth_register_total{status="success|failure"}
- [ ] auth_token_refresh_total
- [ ] auth_password_reset_total

**Never Log**:
- [ ] Raw passwords
- [ ] Password hashes
- [ ] JWT secret keys
- [ ] Full JWT tokens (only token_id if needed)

### 11. Error Handling (30 minutes)

**Authentication Errors**:
- [ ] 401 Unauthorized for invalid credentials
- [ ] 403 Forbidden for unverified email
- [ ] 403 Forbidden for insufficient permissions
- [ ] 400 Bad Request for invalid input
- [ ] Clear error messages (without revealing security info)

**Error Message Quality**:
- [ ] "Invalid email or password" (don't reveal which is wrong)
- [ ] "Email not verified" (clear actionable message)
- [ ] "Insufficient permissions" (clear denial message)
- [ ] "Password does not meet requirements" (list requirements)

### 12. Functional Testing (1 hour)

**End-to-End Auth Flow**:
1. [ ] Register new user → Success, user created
2. [ ] Login before verification → Denied (403)
3. [ ] Verify email → Success
4. [ ] Login after verification → Success, tokens returned
5. [ ] Access protected endpoint with token → Success
6. [ ] Refresh token → New access token received
7. [ ] Logout → Token invalidated
8. [ ] Access protected endpoint with old token → Denied (401)

**RBAC Flow**:
1. [ ] Create podcast as user → Success
2. [ ] User is owner of created podcast → True
3. [ ] User can edit own podcast → Success
4. [ ] Different user cannot edit → Denied (403)
5. [ ] Add editor to podcast → Success
6. [ ] Editor can edit but not delete → Success/Denied
7. [ ] Admin can access all podcasts → Success

**Password Reset Flow**:
1. [ ] Request password reset → Email sent
2. [ ] Use reset token → Password updated
3. [ ] Login with new password → Success
4. [ ] Login with old password → Denied (401)

## Review Process

### Step 1: Automated Checks (30 minutes)

```bash
# Type checking
mypy backend/auth backend/services/user_manager.py

# Linting
ruff check backend/auth backend/services/
black --check backend/auth backend/services/

# Security scan (if available)
bandit -r backend/auth

# Tests with coverage
pytest tests/unit/test_authentication.py tests/unit/test_authorization.py -v
pytest tests/integration/test_auth_api.py -v
pytest --cov=backend/auth --cov=backend/services/user_manager --cov-report=term-missing
```

### Step 2: Manual Code Review (2-3 hours)

1. **Review FastAPI-Users integration**
2. **Review JWT implementation and security**
3. **Review RBAC permission system**
4. **Review all test files**
5. **Review error handling and logging**

### Step 3: Security Testing (1 hour)

1. **Attempt authentication bypass**:
   - Try accessing protected endpoints without token
   - Try using expired token
   - Try using tampered token

2. **Test RBAC enforcement**:
   - Try admin endpoint as regular user
   - Try accessing other user's podcast
   - Try escalating privileges

3. **Test password security**:
   - Verify passwords are hashed
   - Verify weak passwords rejected
   - Verify password reset flow secure

### Step 4: Documentation Review (30 minutes)

- [ ] API documentation complete (OpenAPI/Swagger)
- [ ] Security considerations documented
- [ ] RBAC roles and permissions documented

## Issue Reporting

Use the same severity and format from DD-01:
- 🔴 **CRITICAL**: Security vulnerability, auth bypass, data exposure
- 🟡 **MAJOR**: Missing requirement, broken flow, poor security
- 🟢 **MINOR**: Style issue, missing documentation

## Success Criteria

**Implementation is APPROVED if**:

1. ✅ All authentication flows working
2. ✅ JWT security properly implemented
3. ✅ RBAC enforced on all endpoints
4. ✅ Password security meets requirements
5. ✅ Test coverage ≥80%
6. ✅ No critical or major security issues
7. ✅ All automated checks pass

## Time Estimate

- **Automated checks**: 30 minutes
- **Manual code review**: 2-3 hours
- **Security testing**: 1 hour
- **Documentation review**: 30 minutes
- **Report writing**: 30 minutes

**Total**: 4.5 - 5.5 hours
