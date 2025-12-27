# F098 Auth Tests Implementation Prompt

**Agent Type**: quality-engineer
**Priority**: HIGH
**Estimated Duration**: 2-3 hours
**Phase**: 2 of 4

---

## Context

You are implementing authentication and authorization tests for PodForger to ensure security hardening before production launch. The current auth test suite has gaps in email verification flows and rate limiting that represent security vulnerabilities.

**Reference Document**: `docs/design/DD-F098-Tests-Enhancement.md`

---

## Your Mission

Implement comprehensive tests for authentication flows that are currently untested, with focus on security-sensitive functionality including email verification, rate limiting, and token handling.

---

## Scope

### Files to Test (Source)

```
app/api/routes/auth.py
app/auth/jwt_manager.py
app/auth/password.py
app/auth/password_validator.py
app/auth/permissions.py
app/auth/user_manager.py
app/core/nextauth.py
```

### Existing Test Files (Reference)

```
tests/integration/auth/test_auth_api.py
tests/integration/auth/test_user_manager.py
tests/integration/auth/test_rbac.py
tests/integration/api/test_auth_nextauth.py
tests/unit/auth/test_jwt_tokens.py
tests/unit/auth/test_password_validation.py
tests/unit/auth/test_permissions.py
tests/unit/auth/test_user_manager.py
tests/unit/core/test_nextauth.py
```

---

## Required Deliverables

### 1. Email Verification Endpoint Tests

**Create**: `tests/integration/auth/test_email_verification.py`

Test scenarios for `resend_verification_email`:
- [ ] `test_resend_verification_email_success` - Sends email for unverified user
- [ ] `test_resend_verification_email_already_verified` - Returns appropriate message
- [ ] `test_resend_verification_email_rate_limited` - 429 after too many requests
- [ ] `test_resend_verification_email_user_not_found` - Handles non-existent user
- [ ] `test_resend_verification_email_unauthenticated` - Requires authentication

Test scenarios for `verify_email`:
- [ ] `test_verify_email_valid_token` - Successfully verifies user
- [ ] `test_verify_email_invalid_token` - Rejects invalid token
- [ ] `test_verify_email_expired_token` - Rejects expired token
- [ ] `test_verify_email_already_verified` - Handles re-verification gracefully
- [ ] `test_verify_email_token_reuse` - Token cannot be reused after verification
- [ ] `test_verify_email_malformed_token` - Handles garbage input

### 2. Rate Limiting Tests

**Create**: `tests/unit/auth/test_rate_limiting.py`

Test scenarios for `forgot_password`:
- [ ] `test_forgot_password_rate_limit_enforced` - Blocks after N requests
- [ ] `test_forgot_password_rate_limit_per_email` - Limit is per-email, not global
- [ ] `test_forgot_password_timing_attack_resistant` - Same response time for valid/invalid emails

Test scenarios for `login`:
- [ ] `test_login_rate_limit_enforced` - Blocks after N failed attempts
- [ ] `test_login_rate_limit_per_ip` - Limit is per-IP
- [ ] `test_login_rate_limit_resets_on_success` - Counter resets after successful login
- [ ] `test_login_lockout_duration` - Lockout expires after configured time

### 3. NextAuth Cookie Tests

**Enhance**: `tests/unit/core/test_nextauth.py`

Test scenarios for cookie fallback:
- [ ] `test_get_session_cookie_primary_name` - Uses `__Secure-next-auth.session-token`
- [ ] `test_get_session_cookie_fallback_to_dev` - Falls back to `next-auth.session-token`
- [ ] `test_get_session_cookie_fallback_to_legacy` - Falls back to `podforger-session`
- [ ] `test_get_session_cookie_no_cookie_returns_none` - Graceful handling when no cookie

Test scenarios for token security:
- [ ] `test_decode_token_rejects_none_algorithm` - Prevents algorithm confusion
- [ ] `test_decode_token_rejects_wrong_algorithm` - Only accepts expected algorithm
- [ ] `test_decode_token_validates_issuer` - Checks token issuer if configured
- [ ] `test_decode_token_handles_unexpected_claims` - Extra claims don't cause errors

### 4. Password Compatibility Tests

**Enhance**: `tests/unit/auth/test_password_validation.py`

Test scenarios:
- [ ] `test_verify_password_with_bcrypt_hash` - Current bcrypt hashes work
- [ ] `test_verify_password_with_argon2_hash` - Argon2 hashes work (if migrating)
- [ ] `test_hash_password_unicode_characters` - Unicode passwords hash correctly
- [ ] `test_password_length_boundary_12_chars` - Exact minimum length accepted
- [ ] `test_password_length_boundary_11_chars` - Below minimum rejected
- [ ] `test_password_max_length_handled` - Very long passwords don't DoS

### 5. Concurrent Auth Tests

**Create**: `tests/integration/auth/test_concurrent_auth.py`

Test scenarios:
- [ ] `test_concurrent_registration_same_email` - Only one registration succeeds
- [ ] `test_concurrent_login_same_user` - Both logins succeed (no corruption)
- [ ] `test_concurrent_password_reset` - Multiple reset requests handled

---

## Implementation Guidelines

### 1. Test Structure

```python
"""
Tests for email verification endpoints.

These tests verify that email verification flows work correctly,
including token validation, expiration, and edge cases.
"""
import pytest
from datetime import datetime, timedelta
from unittest.mock import patch, AsyncMock

from app.auth.user_manager import UserManager


class TestEmailVerification:
    """Test suite for email verification endpoints."""

    @pytest.fixture
    async def unverified_user(self, db_session):
        """Create an unverified user for testing."""
        user = User(
            email="test@example.com",
            is_verified=False,
            # ...
        )
        db_session.add(user)
        await db_session.commit()
        return user

    @pytest.fixture
    def valid_verification_token(self, unverified_user):
        """Generate a valid verification token."""
        return generate_verification_token(unverified_user.id)

    async def test_verify_email_valid_token(
        self, client, unverified_user, valid_verification_token
    ):
        """Valid token should verify user and return success."""
        # Act
        response = await client.post(
            "/api/auth/verify-email",
            json={"token": valid_verification_token}
        )

        # Assert
        assert response.status_code == 200
        assert response.json()["verified"] is True

        # Verify database state
        await db_session.refresh(unverified_user)
        assert unverified_user.is_verified is True
```

### 2. Rate Limiting Tests

```python
class TestRateLimiting:
    """Test rate limiting on auth endpoints."""

    async def test_forgot_password_rate_limit_enforced(self, client):
        """Should block requests after rate limit exceeded."""
        email = "test@example.com"

        # Make requests up to limit
        for i in range(5):
            response = await client.post(
                "/api/auth/forgot-password",
                json={"email": email}
            )
            assert response.status_code == 200

        # Next request should be rate limited
        response = await client.post(
            "/api/auth/forgot-password",
            json={"email": email}
        )
        assert response.status_code == 429
        assert "rate limit" in response.json()["detail"].lower()
```

### 3. Timing Attack Prevention

```python
async def test_forgot_password_timing_attack_resistant(self, client):
    """Response time should be similar for valid and invalid emails."""
    import time

    # Time request with valid email
    start = time.perf_counter()
    await client.post("/api/auth/forgot-password", json={"email": "valid@example.com"})
    valid_time = time.perf_counter() - start

    # Time request with invalid email
    start = time.perf_counter()
    await client.post("/api/auth/forgot-password", json={"email": "invalid@example.com"})
    invalid_time = time.perf_counter() - start

    # Times should be within 100ms of each other
    assert abs(valid_time - invalid_time) < 0.1
```

### 4. Cookie Testing

```python
async def test_get_session_cookie_fallback_sequence(self):
    """Should try cookies in order: Secure > Dev > Legacy."""
    from app.core.nextauth import get_session_cookie

    # Only legacy cookie present
    request = Mock()
    request.cookies = {"podforger-session": "legacy-token"}

    result = get_session_cookie(request)
    assert result == "legacy-token"

    # Dev cookie takes precedence over legacy
    request.cookies = {
        "next-auth.session-token": "dev-token",
        "podforger-session": "legacy-token"
    }
    result = get_session_cookie(request)
    assert result == "dev-token"
```

---

## Quality Checklist

Before marking complete, verify:

- [ ] All email verification scenarios tested
- [ ] Rate limiting tests verify actual blocking behavior
- [ ] Timing attack test has reasonable tolerance
- [ ] Cookie fallback tests cover all three cookie names
- [ ] Token security tests prevent algorithm confusion
- [ ] Concurrent tests use proper async/database isolation
- [ ] All tests pass independently
- [ ] No security-sensitive data in test outputs

---

## Success Criteria

1. `resend_verification_email` has 100% test coverage
2. `verify_email` has 100% test coverage
3. Rate limiting tested on both `forgot_password` and `login`
4. Cookie fallback sequence fully tested
5. Full test suite passes: `pytest tests/unit/auth tests/integration/auth -v`
6. Coverage for auth modules ≥ 90%

---

## Security Notes

- Never log actual passwords or tokens in test output
- Use fixed test secrets, not production secrets
- Rate limit tests should use mocked time, not real delays
- Timing attack tests need sufficient iterations for accuracy
- Token tests should verify cryptographic properties, not just format
