# DD-F012: Authentication User Manager - Implementation Prompt

## Task Overview

You are tasked with implementing comprehensive test coverage for the **User Manager authentication module** currently at **0% coverage**. This is a **HIGH** priority task that will improve overall project coverage from **63% to 65%** (+2%).

**Design Document:** `/mnt/c/dev/podforger/docs/design/DD-F012-Auth-User-Manager-TDD.md`

---

## Task Scope

### File Requiring Tests (1 file, 76 lines, 0% coverage → 80%+)

**File:** `app/auth/user_manager.py` (76 lines)

**Function:** Critical authentication operations:
- User registration and validation
- Password hashing (bcrypt)
- User authentication
- Password reset flow
- User lifecycle events (login, register, password reset)

### Test File to Create (1 file, ~20 unit tests)

```
tests/unit/auth/
└── test_user_manager.py  (20+ tests)
```

---

## CRITICAL REQUIREMENTS

### ⚠️ COMPLETION MANDATE

**YOU MUST COMPLETE ALL TASKS BEFORE STOPPING**

This is not optional. You are required to:
1. ✅ Create test file `test_user_manager.py`
2. ✅ Write ALL ~20 unit tests
3. ✅ Test all user registration paths
4. ✅ Test password hashing (bcrypt)
5. ✅ Test authentication scenarios
6. ✅ Test password reset flow
7. ✅ Test user lifecycle events
8. ✅ Achieve ≥80% coverage for user_manager.py
9. ✅ Ensure ALL tests pass

**DO NOT:**
- ❌ Stop after implementing only some test categories
- ❌ Skip password security tests (critical)
- ❌ Leave TODO comments in test code
- ❌ Skip email sending tests (mock required)
- ❌ Mark task complete until ALL acceptance criteria are met

---

## Test Categories (MANDATORY - All 4 categories)

### 1. User Registration (5 tests)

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

### 2. Authentication (5 tests)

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

### 3. Password Management (5 tests)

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

### 4. User Lifecycle Events (5 tests)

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

## Implementation Workflow

### Phase 1: Setup (30 minutes)
1. Create `tests/unit/auth/` directory if needed
2. Setup email mocking fixtures
3. Setup password testing utilities

### Phase 2: Create Tests (2-3 hours)
1. Implement user registration tests (5 tests)
2. Implement authentication tests (5 tests)
3. Implement password management tests (5 tests)
4. Implement lifecycle event tests (5 tests)

### Phase 3: Verification (15 minutes)
```bash
pytest tests/unit/auth/test_user_manager.py -v
pytest tests/unit/auth/test_user_manager.py --cov=app/auth/user_manager --cov-report=term-missing
```

---

## Acceptance Criteria (MUST ALL BE TRUE)

- [ ] Test file `test_user_manager.py` created
- [ ] ≥80% line coverage for user_manager.py
- [ ] All user registration paths tested
- [ ] All authentication scenarios tested
- [ ] Password hashing tested (bcrypt verification)
- [ ] Password reset flow tested
- [ ] User lifecycle events tested
- [ ] Email sending mocked/tested
- [ ] Token generation/validation tested
- [ ] ALL 20+ tests implemented
- [ ] ZERO failing tests

---

## Verification Commands

```bash
# Run authentication tests
pytest tests/unit/auth/test_user_manager.py -v

# Check coverage
pytest tests/unit/auth/test_user_manager.py --cov=app/auth/user_manager --cov-report=term-missing

# Expected:
# app/auth/user_manager.py    76    14   81.58%  ✅
```

---

## References

- **Design Document:** `docs/design/DD-F012-Auth-User-Manager-TDD.md` (MUST READ)
- **Source Code:** `backend/app/auth/user_manager.py`
- **FastAPI Users:** Authentication library documentation

---

## Success Criteria

**Task is ONLY complete when:**
1. ✅ Test file exists
2. ✅ 20+ unit tests implemented
3. ✅ Coverage ≥80% for user_manager.py
4. ✅ All authentication paths tested
5. ✅ Password security tested (hashing, validation)
6. ✅ ALL tests pass

**DO NOT mark this task as complete until ALL criteria above are met.**

---

**Estimated Time:** 3-4 hours
**Priority:** HIGH
**Impact:** 63% → 65% overall coverage (+2%)
