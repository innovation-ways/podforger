# F071 Backend Implementation Prompt

**Feature**: NextAuth Authentication Cleanup - Remove Legacy FastAPI-Users
**Phase**: Backend Implementation (Phases 1-3, 5)
**Workflow**: Workflow A - Full Pipeline

---

## Your Role

You are an AI Backend Developer Agent implementing the backend component of the NextAuth authentication cleanup for PodForger (Feature F071).

## Your Task

Remove all legacy FastAPI-Users authentication code and implement pure NextAuth.js cookie-based authentication. This eliminates the dual authentication pathway that increases attack surface.

---

## MANDATORY: Read These Documents First

Before writing ANY code, read these documents completely:

1. **Design Document**: `docs/design/DD-F071-NextAuth-Cleanup.md`
2. **Current Auth Dependencies**: `backend/app/api/dependencies.py`
3. **Current User Routes**: `backend/app/api/routes/users.py`
4. **Current Permissions**: `backend/app/auth/permissions.py`
5. **Auth Module**: `backend/app/auth/__init__.py`
6. **NextAuth Validator**: `backend/app/core/nextauth.py`
7. **CLAUDE.md** for project conventions

---

## Implementation Requirements

### TDD Mandatory (RED-GREEN-REFACTOR)

For all code changes:
1. 🔴 **RED**: Write failing tests FIRST that verify the new behavior
2. 🟢 **GREEN**: Write minimal code to make tests pass
3. 🔵 **REFACTOR**: Clean up while keeping tests green

### Coverage Requirement

- Backend test coverage: **≥80%**
- All new code must have tests

---

## Phase 1: Migrate `users.py` Endpoints

### Step 1.1: Update Import Statement

**File**: `backend/app/api/routes/users.py`

```python
# REMOVE (Line 11):
from app.auth import fastapi_users, current_active_user

# ADD:
from app.api.dependencies import get_current_user
from fastapi import Request
```

### Step 1.2: Migrate All 13 Endpoints

Each endpoint must be updated to:
1. Add `request: Request` parameter
2. Replace `Depends(current_active_user)` with `Depends(get_current_user)`

**Endpoints to migrate** (line numbers for reference):

| Line | Endpoint | Current Signature |
|------|----------|-------------------|
| 28-31 | `GET /users/me` | `async def get_current_user_with_preferences(user: User = Depends(current_active_user), ...)` |
| 51-54 | `GET /users/me/profile` | Same pattern |
| 73-77 | `PATCH /users/me/profile` | Same pattern |
| 116-119 | `GET /users/me/preferences` | Same pattern |
| 144-148 | `PATCH /users/me/preferences` | Same pattern |
| 171-174 | `GET /users/me/activity` | Same pattern |
| 213-216 | `GET /users/me/schedules` | Same pattern |
| 320-324 | `POST /users/me/avatar` | Same pattern |
| 381-384 | `GET /users/me/avatar` | Same pattern |
| 410-413 | `GET /users/me/avatar/info` | Same pattern |
| 432-435 | `DELETE /users/me/avatar` | Same pattern |
| 466-470 | `POST /users/me/change-email` | Same pattern |

**Example transformation**:

```python
# BEFORE:
@router.get("/me", response_model=UserRead)
async def get_current_user_with_preferences(
    user: User = Depends(current_active_user),
    db: AsyncSession = Depends(get_db)
):

# AFTER:
@router.get("/me", response_model=UserRead)
async def get_current_user_with_preferences(
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
```

**Note**: The `request` parameter must come before `Depends()` parameters.

### Step 1.3: Remove FastAPI-Users Router

**Remove lines 588-590**:

```python
# DELETE THESE LINES:
router.include_router(
    fastapi_users.get_users_router(UserRead, UserUpdate),
)
```

### Step 1.4: Write Tests

Create/update test file: `backend/tests/unit/api/routes/test_users.py`

```python
"""Tests for users.py endpoints with NextAuth cookie authentication."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import Request
from fastapi.testclient import TestClient

class TestUserEndpointsWithCookieAuth:
    """Test user endpoints use cookie-based authentication."""

    @pytest.fixture
    def mock_request_with_cookie(self):
        """Create mock request with valid session cookie."""
        request = MagicMock(spec=Request)
        request.cookies = {"podforger-session": "valid_jwt_token"}
        return request

    async def test_get_me_requires_cookie(self, client, mock_request_with_cookie):
        """Test GET /users/me requires session cookie."""
        # Without cookie - should fail
        response = client.get("/api/v1/users/me")
        assert response.status_code == 401

    async def test_get_me_rejects_bearer_token(self, client):
        """Test GET /users/me rejects Bearer token authentication."""
        response = client.get(
            "/api/v1/users/me",
            headers={"Authorization": "Bearer valid_token"}
        )
        # Should fail - Bearer not accepted
        assert response.status_code == 401

    # Add tests for all 13 endpoints...
```

---

## Phase 2: Update `permissions.py`

### Step 2.1: Update Import

**File**: `backend/app/auth/permissions.py`

```python
# REMOVE (Line 8):
from app.auth import current_active_user

# ADD:
from fastapi import Request
```

### Step 2.2: Update `require_admin` Function

```python
# BEFORE (Lines 12-51):
async def require_admin(
    user: Annotated[User, Depends(current_active_user)],
    session: Annotated[AsyncSession, Depends(get_db)]
) -> User:
    # ...

# AFTER:
async def require_admin(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db)]
) -> User:
    """
    Require user to have admin role.

    Uses NextAuth.js cookie-based authentication.
    """
    from app.api.dependencies import get_current_user
    import structlog
    logger = structlog.get_logger()

    # Get user from NextAuth cookie
    user = await get_current_user(request, session)

    logger.info(
        "admin_check",
        user_id=user.id,
        user_role=user.role,
        is_superuser=user.is_superuser,
        email=user.email
    )

    rbac = RBACService(session)
    has_admin_role = await rbac.has_role(user.id, Role.SYSTEM_ADMIN)

    logger.info("admin_check_result", has_admin_role=has_admin_role)

    if not has_admin_role:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )

    return user
```

### Step 2.3: Update `require_podcast_access` Function

```python
# BEFORE (Lines 54-81):
async def require_podcast_access(
    podcast_id: int,
    user: Annotated[User, Depends(current_active_user)],
    session: Annotated[AsyncSession, Depends(get_db)]
) -> User:
    # ...

# AFTER:
async def require_podcast_access(
    podcast_id: int,
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db)]
) -> User:
    """
    Require user to have access to podcast.

    Uses NextAuth.js cookie-based authentication.
    """
    from app.api.dependencies import get_current_user

    user = await get_current_user(request, session)
    rbac = RBACService(session)

    if not await rbac.can_manage_podcast(user.id, podcast_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"You don't have permission to access podcast {podcast_id}"
        )

    return user
```

### Step 2.4: Update Tests

**File**: `backend/tests/unit/auth/test_permissions.py`

Update all mocks to use Request object instead of User dependency:

```python
class TestRequireAdmin:
    """Test require_admin() dependency function."""

    async def test_require_admin_with_cookie_auth(self):
        """Test require_admin uses cookie-based authentication."""
        mock_request = MagicMock(spec=Request)
        mock_request.cookies = {"podforger-session": "valid_token"}

        with patch("app.api.dependencies.get_current_user") as mock_get_user:
            mock_user = MagicMock()
            mock_user.id = 1
            mock_user.role = "admin"
            mock_user.is_superuser = True
            mock_get_user.return_value = mock_user

            # ... test logic
```

---

## Phase 3: Remove Bearer Token Fallback

### Step 3.1: Simplify `get_current_user`

**File**: `backend/app/api/dependencies.py`

Replace the hybrid `get_current_user` function (lines 118-224) with pure cookie authentication:

```python
async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Get current user from NextAuth.js session cookie.

    This dependency reads the JWT from the 'podforger-session' httpOnly cookie.
    Bearer token authentication is no longer supported (F071).

    Args:
        request: FastAPI request object (to access cookies)
        db: Database session

    Returns:
        User: Authenticated user object

    Raises:
        HTTPException: 401 if not authenticated or token invalid
        HTTPException: 403 if user is inactive
    """
    from app.core.nextauth import get_session_cookie, validate_session_cookie

    # Extract session cookie
    cookie = get_session_cookie(request)
    if not cookie:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated. No session cookie found."
        )

    # Validate token and get payload
    payload = validate_session_cookie(cookie)

    # Get user ID from token
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid session token: missing user identifier"
        )

    # Fetch user from database
    result = await db.execute(
        select(User).where(User.id == int(user_id))
    )
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )

    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive or disabled"
        )

    return user
```

### Step 3.2: Remove Duplicate Function

Remove `get_current_user_nextauth` (lines 24-86) since it's now redundant - the main `get_current_user` has the same logic.

### Step 3.3: Update `get_optional_current_user`

```python
async def get_optional_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> User | None:
    """
    Get current user if authenticated, None otherwise.

    Uses cookie-only authentication (F071).
    """
    try:
        return await get_current_user(request, db)
    except HTTPException:
        return None
```

### Step 3.4: Write Tests

Add test verifying Bearer tokens are rejected:

```python
async def test_bearer_token_rejected(self, client):
    """Test that Bearer token authentication is rejected."""
    response = client.get(
        "/api/v1/users/me",
        headers={"Authorization": "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."}
    )
    assert response.status_code == 401
    assert "session cookie" in response.json()["detail"].lower()
```

---

## Phase 5: Remove FastAPI-Users Code

### Step 5.1: Update `backend/app/auth/__init__.py`

```python
# BEFORE (full content):
"""Authentication and authorization module."""
from fastapi_users import FastAPIUsers
from app.models.user import User
from app.auth.backend import auth_backend
from app.auth.dependencies import get_user_manager

fastapi_users = FastAPIUsers[User, int](get_user_manager, [auth_backend])
current_active_user = fastapi_users.current_user(active=True)
current_verified_user = fastapi_users.current_user(active=True, verified=True)
current_superuser = fastapi_users.current_user(active=True, superuser=True)

__all__ = [
    "fastapi_users",
    "auth_backend",
    "current_active_user",
    "current_verified_user",
    "current_superuser"
]

# AFTER:
"""
Authentication module.

F071: All authentication now handled via NextAuth.js cookies.
- app.api.dependencies.get_current_user - Cookie-based auth dependency
- app.core.nextauth - JWT validation from session cookie

Legacy FastAPI-Users authentication has been removed.
"""

__all__ = []
```

### Step 5.2: Delete Files

Delete the following files (no longer needed):

- `backend/app/auth/backend.py` - FastAPI-Users JWT backend
- `backend/app/auth/dependencies.py` - FastAPI-Users user manager

**Note**: Check for any other imports of these files first!

### Step 5.3: Keep `/auth/jwt/login` Endpoint

The `/auth/jwt/login` endpoint in `backend/app/api/routes/auth.py` must be **kept** - it's used by NextAuth.js CredentialsProvider to validate email/password during signin.

Verify the endpoint exists and works:

```python
@router.post("/auth/jwt/login")
async def login_for_nextauth(
    credentials: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db)
):
    """
    Login endpoint for NextAuth.js CredentialsProvider.
    """
    # This endpoint validates credentials and returns user data
    # NextAuth uses this during signin, then creates its own session
```

### Step 5.4: Remove Unused Imports

Search the codebase for any remaining imports:

```bash
grep -r "from app.auth import" backend/app/
grep -r "current_active_user" backend/app/
grep -r "current_verified_user" backend/app/
grep -r "current_superuser" backend/app/
```

Remove or update any found imports.

---

## Success Criteria

### Security Verification

Run these commands to verify no Bearer token acceptance:

```bash
# This should return 401 (not authenticated)
curl -X GET http://localhost:8000/api/v1/users/me \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."

# This should return 200 with user data
curl -X GET http://localhost:8000/api/v1/users/me \
  -H "Cookie: podforger-session=<valid_cookie>"
```

### Test Requirements

- [ ] All unit tests pass
- [ ] All integration tests pass
- [ ] Coverage ≥80%
- [ ] `ruff check backend/` passes
- [ ] `mypy backend/` passes

### Verification Checklist

- [ ] `users.py`: All 13 endpoints migrated to `get_current_user`
- [ ] `users.py`: FastAPI-Users router removed
- [ ] `permissions.py`: `require_admin` uses `get_current_user`
- [ ] `permissions.py`: `require_podcast_access` uses `get_current_user`
- [ ] `dependencies.py`: Bearer token fallback removed
- [ ] `dependencies.py`: Only cookie authentication accepted
- [ ] `auth/__init__.py`: FastAPI-Users exports removed
- [ ] `auth/backend.py`: File deleted
- [ ] `auth/dependencies.py`: File deleted
- [ ] `/auth/jwt/login`: Still functional for NextAuth

---

## Output

When complete, generate an implementation report at:
`docs/reports/F071-backend-implementation-report.md`

Include:
- Files created/modified/deleted
- Test results with coverage
- Security verification results
- Any blockers or decisions made
- Remaining work for frontend agent

---

## Important Notes

1. **TDD is mandatory** - Write tests before code
2. **Keep `/auth/jwt/login`** - NextAuth needs this endpoint
3. **16 admin files will auto-fix** - When `require_admin` is updated
4. **Run tests frequently** - Don't batch up changes
5. **Document decisions** - Note any deviations from design

Begin by reading the design document, then proceed with TDD implementation starting with Phase 1.
