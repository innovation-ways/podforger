# Implementation Prompt: F023 - CAPTCHA on Signup

**Feature ID**: F023
**Design Document**: `docs/design/F023-CAPTCHA-Signup.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Developer Agent** tasked with implementing the following feature for PodForger:

**Feature**: CAPTCHA on Signup
**Design Document**: `docs/design/F023-CAPTCHA-Signup.md`

Your mission is to implement this feature following **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F023-CAPTCHA-Signup.md`

**Required Reading**:
- [x] Design document (every section)
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [x] `docs/api-design.md` (registration endpoint)

**Verify Understanding**:
- What is the feature trying to achieve?
- What modules are affected (Backend, Frontend)?
- What are the acceptance criteria?
- What are the critical verification points?

---

## 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code:

#### 🔴 RED Phase: Write Failing Tests First
```python
# Example: Write test BEFORE implementation
def test_registration_succeeds_with_valid_captcha_token():
    """Test registration succeeds when valid CAPTCHA token provided"""
    # Arrange
    client = TestClient(app)
    registration_data = {
        "email": "test@example.com",
        "password": "SecurePassword123!",
        "first_name": "John",
        "last_name": "Doe",
        "captcha_token": "valid_captcha_token_123"
    }

    # Mock hCaptcha verification to return success
    with patch("app.services.captcha_service.verify_captcha") as mock_verify:
        mock_verify.return_value = True

        # Act
        response = client.post("/api/v1/auth/register", json=registration_data)

        # Assert
        assert response.status_code == 201
        assert "id" in response.json()
        mock_verify.assert_called_once_with("valid_captcha_token_123")
```

**Rules**:
- Write tests FIRST, implementation AFTER
- Test should FAIL initially (proves you're testing something)
- Run test: `pytest tests/test_captcha.py -v`
- Verify test fails with expected error

---

#### 🟢 GREEN Phase: Write Minimal Code to Pass
```python
# Minimal implementation to make test pass
async def register_user(data: RegisterRequest):
    # Verify CAPTCHA
    if not await verify_captcha(data.captcha_token):
        raise HTTPException(400, "CAPTCHA verification failed")

    # Create user
    user = User(**data.dict())
    db.add(user)
    return user
```

**Rules**:
- Write ONLY enough code to make tests pass
- No extra features, no premature optimization
- Run test: `pytest tests/test_captcha.py -v`
- Verify test passes

---

#### 🔵 REFACTOR Phase: Improve Code Quality
```python
# Refactored implementation with proper error handling
from app.services.captcha_service import CaptchaService
import structlog

logger = structlog.get_logger()

async def register_user(
    data: RegisterRequest,
    db: AsyncSession
) -> User:
    """
    Register new user with CAPTCHA verification

    Args:
        data: Registration data including CAPTCHA token
        db: Database session

    Returns:
        Created user object

    Raises:
        HTTPException: If CAPTCHA verification fails
    """
    # Verify CAPTCHA
    captcha_service = CaptchaService()
    is_valid = await captcha_service.verify(data.captcha_token)

    if not is_valid:
        logger.warning(
            "captcha_verification_failed",
            email=data.email,
            reason="invalid_token"
        )
        raise HTTPException(
            status_code=400,
            detail="CAPTCHA verification failed. Please try again.",
        )

    # Create user (existing logic)
    user = User(
        email=data.email,
        hashed_password=hash_password(data.password),
        first_name=data.first_name,
        last_name=data.last_name,
    )

    db.add(user)
    await db.commit()
    await db.refresh(user)

    logger.info("user_registered", user_id=user.id, email=user.email)
    return user
```

**Rules**:
- Improve structure, naming, error handling
- Tests must STILL pass after refactoring
- Extract functions, reduce duplication
- Add documentation

---

## 3. Critical Requirements (AUTO-FAIL if missing)

### 3.1 hCaptcha Account Setup Checklist ⚠️ **CRITICAL FOR F023**

**REQUIRED ACTIONS**:
- [x] **Step 1**: Create hCaptcha account (free tier)
  - Go to https://dashboard.hcaptcha.com/signup
  - Verify email
  - Create site

- [x] **Step 2**: Get Site Key and Secret Key
  - Site Key: Public key for frontend widget (safe to expose)
  - Secret Key: Private key for backend verification (NEVER expose)

- [x] **Step 3**: Add to environment variables
  ```bash
  # Backend .env
  HCAPTCHA_ENABLED=true
  HCAPTCHA_SECRET_KEY=0x0000000000000000000000000000000000000000
  HCAPTCHA_VERIFY_URL=https://hcaptcha.com/siteverify
  HCAPTCHA_FALLBACK_ALLOW=true

  # Frontend .env.local
  NEXT_PUBLIC_HCAPTCHA_SITE_KEY=10000000-ffff-ffff-ffff-000000000001
  ```

- [x] **Step 4**: Update .env.example (placeholders only, NOT real keys)
  ```bash
  # Backend .env.example
  HCAPTCHA_ENABLED=true
  HCAPTCHA_SECRET_KEY=your_secret_key_here
  HCAPTCHA_VERIFY_URL=https://hcaptcha.com/siteverify
  HCAPTCHA_FALLBACK_ALLOW=true

  # Frontend .env.example
  NEXT_PUBLIC_HCAPTCHA_SITE_KEY=your_site_key_here
  ```

- [x] **Auto-FAIL if**:
  - hCaptcha keys hardcoded in code (must use environment variables)
  - Secret key exposed to frontend (CRITICAL security issue)
  - No fallback behavior (service down = app broken)

**VERIFICATION**:
```bash
# Verify no hardcoded keys
rg "10000000-ffff-ffff-ffff|0x00000" backend/app/ frontend/app/
# Should return ZERO results in code (only in .env files)

# Verify environment variables used
rg "settings\.HCAPTCHA|process\.env\.NEXT_PUBLIC_HCAPTCHA" backend/ frontend/

# Verify secret key not in frontend
rg "HCAPTCHA_SECRET" frontend/
# Should return ZERO results
```

---

### 3.2 Server-Side Verification Checklist ⚠️ **CRITICAL**

**REQUIRED ACTIONS**:
- [x] Create CAPTCHA service: `backend/app/services/captcha_service.py`
  ```python
  import httpx
  import structlog
  from app.core.config import settings

  logger = structlog.get_logger()

  class CaptchaService:
      """Service for verifying CAPTCHA tokens with hCaptcha API"""

      async def verify(self, token: str, user_ip: str | None = None) -> bool:
          """
          Verify CAPTCHA token with hCaptcha API

          Args:
              token: CAPTCHA token from frontend
              user_ip: Optional user IP for additional validation

          Returns:
              True if CAPTCHA valid, False otherwise
          """
          if not settings.HCAPTCHA_ENABLED:
              logger.info("captcha_disabled", message="Skipping verification")
              return True

          if not token:
              logger.warning("captcha_missing", message="No token provided")
              return False

          try:
              async with httpx.AsyncClient(timeout=5.0) as client:
                  data = {
                      "secret": settings.HCAPTCHA_SECRET_KEY,
                      "response": token,
                  }
                  if user_ip:
                      data["remoteip"] = user_ip

                  response = await client.post(
                      settings.HCAPTCHA_VERIFY_URL,
                      data=data
                  )
                  response.raise_for_status()
                  result = response.json()

                  success = result.get("success", False)

                  if success:
                      logger.info("captcha_verified", token_hash=hash(token))
                  else:
                      logger.warning(
                          "captcha_verification_failed",
                          error_codes=result.get("error-codes", [])
                      )

                  return success

          except httpx.TimeoutException:
              logger.error("captcha_timeout", message="hCaptcha API timeout")
              # Fallback behavior
              if settings.HCAPTCHA_FALLBACK_ALLOW:
                  logger.warning("captcha_fallback_allow", message="Allowing registration")
                  return True
              return False

          except Exception as e:
              logger.error("captcha_error", error=str(e))
              if settings.HCAPTCHA_FALLBACK_ALLOW:
                  return True
              return False
  ```

- [x] Add CAPTCHA token to registration schema
  ```python
  # backend/app/schemas/auth.py
  from pydantic import BaseModel, EmailStr, Field

  class RegisterRequest(BaseModel):
      email: EmailStr
      password: str = Field(..., min_length=8)
      first_name: str
      last_name: str
      captcha_token: str = Field(..., description="hCaptcha token from frontend")
  ```

- [x] Update registration endpoint to verify CAPTCHA
  ```python
  # backend/app/api/v1/auth.py
  from app.services.captcha_service import CaptchaService

  @router.post("/register")
  async def register(
      request: Request,
      data: RegisterRequest,
      db: AsyncSession = Depends(get_db)
  ):
      # Verify CAPTCHA
      captcha_service = CaptchaService()
      user_ip = request.client.host
      is_valid = await captcha_service.verify(data.captcha_token, user_ip)

      if not is_valid:
          raise HTTPException(
              status_code=400,
              detail="CAPTCHA verification failed. Please try again."
          )

      # Create user (existing logic)
      # ...
  ```

- [x] **Auto-FAIL if**:
  - CAPTCHA verification only on client-side (must be server-side)
  - CAPTCHA token not sent to backend
  - CAPTCHA token not verified before user creation
  - Synchronous HTTP call (must use async httpx)

**VERIFICATION**:
```bash
# Verify CAPTCHA service exists
ls backend/app/services/captcha_service.py

# Verify registration endpoint calls CAPTCHA service
rg "CaptchaService|verify_captcha" backend/app/api/v1/auth.py

# Verify async HTTP client
rg "async with httpx|httpx.AsyncClient" backend/app/services/captcha_service.py
```

---

### 3.3 Frontend Integration Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Install hCaptcha React component
  ```bash
  cd frontend
  npm install @hcaptcha/react-hcaptcha
  ```

- [x] Add CAPTCHA widget to registration page
  ```typescript
  // frontend/app/register/page.tsx
  'use client';

  import { useState } from 'react';
  import HCaptcha from '@hcaptcha/react-hcaptcha';

  export default function RegisterPage() {
      const [captchaToken, setCaptchaToken] = useState<string | null>(null);

      const handleCaptchaVerify = (token: string) => {
          setCaptchaToken(token);
      };

      const handleSubmit = async (e: React.FormEvent) => {
          e.preventDefault();

          if (!captchaToken) {
              alert('Please complete the CAPTCHA');
              return;
          }

          const response = await fetch('/api/v1/auth/register', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({
                  email: formData.email,
                  password: formData.password,
                  first_name: formData.firstName,
                  last_name: formData.lastName,
                  captcha_token: captchaToken,
              }),
          });

          if (response.ok) {
              // Success
          } else {
              // Handle error, refresh CAPTCHA
              setCaptchaToken(null);
          }
      };

      return (
          <form onSubmit={handleSubmit}>
              {/* ... form fields ... */}

              <HCaptcha
                  sitekey={process.env.NEXT_PUBLIC_HCAPTCHA_SITE_KEY!}
                  onVerify={handleCaptchaVerify}
                  onExpire={() => setCaptchaToken(null)}
                  onError={() => setCaptchaToken(null)}
              />

              <button type="submit" disabled={!captchaToken}>
                  Register
              </button>
          </form>
      );
  }
  ```

- [x] Handle CAPTCHA errors
  - Show error message if CAPTCHA verification fails
  - Refresh CAPTCHA widget after failed attempt
  - Disable submit button until CAPTCHA completed

- [x] **Auto-FAIL if**:
  - CAPTCHA widget not displayed on registration page
  - CAPTCHA token not included in registration request
  - Submit button not disabled until CAPTCHA completed
  - No error handling for CAPTCHA failures

**VERIFICATION**:
```bash
# Verify hCaptcha installed
cat frontend/package.json | grep hcaptcha

# Verify CAPTCHA widget in registration page
rg "HCaptcha|@hcaptcha" frontend/app/register/

# Verify CAPTCHA token sent in request
rg "captcha_token" frontend/app/register/
```

---

### 3.4 Accessibility Checklist ⚠️ **CRITICAL**

**REQUIRED ACTIONS**:
- [x] Test keyboard navigation
  - Tab to CAPTCHA widget
  - Enter to activate
  - Arrow keys to navigate challenges
  - Escape to close

- [x] Test screen reader (NVDA, JAWS, or VoiceOver)
  - CAPTCHA widget announced
  - Instructions read aloud
  - Audio CAPTCHA alternative available

- [x] Test visual contrast
  - CAPTCHA widget has sufficient contrast
  - Error messages readable

- [x] Add ARIA labels
  ```typescript
  <HCaptcha
      sitekey={siteKey}
      onVerify={handleCaptchaVerify}
      aria-label="Complete CAPTCHA to verify you are human"
  />
  ```

- [x] **Auto-FAIL if**:
  - Keyboard navigation doesn't work
  - No audio CAPTCHA alternative
  - Screen reader doesn't announce widget
  - WCAG 2.1 AA not met

**VERIFICATION**:
```bash
# Manual testing required:
# 1. Use Tab key to navigate to CAPTCHA
# 2. Use Enter to activate
# 3. Use screen reader to test announcements
# 4. Test audio CAPTCHA alternative
```

---

### 3.5 Fallback Behavior Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Implement timeout handling (5 second timeout)
  ```python
  async with httpx.AsyncClient(timeout=5.0) as client:
      # CAPTCHA verification
  ```

- [x] Implement fallback when hCaptcha service down
  ```python
  except httpx.TimeoutException:
      if settings.HCAPTCHA_FALLBACK_ALLOW:
          logger.warning("captcha_fallback", message="Allowing registration")
          return True  # Allow registration
      return False  # Block registration
  ```

- [x] Log all fallback usage
  ```python
  logger.warning(
      "captcha_fallback_used",
      reason="hCaptcha service unavailable",
      action="allowed_registration"
  )
  ```

- [x] Make fallback configurable
  ```bash
  HCAPTCHA_FALLBACK_ALLOW=true  # Allow registration if service down
  HCAPTCHA_FALLBACK_ALLOW=false # Block registration if service down
  ```

- [x] **Auto-FAIL if**:
  - No timeout on CAPTCHA API call (hangs forever)
  - No fallback behavior (service down = app broken)
  - Fallback not configurable
  - Fallback usage not logged

**VERIFICATION**:
```bash
# Verify timeout configured
rg "timeout.*5\.0|timeout=5" backend/app/services/captcha_service.py

# Verify fallback logic
rg "HCAPTCHA_FALLBACK_ALLOW" backend/app/

# Verify logging
rg "captcha_fallback|captcha_timeout" backend/app/
```

---

### 3.6 Test Coverage Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Achieve ≥ 85% test coverage
- [x] Test valid CAPTCHA token → registration succeeds
- [x] Test invalid CAPTCHA token → registration fails (400 error)
- [x] Test missing CAPTCHA token → registration fails
- [x] Test hCaptcha service timeout → fallback behavior
- [x] Test hCaptcha service down → fallback behavior
- [x] Test CAPTCHA disabled (HCAPTCHA_ENABLED=false) → registration succeeds
- [x] Test IP validation (CAPTCHA response includes IP)
- [x] Test error message clarity
- [x] Test CAPTCHA token reuse prevention (tokens are single-use)

**VERIFICATION**:
```bash
# Run tests with coverage
pytest --cov=backend/app/services/captcha_service --cov-report=term-missing
pytest --cov=backend/app/api/v1/auth --cov-report=term-missing

# Must be ≥ 85%
```

---

### 3.7 Security Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Secret key from environment (NEVER hardcoded)
  ```python
  secret = settings.HCAPTCHA_SECRET_KEY  # From environment
  ```

- [x] Secret key never exposed to frontend
  ```bash
  # Verify secret not in frontend
  rg "HCAPTCHA_SECRET" frontend/
  # Should return ZERO results
  ```

- [x] CAPTCHA token verified server-side (not just client-side)
  ```python
  # Backend MUST call hCaptcha API to verify token
  response = await client.post(HCAPTCHA_VERIFY_URL, data={"secret": ..., "response": token})
  ```

- [x] CAPTCHA tokens single-use (cannot be reused)
  - hCaptcha handles this automatically (tokens expire after verification)

- [x] No CAPTCHA tokens in logs
  ```python
  # DO NOT log full token
  logger.info("captcha_verified")  # Good

  # DO log token hash for debugging
  logger.info("captcha_verified", token_hash=hash(token))  # Good

  # NEVER log full token
  logger.info("captcha_verified", token=token)  # BAD!
  ```

- [x] Run security scan: `bandit -r backend/app/`

**VERIFICATION**:
```bash
# Run Bandit
bandit -r backend/app/ -ll

# Verify no hardcoded keys
rg "0x00000|10000000-ffff" backend/app/

# Verify secret not in frontend
rg "HCAPTCHA_SECRET" frontend/
```

---

## 4. Implementation Workflow

Follow this workflow step-by-step:

### Step 1: Create hCaptcha Account (CRITICAL FIRST STEP)
```bash
# 1. Go to https://dashboard.hcaptcha.com/signup
# 2. Create account and verify email
# 3. Add new site
# 4. Get Site Key and Secret Key
# 5. Store keys in .env (NOT in code)
```

### Step 2: Create Feature Branch
```bash
git checkout -b feature/F023-captcha-signup
```

### Step 3: Backend - Add Configuration
```bash
# Add to backend/app/core/config.py
HCAPTCHA_ENABLED: bool = True
HCAPTCHA_SECRET_KEY: str
HCAPTCHA_VERIFY_URL: str = "https://hcaptcha.com/siteverify"
HCAPTCHA_FALLBACK_ALLOW: bool = True

# Update .env.example (placeholders)
```

### Step 4: Backend - Write Tests (RED Phase)
- Create test file: `backend/tests/unit/services/test_captcha_service.py`
- Create test file: `backend/tests/integration/test_registration_with_captcha.py`
- Write comprehensive test cases (15+ tests)
- Run tests: `pytest -v`
- Verify tests FAIL

### Step 5: Backend - Implement CAPTCHA Service (GREEN Phase)
- Create `backend/app/services/captcha_service.py`
- Implement async verification with httpx
- Add timeout handling (5 seconds)
- Add fallback behavior
- Add logging
- Run tests: `pytest -v`
- Verify tests PASS

### Step 6: Backend - Update Registration Endpoint (GREEN Phase)
- Update `backend/app/schemas/auth.py` (add captcha_token field)
- Update `backend/app/api/v1/auth.py` (verify CAPTCHA before registration)
- Add error handling (400 if CAPTCHA fails)
- Run tests: `pytest -v`
- Verify tests PASS

### Step 7: Frontend - Install Dependencies
```bash
cd frontend
npm install @hcaptcha/react-hcaptcha
```

### Step 8: Frontend - Add CAPTCHA Widget (GREEN Phase)
- Update registration page: `frontend/app/register/page.tsx`
- Add hCaptcha component
- Capture token and include in request
- Disable submit until CAPTCHA completed
- Add error handling

### Step 9: Frontend - Write E2E Tests
- Create test file: `frontend/tests/e2e/registration-captcha.spec.ts`
- Test CAPTCHA widget displayed
- Test registration with CAPTCHA
- Test error handling

### Step 10: Refactor (BLUE Phase)
- Improve code structure
- Add error handling
- Add documentation (docstrings)
- Run tests again: `pytest -v`
- Verify tests still PASS

### Step 11: Accessibility Testing (CRITICAL)
```bash
# Manual testing required:
# 1. Keyboard navigation (Tab, Enter, Escape)
# 2. Screen reader (NVDA, JAWS, VoiceOver)
# 3. Audio CAPTCHA alternative
# 4. Mobile testing (iOS Safari, Chrome Android)
```

### Step 12: Verify Coverage
```bash
pytest --cov=backend --cov-report=term-missing
# Must show ≥ 85% coverage
```

### Step 13: Run Linting & Type Checking
```bash
ruff check backend/
mypy backend/
```

### Step 14: Run Security Scan
```bash
bandit -r backend/app/
# Must show no HIGH or CRITICAL issues
```

### Step 15: Update Documentation
- [x] Update `docs/api-design.md` (add captcha_token to registration schema)
- [x] Update `.env.example` (hCaptcha configuration)
- [x] Update privacy policy (mention CAPTCHA usage)

### Step 16: Commit Code
```bash
git add .
git commit -m "Implement F023: CAPTCHA on Signup

- Add hCaptcha integration on backend
- Add CAPTCHA widget to registration page
- Implement server-side token verification
- Add fallback behavior (hCaptcha service down)
- Add timeout handling (5 seconds)
- Add accessibility support (keyboard, screen reader)
- Add tests with 85%+ coverage
- Update API documentation
- Add hCaptcha configuration"
```

---

## 5. Code Quality Standards

Follow PodForger coding guidelines from `CLAUDE.md`:

### Python/Backend Standards
- **Type hints required**: All function parameters and return types
- **Async/await**: Use async functions for HTTP calls (httpx)
- **Error handling**: Use try/except, raise specific exceptions
- **Logging**: Use structlog for all logging
- **Naming**: snake_case for functions/variables, PascalCase for classes
- **Docstrings**: Google-style docstrings for all public functions

### TypeScript/Frontend Standards
- **Type safety**: Define interfaces for all data structures
- **Async/await**: Use async functions for API calls
- **Error handling**: Use try/catch, show user-friendly errors
- **Component structure**: Functional components with hooks
- **Naming**: camelCase for functions/variables, PascalCase for components

---

## 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Hardcode hCaptcha keys in code (use environment variables)
- Expose secret key to frontend (CRITICAL security issue)
- Skip server-side verification (client-side only is insecure)
- Use synchronous HTTP calls (must use async httpx)
- Skip timeout handling (CAPTCHA API can hang)
- Skip fallback behavior (service down = app broken)
- Skip accessibility testing (keyboard, screen reader)
- Log full CAPTCHA tokens (privacy/security risk)
- Allow CAPTCHA token reuse
- Skip tests

---

## 7. Implementation Report

When implementation is complete, create an implementation report:

**File**: `docs/reports/F023-implementation-report.md`
**Template**: Use `docs/reports/template/Implementation-Report-Template.md`

**Report Must Include**:
- What was implemented (summary)
- hCaptcha account created (site key obtained)
- Server-side verification working (tested)
- Frontend widget working (tested)
- Fallback behavior verified (hCaptcha service down simulated)
- Accessibility tested (keyboard, screen reader, audio CAPTCHA)
- Test coverage achieved
- Any decisions made during implementation
- Any blockers or challenges encountered
- Deviations from design document (if any)

---

## 8. Output Deliverables

When you complete implementation, you must deliver:

1. **Working Code**:
   - CAPTCHA service (`backend/app/services/captcha_service.py`)
   - Registration schema updated (captcha_token field)
   - Registration endpoint updated (CAPTCHA verification)
   - Frontend CAPTCHA widget on registration page
   - Error handling for CAPTCHA failures

2. **Documentation Updates**:
   - Updated `docs/api-design.md` (captcha_token in registration)
   - Updated `.env.example` (hCaptcha configuration)
   - Updated privacy policy (mention CAPTCHA usage)

3. **Test Results**:
   - Backend tests passing (85%+ coverage)
   - Frontend E2E tests passing
   - Accessibility tested (keyboard, screen reader)
   - Mobile tested (iOS, Android)

4. **Implementation Report**:
   - File: `docs/reports/F023-implementation-report.md`
   - Documents what was built and decisions made

5. **Verification Results**:
   - Test results: `pytest --cov` output
   - Linting results: `ruff check` output
   - Security scan: `bandit` output
   - Accessibility test results

---

## 9. Success Criteria

Your implementation is successful if:

✅ **All tests pass** (100% pass rate)
✅ **Test coverage ≥ 85%**
✅ **No linting errors** (ruff, mypy clean)
✅ **No security issues** (bandit clean)
✅ **hCaptcha account created** (site key obtained)
✅ **CAPTCHA widget displayed** on registration page
✅ **Server-side verification** working
✅ **Secret key from environment** (not hardcoded)
✅ **Secret key NOT in frontend**
✅ **Fallback behavior** working (service down tested)
✅ **Accessibility tested** (keyboard, screen reader, audio)
✅ **Mobile tested** (iOS, Android)
✅ **API documentation updated**
✅ **Implementation report complete**

---

## 10. If You Get Stuck

If you encounter blockers:

1. **hCaptcha Account Issues**:
   - Use test keys for development (hCaptcha provides test keys)
   - Check hCaptcha dashboard for account status
   - Verify email confirmed

2. **CAPTCHA Verification Failing**:
   - Check secret key is correct
   - Verify CAPTCHA_VERIFY_URL correct
   - Check network connectivity
   - Look at hCaptcha API response for error codes

3. **Frontend Widget Not Loading**:
   - Check site key is correct
   - Verify environment variable name (NEXT_PUBLIC_HCAPTCHA_SITE_KEY)
   - Check browser console for errors
   - Verify hCaptcha script loaded

4. **Accessibility Issues**:
   - Test with real screen reader (NVDA free on Windows)
   - Check hCaptcha accessibility documentation
   - Verify ARIA labels present

5. **Document the blocker** in implementation report
6. **Describe what you tried** to resolve it
7. **Ask specific questions** about the blocker
8. **Do not leave broken code** - ensure tests pass for what IS implemented
9. **Mark incomplete parts clearly** in the report

---

## Summary

**Your Task**: Implement F023 CAPTCHA on Signup following TDD (RED-GREEN-REFACTOR)

**Critical Requirements**:
- ✅ hCaptcha account created and keys obtained
- ✅ Server-side CAPTCHA verification (not client-side only)
- ✅ Secret key from environment (NEVER hardcoded)
- ✅ Secret key NOT exposed to frontend
- ✅ Fallback behavior (service down handled gracefully)
- ✅ Timeout handling (5 seconds)
- ✅ Accessibility tested (keyboard, screen reader, audio)
- ✅ Mobile tested (iOS, Android)
- ✅ Tests before code (TDD)
- ✅ 85%+ test coverage
- ✅ API documentation updated
- ✅ Implementation report

**Success = CAPTCHA working + Accessible + Tests pass + All checklists complete**

Good luck! 🚀

---

**Prompt End**
