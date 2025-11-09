# Implementation Prompt: F044-Part1 - YouTube Integration: Database Schema & OAuth Foundation

**Feature ID**: F044-Part1
**Design Document**: `docs/design/F044-Part1-Database-OAuth.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Developer Agent** tasked with implementing the following feature for PodForger:

**Feature**: YouTube Integration Part 1 - Database Schema & OAuth Foundation
**Design Document**: `docs/design/F044-Part1-Database-OAuth.md`

Your mission is to implement the foundational database layer and YouTube OAuth 2.0 authentication system following **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F044-Part1-Database-OAuth.md`

**Required Reading**:
- [ ] Design document (every section) - F044-Part1-Database-OAuth.md
- [ ] `CLAUDE.md` (PodForger coding guidelines)
- [ ] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [ ] `docs/db_datamodel.md` (current database schema)
- [ ] `docs/api-design.md` (current API patterns)

**Verify Understanding**:
- What is Part 1 trying to achieve? (Database layer + OAuth for YouTube)
- What modules are affected? (Backend, Database)
- What are the acceptance criteria? (OAuth working, tokens encrypted, database schema correct)
- What are the critical verification points? (Migration works, token encryption, CSRF protection)

---

### 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code:

#### 🔴 RED Phase: Write Failing Tests First
```python
# Example: Write test BEFORE implementation
@pytest.mark.asyncio
async def test_generate_oauth_url_includes_youtube_scopes():
    """Test that OAuth URL includes required YouTube scopes"""
    service = YouTubeOAuthService(db, encryption_service)

    result = service.generate_oauth_url(user_id=123)

    assert "youtube.upload" in result["authUrl"]
    assert "youtube.readonly" in result["authUrl"]
    assert "state" in result
```

**Rules**:
- Write tests FIRST, implementation AFTER
- Test should FAIL initially (proves you're testing something)
- Run test: `pytest tests/unit/services/test_youtube_oauth_service.py::test_generate_oauth_url_includes_youtube_scopes -v`
- Verify test fails with expected error (function doesn't exist yet)

---

#### 🟢 GREEN Phase: Write Minimal Code to Pass
```python
# Minimal implementation to make test pass
class YouTubeOAuthService:
    def generate_oauth_url(self, user_id: int) -> dict:
        return {
            "authUrl": "https://accounts.google.com/o/oauth2/v2/auth?scope=youtube.upload youtube.readonly",
            "state": "test_state"
        }
```

**Rules**:
- Write ONLY enough code to make tests pass
- No extra features, no premature optimization
- Run test: `pytest tests/unit/services/test_youtube_oauth_service.py -v`
- Verify test passes

---

#### 🔵 REFACTOR Phase: Improve Code Quality
```python
# Refactored implementation with CSRF protection, proper URL building
class YouTubeOAuthService:
    def generate_oauth_url(self, user_id: int) -> dict:
        """Generate YouTube OAuth URL with CSRF protection"""
        state = self._generate_state_token(user_id)
        scopes = [
            "https://www.googleapis.com/auth/youtube.upload",
            "https://www.googleapis.com/auth/youtube.readonly"
        ]
        auth_url = (
            f"https://accounts.google.com/o/oauth2/v2/auth?"
            f"client_id={self.client_id}&"
            f"redirect_uri={self.redirect_uri}&"
            f"response_type=code&"
            f"scope={' '.join(scopes)}&"
            f"state={state}&"
            f"access_type=offline&"
            f"prompt=consent"
        )
        return {"authUrl": auth_url, "state": state}
```

**Rules**:
- Improve structure, naming, error handling
- Tests must STILL pass after refactoring
- Extract functions, reduce duplication
- Add documentation (docstrings)

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 Database Changes Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Create Alembic migration: `backend/alembic/versions/2025_11_09_1400_f044_part1_add_youtube_integration.py`
  - File name format: `YYYY_MM_DD_HHMM_f044_part1_description.py`
  - Complete `upgrade()` function:
    - CREATE TABLE youtube_channels (all columns, indexes, constraints)
    - ALTER TABLE episodes ADD youtube columns (3 new columns)
    - CREATE indexes on youtube_channels and episodes
  - Complete `downgrade()` function (for rollback):
    - DROP indexes
    - ALTER TABLE episodes DROP youtube columns
    - DROP TABLE youtube_channels
- [ ] Test migration: `cd backend && alembic upgrade head`
- [ ] Test rollback: `alembic downgrade -1`
- [ ] Verify: `alembic current` shows correct version
- [ ] Update `docs/db_datamodel.md`:
  - Update table count in header (+1 table)
  - Add section for `youtube_channels` table (all fields, indexes, foreign keys)
  - Update `episodes` table section (add 3 new columns)
  - Update indexes section (3 new indexes)
  - Update foreign keys section (youtube_channels.user_id → users.id)
  - Update "Referenced By" for users table
- [ ] Update test database:
  - Modify `backend/tests/conftest.py` to include youtube_channels fixtures
  - Create factory function for test YouTube connections
  - Verify tests run against new schema
- [ ] Create seed data:
  - Create file: `database/seed/F044_part1_youtube_config_seed.sql`
  - Add YouTube configuration to podforger_config table
  - Use idempotent pattern (ON CONFLICT DO UPDATE)
  - Test seed file: `psql -d podforger_test < database/seed/F044_part1_youtube_config_seed.sql`
  - Run twice to verify idempotency

**VERIFICATION**:
```bash
# Test migration
cd backend
alembic upgrade head
alembic current  # Should show new version

# Test rollback
alembic downgrade -1
alembic current  # Should show previous version

# Re-upgrade
alembic upgrade head

# Verify docs updated
git diff docs/db_datamodel.md  # Should show youtube_channels and episodes updates
```

---

#### 3.2 API Endpoint Alignment Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Document endpoints in `docs/api-design.md` BEFORE coding
  - GET /api/v1/youtube/connect (OAuth initiate)
  - GET /api/v1/youtube/callback (OAuth callback)
  - GET /api/v1/youtube/channel (Get connected channel)
  - DELETE /api/v1/youtube/channel (Disconnect)
- [ ] Ensure Backend URL exactly matches Frontend URL (Part 3 will use these)
- [ ] Document request/response schemas
- [ ] Document authentication requirements (JWT required except callback)
- [ ] Document error responses (401, 404, 409, etc.)
- [ ] Add examples of OAuth flow

**VERIFICATION**:
```bash
# Search backend endpoints after implementation
rg "@router\.(get|post|delete)" backend/app/api/v1/youtube.py

# Verify docs updated
git diff docs/api-design.md  # Should show 4 new YouTube endpoints
```

---

#### 3.3 Seed Data Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Create seed SQL file: `database/seed/F044_part1_youtube_config_seed.sql`
- [ ] Use idempotent SQL (ON CONFLICT DO UPDATE)
- [ ] Insert YouTube configuration into podforger_config:
  - youtube_oauth_enabled (default: false)
  - youtube_client_id (empty, set via env)
  - youtube_client_secret (empty, set via env)
  - youtube_redirect_uri (http://localhost:8000/api/v1/youtube/callback)
  - youtube_upload_quota_limit (10000)
  - youtube_max_video_size_mb (256)
- [ ] Test seed file: `psql -d podforger_test < database/seed/F044_part1_youtube_config_seed.sql`
- [ ] Run seed file twice to verify idempotency (no errors on second run)
- [ ] Commit seed file to git

**Example Idempotent Seed**:
```sql
INSERT INTO podforger_config (config_key, config_value, description)
VALUES
  ('youtube_oauth_enabled', 'false', 'Enable YouTube OAuth integration'),
  ('youtube_client_id', '', 'YouTube OAuth client ID')
ON CONFLICT (config_key) DO UPDATE
  SET config_value = EXCLUDED.config_value,
      description = EXCLUDED.description;
```

---

#### 3.4 Test Coverage Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Achieve ≥ 85% test coverage
- [ ] Write 30+ unit tests (see design doc Section 5.1)
- [ ] Write 15+ integration tests (see design doc Section 5.2)
- [ ] Test happy path (OAuth flow works end-to-end)
- [ ] Test error cases (invalid code, expired state, token refresh failure)
- [ ] Test edge cases (no channel connected, duplicate channel, user deleted CASCADE)
- [ ] Test security (CSRF protection, token encryption, no token exposure)
- [ ] No skipped tests (unless explicitly justified in comments)

**VERIFICATION**:
```bash
# Run tests with coverage
pytest --cov=backend/app --cov-report=term-missing --cov-report=html

# Check coverage percentage (must be ≥ 85%)
# Open htmlcov/index.html to see detailed coverage
```

**Key Test Files to Create**:
- `backend/tests/unit/services/test_youtube_oauth_service.py` (30+ tests)
- `backend/tests/unit/services/test_token_encryption_service.py` (10+ tests)
- `backend/tests/integration/test_youtube_oauth_flow.py` (15+ tests)
- `backend/tests/unit/api/test_youtube_endpoints.py` (20+ tests)

---

#### 3.5 Security Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Use SQLAlchemy ORM for all queries (prevent SQL injection)
- [ ] Encrypt access_token and refresh_token using Fernet
- [ ] Never expose tokens in API responses (return channel info only)
- [ ] Validate OAuth state token (CSRF protection)
- [ ] Use HTTPS redirect URI in production (HTTP for local dev only)
- [ ] Store YouTube client_id and client_secret in environment variables
- [ ] Store encryption key (ENCRYPTION_KEY) in environment variables
- [ ] Run security scan: `bandit -r backend/app/`
- [ ] No hardcoded secrets in code

**Token Encryption Example**:
```python
from cryptography.fernet import Fernet

class TokenEncryptionService:
    def __init__(self, encryption_key: str):
        self.fernet = Fernet(encryption_key.encode())

    def encrypt_token(self, token: str) -> str:
        encrypted = self.fernet.encrypt(token.encode())
        return base64.b64encode(encrypted).decode()

    def decrypt_token(self, encrypted_token: str) -> str:
        encrypted = base64.b64decode(encrypted_token.encode())
        return self.fernet.decrypt(encrypted).decode()
```

**VERIFICATION**:
```bash
# Run security scanner
bandit -r backend/app/ -ll  # Show HIGH and CRITICAL only

# Expected result: No HIGH or CRITICAL issues
```

---

### 4. Implementation Workflow

Follow this workflow step-by-step:

#### Step 1: Create Feature Branch
```bash
git checkout main
git pull
git checkout -b feature/F044-part1-youtube-oauth
```

#### Step 2: Create Database Migration (RED Phase)
```bash
cd backend
alembic revision -m "F044-Part1: Add YouTube integration tables"
# Edit the generated file in alembic/versions/
# Add upgrade() and downgrade() logic
```

#### Step 3: Write Model Tests (RED Phase)
- Create `backend/tests/unit/models/test_youtube_channel.py`
- Write tests for YouTubeChannel model (fields, relationships, constraints)
- Run tests: `pytest -v` - Tests should FAIL (model doesn't exist)

#### Step 4: Create Models (GREEN Phase)
- Create `backend/app/models/youtube_channel.py`
- Define YouTubeChannel SQLAlchemy model
- Update `backend/app/models/__init__.py` to import YouTubeChannel
- Run migration: `alembic upgrade head`
- Run tests: `pytest -v` - Tests should PASS

#### Step 5: Write Service Tests (RED Phase)
- Create `backend/tests/unit/services/test_youtube_oauth_service.py`
- Write tests for OAuth URL generation, token exchange, storage, refresh
- Create `backend/tests/unit/services/test_token_encryption_service.py`
- Write tests for token encryption/decryption
- Run tests: `pytest -v` - Tests should FAIL (services don't exist)

#### Step 6: Implement Services (GREEN Phase)
- Create `backend/app/services/token_encryption_service.py`
- Implement Fernet encryption/decryption
- Create `backend/app/services/youtube_oauth_service.py`
- Implement OAuth flow methods (minimal code to pass tests)
- Run tests: `pytest -v` - Tests should PASS

#### Step 7: Refactor Services (BLUE Phase)
- Add error handling
- Add docstrings (Google style)
- Add logging (structlog)
- Improve code structure
- Run tests again: `pytest -v` - Tests should still PASS

#### Step 8: Write API Tests (RED Phase)
- Create `backend/tests/unit/api/test_youtube_endpoints.py`
- Write tests for all 4 endpoints
- Create `backend/tests/integration/test_youtube_oauth_flow.py`
- Write end-to-end OAuth flow tests
- Run tests: `pytest -v` - Tests should FAIL (endpoints don't exist)

#### Step 9: Implement API Endpoints (GREEN Phase)
- Create `backend/app/api/v1/youtube.py`
- Implement all 4 endpoints (connect, callback, get channel, disconnect)
- Create `backend/app/schemas/youtube.py` (Pydantic schemas)
- Run tests: `pytest -v` - Tests should PASS

#### Step 10: Verify Coverage
```bash
pytest --cov=backend/app --cov-report=term-missing --cov-report=html
# Check that coverage ≥ 85%
```

#### Step 11: Run Linting & Type Checking
```bash
ruff check backend/
mypy backend/app/
# Fix any errors
```

#### Step 12: Run Security Scan
```bash
bandit -r backend/app/
# Must show no HIGH or CRITICAL issues
```

#### Step 13: Create Seed Data
```bash
# Create database/seed/F044_part1_youtube_config_seed.sql
# Test seed file
psql -d podforger_test < database/seed/F044_part1_youtube_config_seed.sql
# Run again to verify idempotency
psql -d podforger_test < database/seed/F044_part1_youtube_config_seed.sql
```

#### Step 14: Update Documentation
- [ ] Update `docs/db_datamodel.md` with youtube_channels table
- [ ] Update `docs/db_datamodel.md` with episodes new columns
- [ ] Update `docs/api-design.md` with YouTube endpoints
- [ ] Update `.env.example` with YouTube environment variables

#### Step 15: Commit Code
```bash
git add .
git commit -m "Implement F044-Part1: YouTube OAuth Foundation

- Add youtube_channels table with encrypted token storage
- Add YouTube columns to episodes table
- Implement YouTubeOAuthService with OAuth 2.0 flow
- Implement TokenEncryptionService with Fernet
- Add 4 YouTube API endpoints (connect, callback, get, disconnect)
- Add 30+ unit tests and 15+ integration tests
- Coverage: 90%+ (exceeds 85% target)
- Update docs/db_datamodel.md with new schema
- Update docs/api-design.md with YouTube endpoints
- Create YouTube config seed data

Tests: All passing (100%)
Security: Bandit scan clean
Linting: Ruff and MyPy clean"
```

---

### 5. Code Quality Standards

Follow PodForger coding guidelines from `CLAUDE.md`:

#### Python/Backend Standards
- **Type hints required**: All function parameters and return types
- **Async/await**: Use async functions for I/O operations (database, HTTP)
- **Error handling**: Use try/except, raise specific exceptions (HTTPException)
- **Logging**: Use structlog for all logging
- **Naming**: snake_case for functions/variables, PascalCase for classes
- **Docstrings**: Google-style docstrings for all public functions

**Example Service Method**:
```python
async def exchange_code_for_tokens(
    self,
    code: str
) -> Dict[str, any]:
    """
    Exchange authorization code for access/refresh tokens.

    Args:
        code: Authorization code from OAuth callback

    Returns:
        Dict with access_token, refresh_token, expires_in

    Raises:
        HTTPException: If token exchange fails

    Example:
        >>> service = YouTubeOAuthService(db, encryption)
        >>> tokens = await service.exchange_code_for_tokens("auth_code_123")
        >>> print(tokens["access_token"])
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "code": code,
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "redirect_uri": self.redirect_uri,
                    "grant_type": "authorization_code"
                },
                timeout=10.0
            )

            if response.status_code != 200:
                logger.error("Token exchange failed", status_code=response.status_code)
                raise HTTPException(
                    status_code=400,
                    detail="Failed to exchange authorization code for tokens"
                )

            return response.json()

    except httpx.TimeoutException:
        logger.error("Token exchange timeout")
        raise HTTPException(status_code=504, detail="Google OAuth service timeout")
    except Exception as e:
        logger.error("Token exchange error", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")
```

---

### 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests
- Write implementation before tests
- Commit broken code (tests failing)
- Leave TODO comments in production code
- Hardcode YouTube client_id or client_secret in code
- Hardcode encryption key in code
- Store tokens in plaintext (must be encrypted)
- Expose tokens in API responses
- Log tokens (access_token, refresh_token)
- Skip database migration for schema changes
- Create endpoints without documenting in `docs/api-design.md`
- Modify database without updating `docs/db_datamodel.md`
- Use string interpolation for SQL queries (SQL injection risk)

---

### 7. Implementation Report

When implementation is complete, create an implementation report:

**File**: `docs/reports/F044-Part1-implementation-report.md`
**Template**: Use `docs/reports/template/Implementation-Report-Template.md`

**Report Must Include**:
- What was implemented (summary)
- Files created/modified
- Database changes made (migration details)
- API endpoints added (4 endpoints)
- Test coverage achieved (percentage)
- Any decisions made during implementation
- Any blockers or challenges encountered
- Deviations from design document (if any)
- Environment variables required
- Seed data created

---

### 8. Output Deliverables

When you complete implementation, you must deliver:

1. **Working Code**:
   - `backend/app/models/youtube_channel.py` (new)
   - `backend/app/schemas/youtube.py` (new)
   - `backend/app/services/youtube_oauth_service.py` (new)
   - `backend/app/services/token_encryption_service.py` (new)
   - `backend/app/api/v1/youtube.py` (new)
   - `backend/app/core/config.py` (modified - add YouTube settings)
   - `backend/alembic/versions/2025_11_09_1400_f044_part1_*.py` (migration)
   - `database/seed/F044_part1_youtube_config_seed.sql` (new)
   - All test files (unit + integration)

2. **Documentation Updates**:
   - Updated `docs/db_datamodel.md` (youtube_channels table, episodes columns)
   - Updated `docs/api-design.md` (4 YouTube endpoints)
   - Updated `.env.example` (YouTube environment variables)

3. **Implementation Report**:
   - File: `docs/reports/F044-Part1-implementation-report.md`
   - Documents what was built and decisions made

4. **Verification Results**:
   - Test results: `pytest --cov` output (≥85% coverage)
   - Linting results: `ruff check` output (clean)
   - Type checking: `mypy` output (clean)
   - Security scan: `bandit` output (clean)
   - Migration test results (upgrade + downgrade successful)

---

### 9. Success Criteria

Your implementation is successful if:

✅ **All tests pass** (100% pass rate)
✅ **Test coverage ≥ 85%** (target: 90%+)
✅ **No linting errors** (ruff, mypy clean)
✅ **No security issues** (bandit clean)
✅ **Database migration works** (upgrade + downgrade tested)
✅ **API endpoints documented** in docs/api-design.md
✅ **DB schema documented** in docs/db_datamodel.md
✅ **Seed data created** and tested (idempotent)
✅ **OAuth flow works** (connect, callback, get channel, disconnect)
✅ **Tokens encrypted** at rest (Fernet encryption)
✅ **CSRF protection** (state token validation)
✅ **Implementation report complete**

---

### 10. If You Get Stuck

If you encounter blockers:

1. **Document the blocker** in implementation report
2. **Describe what you tried** to resolve it
3. **Ask specific questions** about the blocker
4. **Do not leave broken code** - ensure tests pass for what IS implemented
5. **Mark incomplete parts clearly** in the report

**Common Blockers**:
- YouTube API credentials not available for testing → Use mocks for all Google API calls
- Encryption key generation unclear → Use `Fernet.generate_key()` to create one
- OAuth redirect URI not working locally → Ensure http://localhost:8000/api/v1/youtube/callback
- Token refresh failing → Check Google OAuth documentation for refresh_token grant

---

## Summary

**Your Task**: Implement F044-Part1 (YouTube OAuth Foundation) following TDD (RED-GREEN-REFACTOR)

**Critical Requirements**:
- ✅ Tests before code (TDD)
- ✅ 85%+ test coverage (30+ unit tests, 15+ integration tests)
- ✅ Database migration + docs (youtube_channels table, episodes columns)
- ✅ API documentation (4 endpoints in docs/api-design.md)
- ✅ Seed data (YouTube config in podforger_config)
- ✅ Token encryption (Fernet, never expose tokens)
- ✅ CSRF protection (OAuth state token)
- ✅ Security scan clean (no HIGH/CRITICAL issues)
- ✅ Implementation report

**Success = All tests pass + All checklists complete + OAuth works end-to-end**

Good luck! 🚀

---

**Prompt End**
