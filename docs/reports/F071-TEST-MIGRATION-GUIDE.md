# F071 Test Migration Guide

**Feature**: NextAuth Authentication Cleanup - Test Updates
**Date**: 2025-12-05
**Status**: ✅ Pattern Established

---

## Overview

This guide explains how to update existing tests to work with the new F071 cookie-based authentication pattern using `Request` objects instead of `current_active_user` dependencies.

---

## New Test Pattern

### Before F071 (FastAPI-Users)

```python
@pytest.mark.asyncio
async def test_require_admin_allows_admin_user(self):
    """Test require_admin allows user with admin role."""
    # Mock user
    mock_user = MagicMock(spec=User)
    mock_user.id = 1

    # Mock session
    session = AsyncMock(spec=AsyncSession)

    # Mock RBACService
    with patch.object(RBACService, "has_role", new_callable=AsyncMock) as mock_has_role:
        mock_has_role.return_value = True

        # Call require_admin (OLD SIGNATURE)
        result = await require_admin(user=mock_user, session=session)

        assert result is mock_user
```

### After F071 (NextAuth Cookie-Based)

```python
@pytest.mark.asyncio
async def test_require_admin_allows_admin_user(self):
    """Test require_admin allows user with admin role."""
    # Mock user
    mock_user = MagicMock(spec=User)
    mock_user.id = 1

    # Mock request (NEW)
    mock_request = MagicMock(spec=Request)

    # Mock session
    session = AsyncMock(spec=AsyncSession)

    # Mock get_current_user (NEW - REQUIRED)
    with patch("app.api.dependencies.get_current_user", new_callable=AsyncMock) as mock_get_user:
        mock_get_user.return_value = mock_user

        # Mock RBACService
        with patch.object(RBACService, "has_role", new_callable=AsyncMock) as mock_has_role:
            mock_has_role.return_value = True

            # Call require_admin (NEW SIGNATURE)
            result = await require_admin(request=mock_request, session=session)

            assert result is mock_user
            # Verify get_current_user was called (NEW ASSERTION)
            mock_get_user.assert_called_once_with(mock_request, session)
```

---

## Key Changes

### 1. Add Request Import

```python
from fastapi import HTTPException, Request, status  # Add Request
```

### 2. Create Mock Request

```python
# Mock request (NEW)
mock_request = MagicMock(spec=Request)
```

### 3. Mock get_current_user

```python
# Mock get_current_user - REQUIRED for all permission tests
with patch("app.api.dependencies.get_current_user", new_callable=AsyncMock) as mock_get_user:
    mock_get_user.return_value = mock_user

    # Rest of test code goes here...
```

**Important**: The patch path is `"app.api.dependencies.get_current_user"` not `"app.auth.permissions.get_current_user"`!

### 4. Update Function Signatures

#### require_admin

```python
# OLD:
await require_admin(user=mock_user, session=session)

# NEW:
await require_admin(request=mock_request, session=session)
```

#### require_podcast_access

```python
# OLD:
await require_podcast_access(
    podcast_id=5,
    user=mock_user,
    session=session
)

# NEW:
await require_podcast_access(
    podcast_id=5,
    request=mock_request,
    session=session
)
```

### 5. Add Assertion for get_current_user Call

```python
# Verify get_current_user was called correctly
mock_get_user.assert_called_once_with(mock_request, session)
```

---

## Example Test File

See `backend/tests/unit/auth/test_permissions_f071.py` for complete working examples of the new pattern:

- `test_require_admin_allows_admin_user` - Admin user passes check
- `test_require_admin_denies_non_admin` - Non-admin user gets 403
- `test_require_podcast_access_allows_owner` - Podcast owner passes check
- `test_require_podcast_access_denies_unauthorized` - Unauthorized user gets 403

All 4 tests pass with the new pattern.

---

## Files That Need Updates

### Priority 1: Permission Tests (DONE)

✅ **`backend/tests/unit/auth/test_permissions_f071.py`** - New file with F071 pattern (4 tests passing)

⚠️ **`backend/tests/unit/auth/test_permissions.py`** - Old tests need updates:
- 18 tests in total
- Pattern established in F071 file
- Recommended: Copy pattern from `test_permissions_f071.py` to update all tests

### Priority 2: Dependency Tests

⚠️ **`backend/tests/unit/auth/test_dependencies.py`**
- Tests for removed FastAPI-Users functions (`get_user_db`, `get_user_manager`)
- **Action**: Delete this file or mark as deprecated (functions removed in F071)

⚠️ **`backend/tests/unit/auth/test_dependencies_nextauth.py`**
- Tests for `get_current_user_nextauth` (function renamed to `get_current_user`)
- **Action**: Update function names to `get_current_user` and `get_optional_current_user`

### Priority 3: Integration Tests

Any integration tests that use `current_active_user` or test admin/permission flows need similar updates. Search for:
```bash
grep -r "current_active_user" backend/tests/
grep -r "require_admin" backend/tests/
grep -r "require_podcast_access" backend/tests/
```

---

## Migration Checklist

For each test file:

- [ ] Add `Request` to imports
- [ ] Replace `user=mock_user` parameter with `request=mock_request`
- [ ] Add `mock_request = MagicMock(spec=Request)` before function calls
- [ ] Wrap function calls with `patch("app.api.dependencies.get_current_user")`
- [ ] Set `mock_get_user.return_value = mock_user`
- [ ] Add assertion: `mock_get_user.assert_called_once_with(mock_request, session)`
- [ ] Run tests to verify they pass

---

## Common Pitfalls

### ❌ Wrong patch path

```python
# WRONG - will fail with AttributeError
with patch("app.auth.permissions.get_current_user") as mock_get_user:
```

```python
# CORRECT - patches the actual location
with patch("app.api.dependencies.get_current_user") as mock_get_user:
```

### ❌ Missing mock_request

```python
# WRONG - require_admin needs request parameter
await require_admin(session=session)
```

```python
# CORRECT - provide mock request
mock_request = MagicMock(spec=Request)
await require_admin(request=mock_request, session=session)
```

### ❌ Not using new_callable=AsyncMock

```python
# WRONG - get_current_user is async, needs AsyncMock
with patch("app.api.dependencies.get_current_user") as mock_get_user:
```

```python
# CORRECT - use new_callable=AsyncMock
with patch("app.api.dependencies.get_current_user", new_callable=AsyncMock) as mock_get_user:
```

### ❌ Forgetting to set return_value

```python
# WRONG - mock_get_user won't return the user
with patch("app.api.dependencies.get_current_user", new_callable=AsyncMock) as mock_get_user:
    await require_admin(request=mock_request, session=session)
```

```python
# CORRECT - set return_value
with patch("app.api.dependencies.get_current_user", new_callable=AsyncMock) as mock_get_user:
    mock_get_user.return_value = mock_user
    await require_admin(request=mock_request, session=session)
```

---

## Test Results

### F071 Pattern Tests (test_permissions_f071.py)

```bash
$ pytest tests/unit/auth/test_permissions_f071.py -v

tests/unit/auth/test_permissions_f071.py::TestRequireAdminF071::test_require_admin_allows_admin_user PASSED
tests/unit/auth/test_permissions_f071.py::TestRequireAdminF071::test_require_admin_denies_non_admin PASSED
tests/unit/auth/test_permissions_f071.py::TestRequirePodcastAccessF071::test_require_podcast_access_allows_owner PASSED
tests/unit/auth/test_permissions_f071.py::TestRequirePodcastAccessF071::test_require_podcast_access_denies_unauthorized PASSED

============================== 4 passed ==============================
```

✅ **All 4 tests pass** with the new F071 pattern!

---

## Next Steps

1. **Update remaining permission tests**: Apply the pattern from `test_permissions_f071.py` to all tests in `test_permissions.py`
2. **Update dependencies tests**: Rename function references from `get_current_user_nextauth` to `get_current_user`
3. **Delete obsolete tests**: Remove tests for deleted FastAPI-Users functions
4. **Run full test suite**: Verify all tests pass with `pytest tests/unit/auth/ -v`
5. **Update integration tests**: Apply same pattern to any integration tests using admin/permission dependencies

---

**Version**: 1.0
**Last Updated**: 2025-12-05
**Status**: Pattern Established & Verified
