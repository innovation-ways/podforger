# DD-02 Implementation Prompt: Authentication & Authorization System

## Context

You are an AI developer tasked with implementing the **Authentication & Authorization System** for PodForger. This system provides secure user authentication with JWT tokens and Role-Based Access Control (RBAC) for managing access to podcasts, episodes, and admin features.

## Required Reading (READ THESE FIRST)

**CRITICAL**: Read these documents in order before starting implementation:

1. **Project Instructions**:
   - `CLAUDE.md` - TDD requirements, quality standards, development workflow

2. **Database Schema Reference**:
   - `docs/db_datamodel.md` - User and role models (users, user_roles, podcast_users tables)

3. **Design Document**:
   - `docs/design/DD-02-Authentication-Authorization.md` - Complete implementation specification (913 lines)

4. **Related Design**:
   - `docs/design/DD-01-Project-Setup-Database-Foundation.md` - Foundation models and structure

## Your Task

Implement the complete authentication and authorization system including:

1. **FastAPI-Users Integration** (user management, registration, login)
2. **JWT Authentication** (access + refresh tokens with 1-hour expiration)
3. **Role-Based Access Control** (system_admin, podcast_owner, podcast_editor, viewer)
4. **Password Security** (bcrypt hashing, complexity validation)
5. **Podcast Ownership** (user-podcast association and permissions)
6. **Comprehensive Test Suite** (80%+ coverage required)

## Implementation Order (FOLLOW THIS SEQUENCE)

### Phase 1: Dependencies Setup (1 hour)
1. Add dependencies to `pyproject.toml`:
   ```toml
   fastapi-users = "^12.1.0"
   fastapi-users-db-sqlalchemy = "^6.0.0"
   python-jose = { extras = ["cryptography"], version = "^3.3.0" }
   passlib = { extras = ["bcrypt"], version = "^1.7.4" }
   ```
2. Run `poetry install` or `pip install -e .`

### Phase 2: TDD - Write Tests FIRST (4 hours)
**CRITICAL**: Write ALL tests before implementation (TDD requirement)

1. Read DD-02 Section 4 for complete test specifications
2. Write authentication tests in `tests/unit/test_authentication.py`:
   - User registration tests (5 tests)
   - Login tests (4 tests)
   - JWT token tests (6 tests)
   - Password validation tests (4 tests)

3. Write authorization tests in `tests/unit/test_authorization.py`:
   - RBAC permission tests (8 tests)
   - Podcast ownership tests (5 tests)
   - Role hierarchy tests (3 tests)

4. Write integration tests in `tests/integration/test_auth_api.py`:
   - Registration endpoint tests (3 tests)
   - Login endpoint tests (4 tests)
   - Protected endpoint tests (4 tests)

**All tests should FAIL at this point** - this is expected and correct!

### Phase 3: User Models Extension (2 hours)

1. **Extend User Model** (`backend/models/user.py`):
   ```python
   from fastapi_users_db_sqlalchemy import SQLAlchemyBaseUserTable
   from sqlalchemy import Column, Integer, String, Boolean, TIMESTAMP, func

   class User(SQLAlchemyBaseUserTable[int], Base):
       __tablename__ = "users"

       id = Column(Integer, primary_key=True)
       email = Column(String(255), unique=True, nullable=False)
       hashed_password = Column(String(1024), nullable=False)
       is_active = Column(Boolean, default=True, nullable=False)
       is_superuser = Column(Boolean, default=False, nullable=False)
       is_verified = Column(Boolean, default=False, nullable=False)
       created_at = Column(TIMESTAMP, server_default=func.current_timestamp())
       # All other fields from db_datamodel.md
   ```

2. **Create UserRole Model** (`backend/models/user_role.py`):
   - Enum for roles: system_admin, podcast_owner, podcast_editor, viewer
   - user_id foreign key
   - role CHECK constraint

3. **Create PodcastUser Model** (`backend/models/podcast_user.py`):
   - Junction table for user-podcast association
   - Composite primary key (user_id, podcast_id)
   - CASCADE delete on both foreign keys

**Validation**: Some model tests should start passing

### Phase 4: Password Security (2 hours)

1. **Implement PasswordValidator** (`backend/auth/password_validator.py`):
   ```python
   import re
   from typing import Optional

   class PasswordValidator:
       MIN_LENGTH = 12
       REQUIRED_PATTERNS = [
           (r'[A-Z]', "uppercase letter"),
           (r'[a-z]', "lowercase letter"),
           (r'[0-9]', "digit"),
           (r'[!@#$%^&*(),.?":{}|<>]', "special character")
       ]

       def validate(self, password: str) -> tuple[bool, Optional[str]]:
           # Implementation from DD-02 Section 5.3
   ```

2. **Implement Password Hashing** (`backend/auth/password.py`):
   ```python
   from passlib.context import CryptContext

   pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

   def hash_password(password: str) -> str:
       return pwd_context.hash(password)

   def verify_password(plain: str, hashed: str) -> bool:
       return pwd_context.verify(plain, hashed)
   ```

**Validation**: Password validation tests should pass

### Phase 5: JWT Token Management (3 hours)

1. **Implement JWTManager** (`backend/auth/jwt_manager.py`):
   ```python
   from datetime import datetime, timedelta
   from jose import JWTError, jwt
   from backend.config import settings

   class JWTManager:
       ALGORITHM = "HS256"
       ACCESS_TOKEN_EXPIRE_MINUTES = 60
       REFRESH_TOKEN_EXPIRE_DAYS = 30

       def create_access_token(self, user_id: int) -> str:
           # Implementation from DD-02 Section 5.4

       def create_refresh_token(self, user_id: int) -> str:
           # Implementation from DD-02 Section 5.4

       def verify_token(self, token: str) -> dict:
           # Implementation from DD-02 Section 5.4
   ```

2. **Add to Config** (`backend/config.py`):
   ```python
   class Settings(BaseSettings):
       # Existing settings...
       jwt_secret_key: str = Field(..., env="JWT_SECRET_KEY")
       jwt_algorithm: str = "HS256"
   ```

**Validation**: JWT token tests should pass

### Phase 6: FastAPI-Users Integration (4 hours)

1. **Create User Manager** (`backend/auth/user_manager.py`):
   ```python
   from fastapi_users import BaseUserManager, IntegerIDMixin

   class UserManager(IntegerIDMixin, BaseUserManager[User, int]):
       reset_password_token_secret = settings.jwt_secret_key
       verification_token_secret = settings.jwt_secret_key

       async def on_after_register(self, user: User, request: Optional[Request] = None):
           # Log registration

       async def on_after_login(self, user: User, request: Optional[Request] = None):
           # Log login
   ```

2. **Create Auth Backend** (`backend/auth/backend.py`):
   ```python
   from fastapi_users.authentication import AuthenticationBackend, BearerTransport, JWTStrategy

   bearer_transport = BearerTransport(tokenUrl="auth/jwt/login")

   def get_jwt_strategy() -> JWTStrategy:
       return JWTStrategy(
           secret=settings.jwt_secret_key,
           lifetime_seconds=3600
       )

   auth_backend = AuthenticationBackend(
       name="jwt",
       transport=bearer_transport,
       get_strategy=get_jwt_strategy
   )
   ```

3. **Create FastAPI Users Instance** (`backend/auth/__init__.py`):
   ```python
   from fastapi_users import FastAPIUsers

   fastapi_users = FastAPIUsers[User, int](
       get_user_manager,
       [auth_backend]
   )

   current_active_user = fastapi_users.current_user(active=True)
   current_superuser = fastapi_users.current_user(active=True, superuser=True)
   ```

**Validation**: Authentication tests should pass

### Phase 7: RBAC Implementation (3 hours)

1. **Implement RBACService** (`backend/services/rbac_service.py`):
   ```python
   from enum import Enum
   from sqlalchemy import select
   from backend.models import UserRole, PodcastUser

   class Role(str, Enum):
       SYSTEM_ADMIN = "system_admin"
       PODCAST_OWNER = "podcast_owner"
       PODCAST_EDITOR = "podcast_editor"
       VIEWER = "viewer"

   class RBACService:
       def __init__(self, session: AsyncSession):
           self.session = session

       async def has_role(self, user_id: int, role: Role) -> bool:
           # Implementation from DD-02 Section 5.6

       async def can_manage_podcast(self, user_id: int, podcast_id: int) -> bool:
           # Check if user is owner or editor

       async def assign_role(self, user_id: int, role: Role, podcast_id: Optional[int] = None):
           # Implementation from DD-02 Section 5.6
   ```

2. **Create Permission Dependencies** (`backend/auth/dependencies.py`):
   ```python
   from fastapi import Depends, HTTPException, status

   async def require_system_admin(
       user: User = Depends(current_active_user),
       session: AsyncSession = Depends(get_async_session)
   ):
       rbac = RBACService(session)
       if not await rbac.has_role(user.id, Role.SYSTEM_ADMIN):
           raise HTTPException(status_code=403, detail="Admin access required")
       return user

   async def require_podcast_access(
       podcast_id: int,
       user: User = Depends(current_active_user),
       session: AsyncSession = Depends(get_async_session)
   ):
       rbac = RBACService(session)
       if not await rbac.can_manage_podcast(user.id, podcast_id):
           raise HTTPException(status_code=403, detail="No access to this podcast")
       return user
   ```

**Validation**: RBAC tests should pass

### Phase 8: API Routes (3 hours)

1. **Create Auth Router** (`backend/api/routes/auth.py`):
   ```python
   from fastapi import APIRouter, Depends
   from backend.auth import fastapi_users, auth_backend
   from backend.auth.schemas import UserRead, UserCreate

   router = APIRouter(prefix="/auth", tags=["auth"])

   # Include FastAPI-Users routes
   router.include_router(
       fastapi_users.get_auth_router(auth_backend),
       prefix="/jwt"
   )

   router.include_router(
       fastapi_users.get_register_router(UserRead, UserCreate),
   )

   router.include_router(
       fastapi_users.get_reset_password_router(),
   )
   ```

2. **Create User Schemas** (`backend/auth/schemas.py`):
   ```python
   from fastapi_users import schemas

   class UserRead(schemas.BaseUser[int]):
       email: str
       is_active: bool
       is_superuser: bool
       is_verified: bool

   class UserCreate(schemas.BaseUserCreate):
       email: EmailStr
       password: str

   class UserUpdate(schemas.BaseUserUpdate):
       password: Optional[str] = None
       email: Optional[EmailStr] = None
   ```

3. **Add to Main App** (`backend/main.py`):
   ```python
   from backend.api.routes import auth

   app.include_router(auth.router)
   ```

**Validation**: API integration tests should pass

### Phase 9: Testing & Security (4 hours)

1. **Run Full Test Suite**:
   ```bash
   pytest tests/ -v --cov=backend.auth --cov-report=term-missing
   ```

2. **Security Testing**:
   - Test password hashing (bcrypt)
   - Test JWT signature verification
   - Test token expiration
   - Test unauthorized access attempts
   - Test SQL injection in login

3. **Load Testing**:
   ```python
   # Test concurrent login attempts
   # Test token verification performance
   # Test RBAC checks with many roles
   ```

4. **Verify 80%+ Coverage**:
   ```bash
   pytest tests/ --cov=backend.auth --cov-report=html
   # Open htmlcov/index.html to review coverage
   ```

### Phase 10: Observability (2 hours)

1. **Add Metrics** (`backend/auth/metrics.py`):
   ```python
   from prometheus_client import Counter, Histogram

   auth_login_counter = Counter(
       "auth_login_attempts_total",
       "Total login attempts",
       ["status"]  # success, failed
   )

   auth_token_verification_histogram = Histogram(
       "auth_token_verification_duration_seconds",
       "Token verification duration"
   )
   ```

2. **Add Structured Logging**:
   ```python
   import structlog

   logger = structlog.get_logger(__name__)

   logger.info(
       "user_login_success",
       user_id=user.id,
       email=user.email
   )

   logger.warning(
       "user_login_failed",
       email=email,
       reason="invalid_password"
   )
   ```

## Key Implementation Guidelines

### Security Requirements (CRITICAL)

1. **Password Security**:
   - Minimum 12 characters
   - Must include: uppercase, lowercase, digit, special character
   - Use bcrypt with cost factor 12
   - Never log passwords (even hashed)

2. **JWT Security**:
   - Use strong secret key (minimum 32 random bytes)
   - 1-hour access token expiration
   - 30-day refresh token expiration
   - Verify signature on every request
   - Include user_id and exp in payload

3. **RBAC Security**:
   - Always check permissions before allowing operations
   - Validate podcast ownership for all podcast operations
   - System admin can access all podcasts
   - Regular users can only access their own podcasts

### Common Pitfalls to Avoid

1. **DON'T store plain-text passwords**: Always use bcrypt
2. **DON'T skip password validation**: Enforce complexity rules
3. **DON'T use weak JWT secrets**: Use strong random keys
4. **DON'T forget token expiration**: Set reasonable expiry times
5. **DON'T skip RBAC checks**: Always verify permissions
6. **DON'T log sensitive data**: Never log passwords or tokens
7. **DON'T trust client input**: Validate all authentication data

## Success Criteria

Before considering this task complete, verify:

- [ ] FastAPI-Users integrated and working
- [ ] User registration with password validation
- [ ] Login returns JWT access + refresh tokens
- [ ] Token verification works correctly
- [ ] Token expiration enforced (1 hour for access)
- [ ] Password hashing with bcrypt
- [ ] RBAC roles implemented (4 roles)
- [ ] Podcast ownership permissions working
- [ ] All tests passing (80%+ coverage)
- [ ] Security tests passing (password, JWT, RBAC)
- [ ] Metrics and logging in place
- [ ] No security vulnerabilities

## Example: TDD Flow for User Registration

### Step 1: Write Test First
```python
# tests/unit/test_authentication.py
import pytest
from backend.auth.user_manager import UserManager

class TestUserRegistration:
    @pytest.mark.asyncio
    async def test_register_user_with_valid_password(self, db_session):
        """Test user registration with valid password"""
        user_manager = UserManager(db_session)

        user = await user_manager.create(
            email="test@example.com",
            password="SecurePass123!"
        )

        assert user.id is not None
        assert user.email == "test@example.com"
        assert user.hashed_password != "SecurePass123!"  # Should be hashed
        assert user.is_active is True

# RUN TEST - should FAIL (UserManager not implemented)
```

### Step 2: Implement UserManager
```python
# backend/auth/user_manager.py
from fastapi_users import BaseUserManager

class UserManager(IntegerIDMixin, BaseUserManager[User, int]):
    async def create(self, email: str, password: str):
        # Validate password
        # Hash password
        # Create user
        # Return user
```

### Step 3: Run Test Again
```bash
pytest tests/unit/test_authentication.py::TestUserRegistration::test_register_user_with_valid_password -v

# Should PASS now
```

## Getting Help

If you encounter issues:

1. **Authentication Questions**: Check FastAPI-Users documentation
2. **JWT Issues**: Review python-jose documentation
3. **RBAC Logic**: See DD-02 Section 5.6 for permission rules
4. **Test Failures**: DD-02 Section 4 has all test specifications
5. **Security Concerns**: Review OWASP authentication guidelines

## Time Estimates

- **Total Estimated Time**: 28 hours
- **Core Authentication**: 12 hours (FastAPI-Users + JWT)
- **RBAC System**: 8 hours (roles + permissions)
- **Testing & Security**: 8 hours (tests + validation)

## Final Checklist

Before submitting your implementation:

- [ ] Read all required documentation
- [ ] Followed TDD: tests written FIRST
- [ ] FastAPI-Users integrated
- [ ] JWT authentication working
- [ ] RBAC roles implemented
- [ ] All tests passing (80%+ coverage)
- [ ] Security tests passing
- [ ] Password validation enforced
- [ ] Token expiration working
- [ ] Metrics and logging implemented
- [ ] No security vulnerabilities
- [ ] Documentation updated

## Starting Command

```bash
# 1. Read all documentation first
cat CLAUDE.md
cat docs/db_datamodel.md
cat docs/design/DD-02-Authentication-Authorization.md

# 2. Install dependencies
poetry add fastapi-users[sqlalchemy] python-jose[cryptography] passlib[bcrypt]

# 3. Start implementing following Phase 1-10 above
# Remember: TDD - Write tests first!
```

Good luck! Remember: **Security is critical** - follow all security guidelines carefully.
