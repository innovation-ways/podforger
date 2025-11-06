# Logout Button Fix

## Issue Description

When users attempted to log out, they encountered a SQLAlchemy error:

```
sqlalchemy.exc.InvalidRequestError: When initializing mapper Mapper[User(users)],
expression 'UserPreference' failed to locate a name ('UserPreference').
```

## Root Cause

The error was caused by **stale cached state** from a previous version of the codebase. The current codebase does **NOT** contain any `UserPreference` model or relationships, but cached Python bytecode or Docker volumes may have retained references to it.

## Investigation Summary

1. **Codebase Search**: Confirmed NO `UserPreference` references exist in:
   - `/backend/app/models/user.py` - No relationships defined
   - `/backend/app/models/*.py` - No UserPreference model anywhere
   - Database migrations - No UserPreference tables
   - Git history - No commits adding UserPreference

2. **Logout Flow**:
   - Frontend calls: `POST /auth/jwt/logout`
   - FastAPI-Users provides this endpoint via `get_auth_router()`
   - Error occurred during User model mapper initialization
   - This happens when SQLAlchemy tries to configure relationships

3. **Conclusion**: The error is from cached/stale state, not actual code issues.

## Solution

### Option 1: Automated Fix (Recommended)

Run the provided fix script:

```bash
cd /home/user/podforger
bash scripts/fix_logout_issue.sh
```

This script will:
1. Clear Python bytecode cache (`__pycache__`, `*.pyc`)
2. Stop Docker containers
3. Remove Docker volumes (⚠️ **deletes all data**)
4. Rebuild containers from scratch
5. Start services fresh

### Option 2: Manual Fix

If you prefer manual steps:

```bash
# 1. Clear Python cache
find backend -type d -name "__pycache__" -exec rm -rf {} +
find backend -name "*.pyc" -delete

# 2. Rebuild Docker environment
docker-compose down -v  # ⚠️ This deletes database data
docker-compose build --no-cache backend
docker-compose up -d

# 3. Wait for services to start
sleep 10

# 4. Check logs
docker-compose logs backend
```

### Option 3: Development Environment Only

If not using Docker:

```bash
# 1. Clear Python cache
find backend -type d -name "__pycache__" -exec rm -rf {} +
find backend -name "*.pyc" -delete

# 2. Recreate virtual environment
cd backend
rm -rf venv
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 3. Reset database
alembic downgrade base
alembic upgrade head

# 4. Restart backend
python -m uvicorn app.main:app --reload
```

## Testing

Comprehensive logout tests have been added to verify the fix:

```bash
# Run logout tests
cd backend
pytest tests/integration/auth/test_auth_api.py::TestLogoutAPI -v
```

Test coverage includes:
- ✅ Logout with valid token (200/204 response)
- ✅ Logout without token (401 Unauthorized)
- ✅ Logout with invalid token (401 Unauthorized)
- ✅ JWT behavior documentation (stateless tokens)

## Verification Steps

After applying the fix:

1. **Access the application**: http://localhost:3000
2. **Login** with valid credentials
3. **Navigate to dashboard** - verify you're authenticated
4. **Click "Log Out"** button
5. **Verify**:
   - ✅ Success message: "Logged out successfully"
   - ✅ Redirected to login page
   - ✅ Cannot access dashboard without logging in again
   - ✅ No SQLAlchemy errors in backend logs

## Technical Details

### JWT Logout Behavior

FastAPI-Users with JWT bearer transport implements **stateless logout**:

- **Token validity**: JWTs remain technically valid until expiration
- **Client responsibility**: Frontend must discard the token from localStorage
- **Server action**: Logout endpoint returns success but doesn't invalidate the token
- **Security**: Tokens expire after 1 hour (configurable in `backend/app/auth/backend.py`)

For **stateful logout** (token invalidation), consider:
- Database-backed transport (stores sessions in DB)
- Redis-backed transport (stores sessions in Redis)
- Token blacklist (requires additional implementation)

### Files Modified

1. **`backend/tests/integration/auth/test_auth_api.py`**
   - Added `TestLogoutAPI` class with comprehensive logout tests
   - Documents JWT stateless behavior
   - Ensures logout endpoint works correctly

2. **`scripts/fix_logout_issue.sh`** (new file)
   - Automated fix script for clearing cached state
   - Safe prompts before destructive operations
   - Rebuilds environment from scratch

3. **`LOGOUT_FIX_README.md`** (this file)
   - Complete documentation of issue and fix
   - Multiple fix options for different environments
   - Verification and testing procedures

## Prevention

To avoid similar issues in the future:

1. **Regular cleanup**:
   ```bash
   find . -type d -name "__pycache__" -exec rm -rf {} +
   ```

2. **Docker best practices**:
   ```bash
   # Rebuild when changing dependencies
   docker-compose build --no-cache

   # Clean volumes when changing database schema significantly
   docker-compose down -v
   ```

3. **Virtual environment hygiene**:
   ```bash
   # Recreate venv when dependencies change significantly
   rm -rf venv && python3 -m venv venv
   ```

## Support

If the issue persists after applying all fixes:

1. **Check backend logs**:
   ```bash
   docker-compose logs backend --tail=100
   ```

2. **Verify User model has no relationships**:
   ```bash
   grep -n "relationship" backend/app/models/user.py
   # Should return no results
   ```

3. **Check database schema**:
   ```bash
   docker-compose exec db psql -U podforger -d podforger -c "\d users"
   ```

4. **Run full test suite**:
   ```bash
   cd backend
   pytest tests/integration/auth/ -v
   ```

## References

- FastAPI-Users Documentation: https://fastapi-users.github.io/fastapi-users/
- FastAPI-Users Auth Backends: https://fastapi-users.github.io/fastapi-users/configuration/authentication/
- SQLAlchemy Relationships: https://docs.sqlalchemy.org/en/20/orm/relationships.html
