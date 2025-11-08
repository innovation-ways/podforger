# DD-F012: Authentication User Manager - Test Coverage Implementation

**Status:** PENDING
**Priority:** HIGH
**Coverage Impact:** 63% → 65% (+2%)
**Estimated Tests:** ~20 unit tests
**Target Coverage:** 80%+ for user authentication manager

---

## Executive Summary

The User Manager (`app/auth/user_manager.py`) handles **critical authentication operations** with **76 lines** and **0% test coverage**. This module manages user registration, authentication, password hashing, and user lifecycle events.

---

## File Requiring Tests

| File | Lines | Function | Current Coverage | Target |
|------|-------|----------|------------------|--------|
| `app/auth/user_manager.py` | 76 | User authentication & lifecycle | 0% | 80%+ |

---

## Required Tests (20+ tests)

### Test Categories

#### 1. User Registration (5 tests)
```python
async def test_create_user_success():
    """Test successful user creation."""
    data = {"email": "test@example.com", "password": "SecurePass123!"}
    user = await user_manager.create(data)
    assert user.email == "test@example.com"
    assert user.hashed_password != "SecurePass123!"  # Password hashed

async def test_create_user_duplicate_email():
    """Test duplicate email rejection."""
    await create_user(email="test@example.com")
    with pytest.raises(UserAlreadyExists):
        await user_manager.create({"email": "test@example.com", "password": "pass"})

async def test_create_user_password_hashing():
    """Test password is properly hashed."""
    user = await user_manager.create({"email": "test@example.com", "password": "plain"})
    assert user.hashed_password.startswith("$2b$")  # bcrypt hash

async def test_create_user_weak_password():
    """Test weak password rejection."""
    with pytest.raises(ValidationError):
        await user_manager.create({"email": "test@example.com", "password": "123"})

async def test_create_user_invalid_email():
    """Test invalid email format rejection."""
    with pytest.raises(ValidationError):
        await user_manager.create({"email": "not-an-email", "password": "SecurePass123!"})
```

#### 2. Authentication (5 tests)
```python
async def test_authenticate_success():
    """Test successful user authentication."""
    user = await create_user(email="test@example.com", password="SecurePass123!")
    authenticated = await user_manager.authenticate("test@example.com", "SecurePass123!")
    assert authenticated == user

async def test_authenticate_wrong_password():
    """Test authentication failure with wrong password."""
    await create_user(email="test@example.com", password="correct")
    authenticated = await user_manager.authenticate("test@example.com", "wrong")
    assert authenticated is None

async def test_authenticate_nonexistent_user():
    """Test authentication failure for nonexistent user."""
    authenticated = await user_manager.authenticate("nobody@example.com", "pass")
    assert authenticated is None

async def test_authenticate_inactive_user():
    """Test inactive users cannot authenticate."""
    user = await create_user(email="test@example.com", is_active=False)
    authenticated = await user_manager.authenticate("test@example.com", "SecurePass123!")
    assert authenticated is None

async def test_authenticate_case_insensitive_email():
    """Test email authentication is case-insensitive."""
    await create_user(email="Test@Example.com", password="pass")
    authenticated = await user_manager.authenticate("test@example.com", "pass")
    assert authenticated is not None
```

#### 3. Password Management (5 tests)
```python
async def test_reset_password_success():
    """Test password reset."""
    user = await create_user(email="test@example.com", password="old")
    await user_manager.reset_password(user, "new_password")
    authenticated = await user_manager.authenticate("test@example.com", "new_password")
    assert authenticated is not None

async def test_forgot_password_generates_token():
    """Test forgot password token generation."""
    user = await create_user(email="test@example.com")
    token = await user_manager.forgot_password(user)
    assert token is not None
    assert len(token) >= 32  # Secure token

async def test_verify_reset_token():
    """Test password reset token verification."""
    user = await create_user(email="test@example.com")
    token = await user_manager.forgot_password(user)
    verified_user = await user_manager.verify_reset_token(token)
    assert verified_user == user

async def test_verify_expired_reset_token():
    """Test expired reset token rejection."""
    user = await create_user(email="test@example.com")
    token = await user_manager.forgot_password(user)
    # Mock time passage (>1 hour)
    with freeze_time(datetime.now() + timedelta(hours=2)):
        with pytest.raises(TokenExpired):
            await user_manager.verify_reset_token(token)

async def test_verify_invalid_reset_token():
    """Test invalid reset token rejection."""
    with pytest.raises(InvalidToken):
        await user_manager.verify_reset_token("invalid_token")
```

#### 4. User Lifecycle Events (5 tests)
```python
async def test_on_after_register_sends_email():
    """Test welcome email sent after registration."""
    user = await user_manager.create({"email": "new@example.com", "password": "pass"})
    # Verify email sent
    assert mock_email.send.called
    assert mock_email.send.call_args[0][0] == "new@example.com"

async def test_on_after_login_updates_last_login():
    """Test last login timestamp updated."""
    user = await create_user(email="test@example.com")
    await user_manager.on_after_login(user)
    await session.refresh(user)
    assert user.last_login is not None

async def test_on_after_forgot_password_sends_reset_email():
    """Test password reset email sent."""
    user = await create_user(email="test@example.com")
    await user_manager.on_after_forgot_password(user, "reset_token")
    assert mock_email.send.called
    assert "reset_token" in mock_email.send.call_args[1]["body"]

async def test_on_after_reset_password_confirms():
    """Test password reset confirmation."""
    user = await create_user(email="test@example.com")
    await user_manager.on_after_reset_password(user)
    # Verify confirmation email sent

async def test_deactivate_user():
    """Test user deactivation."""
    user = await create_user(email="test@example.com", is_active=True)
    await user_manager.deactivate(user)
    await session.refresh(user)
    assert user.is_active is False
```

---

## Test File Organization

```
tests/unit/auth/
└── test_user_manager.py  (20+ tests)
```

---

## Acceptance Criteria

- [ ] ≥80% line coverage for `user_manager.py`
- [ ] All user registration paths tested
- [ ] All authentication scenarios tested
- [ ] Password hashing tested (bcrypt)
- [ ] Password reset flow tested
- [ ] User lifecycle events tested
- [ ] Email sending mocked/tested
- [ ] Token generation/validation tested

---

**Status:** Ready for implementation
**Last Updated:** 2025-11-08
**Document Version:** 1.0
