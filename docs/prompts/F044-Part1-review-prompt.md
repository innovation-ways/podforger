# Code Review Prompt: F044-Part1 - YouTube Integration: Database Schema & OAuth Foundation

**Feature ID**: F044-Part1
**Design Document**: `docs/design/F044-Part1-Database-OAuth.md`
**Implementation Report**: `docs/reports/F044-Part1-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the implementation of:

**Feature**: YouTube Integration Part 1 - Database Schema & OAuth Foundation
**Design Document**: `docs/design/F044-Part1-Database-OAuth.md`

Your mission is to thoroughly review the implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read these documents completely:

**Required Reading**:
- [ ] Design document: `docs/design/F044-Part1-Database-OAuth.md`
- [ ] Implementation report: `docs/reports/F044-Part1-implementation-report.md`
- [ ] `docs/AI_DEVELOPMENT_GUIDELINE.md` (review standards)
- [ ] `CLAUDE.md` (PodForger coding guidelines)
- [ ] `docs/db_datamodel.md` (verify updates made)
- [ ] `docs/api-design.md` (verify updates made)

**Understand**:
- What was supposed to be implemented? (YouTube OAuth + database schema)
- What was actually implemented (per implementation report)?
- What are the critical verification points? (Migration works, tokens encrypted, CSRF protection, API endpoints match design)
- What are the acceptance criteria? (OAuth flow works, 85%+ coverage, tokens never exposed)

---

### 2. Review Process

You will review the code in **6 stages**, each with specific checklists and verification steps:

```
Stage 1: Database Changes Verification ⚠️ CRITICAL
Stage 2: API Endpoint Alignment ⚠️ CRITICAL
Stage 3: TDD Compliance ⚠️ CRITICAL
Stage 4: Security Review ⚠️ HIGH (especially token encryption)
Stage 5: Code Quality Review 📊 MEDIUM
Stage 6: Performance Review 📊 MEDIUM
```

For each stage, you will:
1. Run verification commands
2. Check against checklists
3. Document findings with severity levels
4. Make PASS/FAIL determination

---

## Stage 1: Database Changes Verification ⚠️ CRITICAL

### 1.1 Check If Database Changes Were Expected

**Question**: Does the design document (Section 2) indicate database schema changes?

- [x] **YES** - Database changes expected (youtube_channels table + episodes columns) → Proceed with verification below

---

### 1.2 Alembic Migration Verification

**Commands to Run**:
```bash
# List recent migrations
ls -la backend/alembic/versions/ | tail -5

# Check current migration status
cd backend && alembic current

# View migration content
cat backend/alembic/versions/2025_11_09_*_f044_part1*.py | head -100
```

**Checklist**:
- [ ] Migration file exists in `backend/alembic/versions/`
- [ ] Migration file named: `2025_11_09_HHMM_f044_part1_add_youtube_integration.py`
- [ ] Migration has descriptive name (not generic)
- [ ] `upgrade()` function is complete:
  - [ ] CREATE TABLE youtube_channels (9 columns)
  - [ ] CREATE INDEX idx_youtube_channels_user_id
  - [ ] CREATE INDEX idx_youtube_channels_channel_id
  - [ ] ALTER TABLE episodes ADD COLUMN youtube_video_id
  - [ ] ALTER TABLE episodes ADD COLUMN youtube_url
  - [ ] ALTER TABLE episodes ADD COLUMN youtube_uploaded_at
  - [ ] CREATE INDEX idx_episodes_youtube_video_id (partial index with WHERE clause)
- [ ] `downgrade()` function is complete (not just `pass`):
  - [ ] DROP INDEX idx_episodes_youtube_video_id
  - [ ] DROP INDEX idx_youtube_channels_channel_id
  - [ ] DROP INDEX idx_youtube_channels_user_id
  - [ ] ALTER TABLE episodes DROP COLUMN youtube_uploaded_at
  - [ ] ALTER TABLE episodes DROP COLUMN youtube_url
  - [ ] ALTER TABLE episodes DROP COLUMN youtube_video_id
  - [ ] DROP TABLE youtube_channels
- [ ] Migration matches design document schema changes exactly

**Critical Issues** (FAIL if any found):
- ❌ **Migration file does not exist**
- ❌ **Migration `downgrade()` is empty or just `pass`**
- ❌ **Migration `upgrade()` doesn't create youtube_channels table**
- ❌ **Migration `upgrade()` doesn't add episodes YouTube columns**
- ❌ **Migration missing indexes**
- ❌ **Migration missing UNIQUE constraint on user_id**
- ❌ **Migration missing ON DELETE CASCADE for user_id foreign key**

---

### 1.3 Migration Testing Verification

**Commands to Run**:
```bash
# Test upgrade
cd backend
alembic upgrade head

# Check current version
alembic current

# Verify youtube_channels table exists
psql -d podforger_test -c "\d youtube_channels"

# Verify episodes columns added
psql -d podforger_test -c "\d episodes" | grep youtube

# Test downgrade (rollback)
alembic downgrade -1

# Verify youtube_channels table removed
psql -d podforger_test -c "\d youtube_channels"  # Should show "does not exist"

# Verify episodes columns removed
psql -d podforger_test -c "\d episodes" | grep youtube  # Should show nothing

# Upgrade again
alembic upgrade head
```

**Checklist**:
- [ ] `alembic upgrade head` executes without errors
- [ ] youtube_channels table exists after upgrade
- [ ] episodes table has 3 new YouTube columns after upgrade
- [ ] All indexes created successfully
- [ ] `alembic downgrade -1` executes without errors (rollback works)
- [ ] youtube_channels table removed after rollback
- [ ] episodes YouTube columns removed after rollback
- [ ] No orphaned tables or columns after rollback

**Critical Issues** (FAIL if any found):
- ❌ **Migration upgrade fails with error**
- ❌ **Migration downgrade fails (rollback broken)**
- ❌ **youtube_channels table not created**
- ❌ **episodes columns not added**

---

### 1.4 docs/db_datamodel.md Update Verification

**Commands to Run**:
```bash
# Check if db_datamodel.md was modified
git diff docs/db_datamodel.md

# Search for youtube_channels documentation
rg "youtube_channels" docs/db_datamodel.md

# Search for episodes YouTube columns
rg "youtube_video_id|youtube_url|youtube_uploaded_at" docs/db_datamodel.md
```

**Checklist**:
- [ ] `docs/db_datamodel.md` has been modified (in git diff)
- [ ] Table count in header updated (should increase by 1 for youtube_channels)
- [ ] New table `youtube_channels` documented with:
  - [ ] All 9 fields with types, nullability, defaults
  - [ ] Indexes documented (idx_youtube_channels_user_id, idx_youtube_channels_channel_id)
  - [ ] Foreign key documented (user_id → users.id ON DELETE CASCADE)
  - [ ] UNIQUE constraint documented (user_id)
  - [ ] "Referenced By" section (should be empty/none)
  - [ ] Security notes (tokens encrypted at rest)
- [ ] Modified table `episodes` documented with:
  - [ ] 3 new fields: youtube_video_id, youtube_url, youtube_uploaded_at
  - [ ] New index: idx_episodes_youtube_video_id
  - [ ] Usage notes (NULL when not uploaded to YouTube)
- [ ] Documentation matches actual migration SQL exactly

**Critical Issues** (FAIL if any found):
- ❌ **Migration exists but `docs/db_datamodel.md` NOT updated**
- ❌ **youtube_channels table not documented**
- ❌ **episodes YouTube columns not documented**
- ❌ **Documentation doesn't match migration SQL**

---

### 1.5 Test Database Update Verification

**Commands to Run**:
```bash
# Run tests to see if they work with new schema
cd backend
pytest -v

# Check for test fixtures
rg "youtube_channel|YouTubeChannel" backend/tests/conftest.py
```

**Checklist**:
- [ ] Tests run successfully against new schema
- [ ] `backend/tests/conftest.py` has YouTubeChannel fixtures
- [ ] Test data factories work with new fields
- [ ] Tests can create test YouTube channels
- [ ] CASCADE delete works (deleting user deletes youtube_channel in tests)

**High Issues** (should fix):
- 🟠 **Tests fail due to schema incompatibility**
- 🟠 **Test fixtures not updated for new schema**

---

### 1.6 Seed Data Verification

**Question**: Does design doc (Section 4) indicate seed data is needed?

- [x] **YES** - Seed data expected (YouTube config in podforger_config) → Verify below

**Commands to Run**:
```bash
# Check if seed file exists
ls database/seed/F044_part1_*.sql

# Review seed file
cat database/seed/F044_part1_youtube_config_seed.sql

# Test seed file
psql -d podforger_test < database/seed/F044_part1_youtube_config_seed.sql

# Run again to test idempotency
psql -d podforger_test < database/seed/F044_part1_youtube_config_seed.sql

# Verify seed data inserted
psql -d podforger_test -c "SELECT * FROM podforger_config WHERE config_key LIKE 'youtube%';"
```

**Checklist**:
- [ ] Seed SQL file exists: `database/seed/F044_part1_youtube_config_seed.sql`
- [ ] Seed file has descriptive header comment
- [ ] Seed SQL uses idempotent pattern (ON CONFLICT DO UPDATE)
- [ ] Seed file inserts 6 YouTube config values:
  - [ ] youtube_oauth_enabled
  - [ ] youtube_client_id
  - [ ] youtube_client_secret
  - [ ] youtube_redirect_uri
  - [ ] youtube_upload_quota_limit
  - [ ] youtube_max_video_size_mb
- [ ] Seed file tested and works
- [ ] Running seed file twice doesn't cause errors (idempotent)
- [ ] Seed file committed to git

**Critical Issues** (FAIL if any found):
- ❌ **Seed data required but file does not exist**
- ❌ **Seed file not idempotent (fails on second run)**
- ❌ **Seed file missing required config keys**

---

### Stage 1 Summary

**Database Changes Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

---

## Stage 2: API Endpoint Alignment Verification ⚠️ CRITICAL

### 2.1 Check If API Changes Were Expected

**Question**: Does the design document (Section 3) indicate API endpoint changes?

- [x] **YES** - API changes expected (4 YouTube endpoints) → Proceed with verification below

---

### 2.2 Extract Backend Endpoints

**Commands to Run**:
```bash
# Find all YouTube backend API endpoints
cd backend
rg "@router\.(get|post|delete)" app/api/v1/youtube.py --no-heading

# Get detailed endpoint info
rg "@router\.(get|post|delete)\(" app/api/v1/youtube.py -A 1
```

**Document All Endpoints**:
Create a table of all backend YouTube endpoints:

| Method | Backend URL | File Location |
|--------|-------------|---------------|
| GET | /api/v1/youtube/connect | app/api/v1/youtube.py:XX |
| GET | /api/v1/youtube/callback | app/api/v1/youtube.py:XX |
| GET | /api/v1/youtube/channel | app/api/v1/youtube.py:XX |
| DELETE | /api/v1/youtube/channel | app/api/v1/youtube.py:XX |

**Checklist**:
- [ ] 4 endpoints exist (connect, callback, get channel, disconnect)
- [ ] Endpoint URLs match design document exactly
- [ ] All endpoints in single router file (app/api/v1/youtube.py)

**Critical Issues** (FAIL if any found):
- ❌ **Expected endpoint missing (< 4 endpoints found)**
- ❌ **Endpoint URL doesn't match design doc**

---

### 2.3 API Documentation Verification

**Commands to Run**:
```bash
# Check if api-design.md was updated
git diff docs/api-design.md

# Search for YouTube endpoints in docs
rg "/api/v1/youtube" docs/api-design.md
```

**Checklist**:
- [ ] `docs/api-design.md` has been modified (in git diff)
- [ ] All 4 YouTube endpoints documented
- [ ] Each endpoint documentation includes:
  - [ ] HTTP method and URL
  - [ ] Description
  - [ ] Authentication requirements
  - [ ] Authorization requirements
  - [ ] Request schema (if applicable)
  - [ ] Response schema (success)
  - [ ] Error responses (with status codes)
- [ ] OAuth flow explained (connect → callback → store tokens)
- [ ] Request/response schemas match actual Pydantic schemas

**Critical Issues** (FAIL if any found):
- ❌ **New endpoints exist but NOT documented in `docs/api-design.md`**
- ❌ **Documentation doesn't match actual implementation**

---

### 2.4 Request/Response Schema Validation

**Commands to Run**:
```bash
# Review Pydantic schemas
cat backend/app/schemas/youtube.py
```

**Checklist**:
- [ ] Pydantic schemas exist in `backend/app/schemas/youtube.py`
- [ ] Schemas match design doc Section 3:
  - [ ] OAuthURLResponse (authUrl, state)
  - [ ] YouTubeChannelResponse (channelId, channelTitle, connectedAt, isConnected)
  - [ ] DisconnectResponse (message)
- [ ] Schemas use camelCase for JSON field names (via Field alias)
- [ ] No tokens exposed in response schemas (access_token, refresh_token never returned)

**High Issues** (should fix):
- 🟠 **Response schema doesn't match design doc**
- 🟠 **Tokens exposed in API response (SECURITY RISK)**

---

### Stage 2 Summary

**API Alignment Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

---

## Stage 3: TDD Compliance Verification ⚠️ CRITICAL

### 3.1 Test Existence Verification

**Commands to Run**:
```bash
# Find all test files for YouTube feature
find backend/tests -name "*youtube*.py"

# Count test cases
pytest --collect-only backend/tests/ | grep "test_" | grep youtube | wc -l
```

**Checklist**:
- [ ] Test files exist:
  - [ ] `backend/tests/unit/services/test_youtube_oauth_service.py`
  - [ ] `backend/tests/unit/services/test_token_encryption_service.py`
  - [ ] `backend/tests/unit/api/test_youtube_endpoints.py`
  - [ ] `backend/tests/integration/test_youtube_oauth_flow.py`
- [ ] At least 30 unit tests for YouTubeOAuthService
- [ ] At least 10 unit tests for TokenEncryptionService
- [ ] At least 20 unit tests for API endpoints
- [ ] At least 15 integration tests for OAuth flow
- [ ] Tests cover:
  - [ ] OAuth URL generation
  - [ ] Token exchange
  - [ ] Token storage (encryption)
  - [ ] Token refresh
  - [ ] Channel info retrieval
  - [ ] Disconnect
  - [ ] CSRF protection (state validation)
  - [ ] Error cases (invalid code, expired state, etc.)

**Critical Issues** (FAIL if any found):
- ❌ **No tests exist for implemented code**
- ❌ **< 30 unit tests total (insufficient coverage)**
- ❌ **Tests only cover happy path, no error cases**

---

### 3.2 Test Execution Verification

**Commands to Run**:
```bash
# Run all tests
cd backend
pytest -v

# Check for skipped tests
pytest -v | grep "SKIPPED"

# Check for test failures
pytest -v | grep "FAILED"
```

**Checklist**:
- [ ] All tests pass (100% pass rate)
- [ ] No skipped tests (unless explicitly justified in code comments)
- [ ] No test failures
- [ ] Tests execute quickly (< 60 seconds total for Part 1)

**Critical Issues** (FAIL if any found):
- ❌ **Any tests failing**
- ❌ **Tests skipped without justification**

---

### 3.3 Test Coverage Verification

**Commands to Run**:
```bash
# Run coverage analysis
cd backend
pytest --cov=backend/app --cov-report=term-missing --cov-report=html

# Check overall coverage percentage
pytest --cov=backend/app --cov-report=term | grep "TOTAL"

# Check coverage for YouTube modules specifically
pytest --cov=backend/app/services/youtube_oauth_service --cov=backend/app/api/v1/youtube --cov-report=term-missing
```

**Checklist**:
- [ ] Overall test coverage ≥ 85%
- [ ] YouTube modules coverage ≥ 85%:
  - [ ] youtube_oauth_service.py ≥ 85%
  - [ ] token_encryption_service.py ≥ 85%
  - [ ] youtube.py (API router) ≥ 85%
  - [ ] youtube_channel.py (model) ≥ 85%
- [ ] Critical paths covered:
  - [ ] OAuth flow (connect → callback → store)
  - [ ] Token encryption/decryption
  - [ ] Token refresh when expired
  - [ ] CSRF state validation
  - [ ] Error handling (all exceptions tested)
- [ ] Edge cases covered:
  - [ ] No channel connected (404 responses)
  - [ ] Duplicate channel (UNIQUE constraint)
  - [ ] User deleted (CASCADE delete)
  - [ ] Expired access token (auto-refresh)
  - [ ] Invalid OAuth code (error handling)

**Critical Issues** (FAIL if any found):
- ❌ **Test coverage < 85%**
- ❌ **Critical code paths not tested (OAuth flow, token encryption)**
- ❌ **Error handling not tested**

**Coverage Analysis** (document in review report):
- Overall Coverage: XX%
- YouTubeOAuthService Coverage: XX%
- TokenEncryptionService Coverage: XX%
- YouTube API Router Coverage: XX%
- Uncovered Lines: [List files with uncovered lines]

---

### 3.4 Test Quality Review

**Manual Review**: Read test code for quality

**Commands to Run**:
```bash
# Review test structure
cat backend/tests/unit/services/test_youtube_oauth_service.py | head -50
```

**Checklist**:
- [ ] Tests follow AAA pattern (Arrange, Act, Assert)
- [ ] Tests are isolated (don't depend on each other)
- [ ] Tests use descriptive names:
  - Good: `test_generate_oauth_url_includes_youtube_scopes`
  - Bad: `test_oauth_1`
- [ ] Tests cover happy path AND error cases:
  - [ ] Test token exchange with valid code (happy path)
  - [ ] Test token exchange with invalid code (error case)
- [ ] Mocks used appropriately:
  - [ ] Google OAuth API calls mocked
  - [ ] YouTube API calls mocked
- [ ] No hardcoded values (use fixtures or constants)

**Medium Issues** (can defer):
- 🟡 **Tests don't follow AAA pattern**
- 🟡 **Test names not descriptive**
- 🟡 **Tests not isolated (order-dependent)**

---

### Stage 3 Summary

**TDD Compliance Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**Test Coverage**: XX%

---

## Stage 4: Security Review ⚠️ HIGH

### 4.1 Security Scan

**Commands to Run**:
```bash
# Run Bandit security scanner
cd backend
bandit -r app/ -f json -o bandit_report.json

# Show high/critical issues only
bandit -r app/ -ll
```

**Checklist**:
- [ ] Bandit scan executed
- [ ] No CRITICAL severity issues
- [ ] No HIGH severity issues
- [ ] Medium/Low issues documented and justified (if any)

**Critical Issues** (FAIL if any found):
- ❌ **Bandit reports CRITICAL severity issues**

**High Issues** (should fix):
- 🟠 **Bandit reports HIGH severity issues**

---

### 4.2 Token Encryption Verification

**Manual Review**: Verify tokens are encrypted at rest

**Commands to Run**:
```bash
# Search for token storage logic
rg "access_token|refresh_token" backend/app/services/youtube_oauth_service.py

# Verify encryption service usage
rg "encrypt_token|decrypt_token" backend/app/services/youtube_oauth_service.py

# Check for plaintext token storage
rg "channel\.access_token = (?!.*encrypt)" backend/app/
```

**Checklist**:
- [ ] TokenEncryptionService exists and uses Fernet
- [ ] All access_token values encrypted before database storage
- [ ] All refresh_token values encrypted before database storage
- [ ] Tokens decrypted only when needed (for API calls)
- [ ] Decrypted tokens never stored in database
- [ ] Encryption key loaded from environment variable (ENCRYPTION_KEY)
- [ ] Encryption key never hardcoded in code

**Critical Issues** (FAIL if any found):
- ❌ **Tokens stored in plaintext (not encrypted)**
- ❌ **Encryption key hardcoded in code**
- ❌ **Tokens exposed in API responses**

**Verification**:
```bash
# Check database - tokens should be encrypted gibberish
psql -d podforger_test -c "SELECT access_token FROM youtube_channels LIMIT 1;"
# Should see encrypted string like: "Z0FBQUFBQm5..." NOT "ya29.access_token"
```

---

### 4.3 Token Exposure Prevention

**Manual Review**: Ensure tokens never exposed to clients

**Commands to Run**:
```bash
# Search for token exposure in API responses
rg "access_token|refresh_token" backend/app/api/v1/youtube.py

# Check Pydantic schemas
cat backend/app/schemas/youtube.py | grep -i token
```

**Checklist**:
- [ ] API response schemas do NOT include access_token
- [ ] API response schemas do NOT include refresh_token
- [ ] GET /api/v1/youtube/channel returns only channel_id and channel_title (no tokens)
- [ ] Tokens never logged (check logging statements)

**Critical Issues** (FAIL if any found):
- ❌ **Tokens exposed in API response**
- ❌ **Tokens logged (security risk)**

---

### 4.4 CSRF Protection Verification

**Manual Review**: Verify OAuth state token provides CSRF protection

**Commands to Run**:
```bash
# Check state token generation
rg "generate_state_token|_generate_state" backend/app/services/youtube_oauth_service.py

# Check state token validation in callback
rg "validate.*state|verify.*state" backend/app/api/v1/youtube.py
```

**Checklist**:
- [ ] OAuth state token generated with cryptographically secure randomness
- [ ] State token includes user_id (for user identification)
- [ ] State token includes expiration timestamp (to prevent replay)
- [ ] State token validated in callback endpoint before token exchange
- [ ] Invalid state token returns error (400 Bad Request)

**High Issues** (should fix):
- 🟠 **CSRF protection missing (no state validation)**
- 🟠 **State token not cryptographically secure (weak randomness)**

---

### 4.5 Secrets Management

**Commands to Run**:
```bash
# Search for hardcoded secrets
rg "(client_id|client_secret|encryption_key).*=.*['\"]" backend/ --iglob "!*.md"

# Check environment variable usage
rg "settings\.YOUTUBE_CLIENT_ID|settings\.YOUTUBE_CLIENT_SECRET" backend/app/

# Verify .env not committed
git log --all --full-history -- ".env"
```

**Checklist**:
- [ ] No hardcoded YouTube client_id
- [ ] No hardcoded YouTube client_secret
- [ ] No hardcoded encryption key
- [ ] Secrets loaded from environment variables (settings.YOUTUBE_CLIENT_ID, etc.)
- [ ] `.env` file not committed to git
- [ ] `.env.example` exists with placeholder values

**Critical Issues** (FAIL if any found):
- ❌ **Hardcoded YouTube client_secret in code**
- ❌ **Hardcoded encryption key in code**
- ❌ **`.env` file committed to git**

---

### Stage 4 Summary

**Security Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

---

## Stage 5: Code Quality Review 📊 MEDIUM

### 5.1 Linting

**Commands to Run**:
```bash
# Run Ruff linter
cd backend
ruff check app/

# Run MyPy type checker
mypy app/
```

**Checklist**:
- [ ] Ruff check passes (no errors)
- [ ] MyPy check passes (no errors)
- [ ] Code follows PEP 8 style guidelines
- [ ] Type hints present on all functions

**Medium Issues** (can defer):
- 🟡 **Linting errors found**
- 🟡 **Type hints missing**

---

### 5.2 Code Structure

**Manual Review**: Examine code organization

**Checklist**:
- [ ] Code organized into logical modules:
  - [ ] Models in app/models/youtube_channel.py
  - [ ] Schemas in app/schemas/youtube.py
  - [ ] Services in app/services/youtube_oauth_service.py
  - [ ] API endpoints in app/api/v1/youtube.py
- [ ] Functions are small and focused (< 50 lines ideally)
- [ ] No code duplication
- [ ] Proper separation of concerns (API layer calls service layer, service layer uses models)
- [ ] Clear naming conventions followed (snake_case for functions, PascalCase for classes)

**Medium Issues** (can defer):
- 🟡 **Code duplication found**
- 🟡 **Functions too long (> 100 lines)**
- 🟡 **Poor separation of concerns (API logic in service layer)**

---

### 5.3 Documentation

**Manual Review**: Check code comments and docstrings

**Commands to Run**:
```bash
# Check for docstrings
rg "\"\"\"" backend/app/services/youtube_oauth_service.py | wc -l

# Check for TODO comments
rg "TODO|FIXME" backend/app/
```

**Checklist**:
- [ ] All public functions have docstrings (Google style)
- [ ] Docstrings include:
  - [ ] Description
  - [ ] Args section
  - [ ] Returns section
  - [ ] Raises section (if exceptions)
- [ ] Complex OAuth logic has explanatory comments
- [ ] No commented-out code
- [ ] No TODO comments in production code

**Medium Issues** (can defer):
- 🟡 **Missing docstrings**
- 🟡 **Commented-out code found**
- 🟡 **TODO comments in production code (move to GitHub issues)**

---

### Stage 5 Summary

**Code Quality Review Result**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Medium Issues Found**: [List any medium issues]

---

## Stage 6: Performance Review 📊 MEDIUM

### 6.1 Database Query Analysis

**Manual Review**: Examine database queries

**Commands to Run**:
```bash
# Find database queries
rg "select\(|query\(|filter\(" backend/app/services/youtube_oauth_service.py -A 3
```

**Checklist**:
- [ ] Queries use indexes (user_id, channel_id)
- [ ] No N+1 queries (single query for channel lookup)
- [ ] Foreign key CASCADE works (user deletion cascades to youtube_channel)

**Medium Issues** (can defer):
- 🟡 **Query could be optimized**

---

### 6.2 API Response Time

**Checklist**:
- [ ] OAuth URL generation fast (< 50ms) - just URL building
- [ ] Token exchange depends on Google (< 2s expected)
- [ ] Get channel info fast (< 100ms) - single DB query
- [ ] Token refresh depends on Google (< 1s expected)

**Medium Issues** (can defer):
- 🟡 **API response time could be improved**

---

### Stage 6 Summary

**Performance Review Result**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

**Performance Issues Found**: [List any performance issues]

---

## Final Review Decision

### Review Summary

**Stage 1: Database Changes**: [ ] PASS  [ ] FAIL

**Stage 2: API Alignment**: [ ] PASS  [ ] FAIL

**Stage 3: TDD Compliance**: [ ] PASS  [ ] FAIL

**Stage 4: Security**: [ ] PASS  [ ] FAIL

**Stage 5: Code Quality**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Stage 6: Performance**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

---

### Issues Found

**CRITICAL Issues** (must fix before merge):
1. [Issue description with file location]
2. [Issue description with file location]

**HIGH Issues** (should fix before merge):
1. [Issue description with file location]
2. [Issue description with file location]

**MEDIUM Issues** (can defer to follow-up):
1. [Issue description]
2. [Issue description]

**LOW Issues** (nice to have):
1. [Issue description]

---

### PASS/FAIL Decision

**Decision Criteria**:
- **PASS**: Zero CRITICAL issues + Zero HIGH issues
- **FAIL**: Any CRITICAL or unresolved HIGH issues

**FINAL DECISION**: [ ] ✅ PASS  [ ] ❌ FAIL

**Justification**: [Explain why PASS or FAIL. If PASS, summarize what was well done. If FAIL, summarize critical issues that must be fixed.]

---

## Output: Code Review Report

Generate a comprehensive code review report:

**File**: `docs/reports/F044-Part1-code-review-report.md`
**Template**: Use `docs/reports/template/Code-Review-Report-Template.md`

**Report Must Include**:
- Review summary (all 6 stages)
- Issues found (categorized by severity: CRITICAL, HIGH, MEDIUM, LOW)
- PASS/FAIL decision with justification
- Recommendations for next steps
- Verification commands used
- Test coverage results (percentage)
- Security scan results (bandit output summary)
- Migration testing results (upgrade/downgrade)

---

## If Review FAILS

If the review results in **FAIL**, the next step is:

1. **Launch Fixer Agent** to resolve CRITICAL and HIGH issues
2. **Provide Code Review Report** to Fixer Agent
3. **Re-run Code Review** after fixes are applied

---

## If Review PASSES

If the review results in **PASS**:

1. **Generate Final Code Review Report** with PASS status
2. **Part 1 is ready for merge** (pending human approval if needed)
3. **Proceed to F044-Part2 implementation** (Video Upload Service)

---

**Review Prompt End**
