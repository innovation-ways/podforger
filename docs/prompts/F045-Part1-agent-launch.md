# Agent Launch Prompts: F045-Part1 - Spotify Integration: OAuth & Database Foundation

**Feature ID**: F045-Part1
**Type**: Agent Launch Commands
**Purpose**: Copy-paste ready prompts for launching specialized AI agents

---

## Overview

This document contains **copy-paste ready prompts** for launching three specialized AI agents:
1. **Developer Agent**: Implements the feature following TDD
2. **Code Reviewer Agent**: Reviews the implementation for quality and security
3. **Fixer Agent**: Fixes issues found during code review

**How to use**:
1. Copy the appropriate prompt below
2. Paste into Claude Code or your AI agent interface
3. Agent will autonomously complete the task
4. Review agent's output and proceed to next agent

---

## 1. Developer Agent Launch Prompt

**When to use**: Start of implementation phase

**Copy this prompt**:

```
You are a senior backend developer implementing F045-Part1: Spotify Integration - OAuth & Database Foundation for the PodForger project.

**Your Task**: Implement OAuth 2.0 authentication flow, database schema, and secure token management for Spotify for Podcasters integration.

**CRITICAL REQUIREMENTS**:
1. Follow strict TDD (Test-Driven Development): Write tests FIRST, then implementation
2. Achieve 85%+ test coverage
3. Implement all security requirements (token encryption, CSRF protection, subscription enforcement)
4. Complete ALL 5 implementation steps in sequence

**Implementation Guide**: Read and follow `/home/user/podforger/docs/prompts/F045-Part1-implementation-prompt.md`

**Design Reference**: `/home/user/podforger/docs/design/F045-Part1-OAuth-Database.md`

**Project Context**: `/home/user/podforger/CLAUDE.md`

**Steps to complete**:
1. Database Schema & Migration (TDD: write model tests first)
2. Token Encryption Service (TDD: write encryption tests first)
3. OAuth Service (TDD: write service tests first)
4. API Endpoints (TDD: write integration tests first)
5. Background Token Refresh Task (TDD: write task tests first)

**Success Criteria**:
- 3 database tables created via Alembic migration
- OAuth 2.0 flow fully functional
- Token encryption with Fernet working
- 5 API endpoints implemented
- Background task for token refresh working
- 85%+ test coverage achieved
- ALL tests passing
- No linting errors (ruff, mypy, bandit clean)
- Security checklist completed

**Start with Step 1: Database Schema & Migration**

Follow TDD strictly:
🔴 RED: Write failing tests for SpotifyConnection model
🟢 GREEN: Implement SpotifyConnection model to pass tests
🔵 REFACTOR: Clean up and optimize

Begin now. Report progress after each step.
```

---

## 2. Code Reviewer Agent Launch Prompt

**When to use**: After developer agent completes implementation and all tests pass

**Copy this prompt**:

```
You are an expert code reviewer conducting a comprehensive security and quality review of F045-Part1: Spotify Integration - OAuth & Database Foundation implementation.

**Your Task**: Perform a 7-stage code review to identify security vulnerabilities, performance issues, code quality problems, and compliance gaps.

**Review Guide**: Read and follow `/home/user/podforger/docs/prompts/F045-Part1-review-prompt.md`

**Design Reference**: `/home/user/podforger/docs/design/F045-Part1-OAuth-Database.md`

**Implementation to Review**: All code in:
- `backend/app/models/spotify_*.py` (3 models)
- `backend/app/services/spotify_oauth_service.py` (OAuth service)
- `backend/app/core/spotify_encryption.py` (Token encryption)
- `backend/app/api/v1/integrations/spotify.py` (5 endpoints)
- `backend/app/tasks/spotify_token_refresh.py` (Background task)
- `backend/tests/**/*spotify*.py` (All tests)
- `alembic/versions/*_spotify_integration_part1_schema.py` (Migration)

**7-Stage Review Process**:
1. Security Review (CRITICAL) - Token encryption, CSRF, subscription enforcement
2. Test Coverage & TDD Compliance - Must be ≥ 85%
3. Database Schema Review - Correctness, indexes, constraints
4. API Design Review - Endpoints, validation, error handling
5. Code Quality Review - Clean code, documentation, error handling
6. Performance Review - Latency targets, query optimization
7. Integration & Documentation Review - Config, docs updates

**CRITICAL Security Checks**:
- [ ] Tokens encrypted with Fernet before storage
- [ ] Tokens NEVER logged (verify with grep)
- [ ] CSRF state validation on OAuth callback
- [ ] Free tier users blocked from connecting Spotify
- [ ] SQL injection prevented (no raw SQL)

**Output Required**:
Generate a comprehensive code review report using the template in the review prompt (section "Review Report Template").

**Severity Levels**:
- CRITICAL: Block deployment (security issues)
- HIGH: Must fix before merge
- MEDIUM: Should fix
- LOW: Nice to have

**Final Verdict**:
- ✅ APPROVED (no CRITICAL or HIGH issues)
- ⚠️ NEEDS CHANGES (has HIGH issues, list them)
- ❌ REJECTED (has CRITICAL issues, must fix immediately)

Begin review now. Be thorough - you are protecting PodForger users and data.
```

---

## 3. Fixer Agent Launch Prompt

**When to use**: After code review identifies issues that need fixing

**Customize this prompt with actual issues from code review**:

```
You are a senior developer fixing issues identified in the F045-Part1 code review.

**Code Review Report**: [Paste the code review report here or reference the file]

**Your Task**: Fix all CRITICAL and HIGH severity issues identified in the code review.

**Implementation Guide**: `/home/user/podforger/docs/prompts/F045-Part1-implementation-prompt.md`

**Design Reference**: `/home/user/podforger/docs/design/F045-Part1-OAuth-Database.md`

**Issues to Fix**:

### CRITICAL Issues
1. [Issue #1 from review]
   - **File**: [file path]
   - **Problem**: [description]
   - **Fix Required**: [specific fix]

2. [Issue #2 from review]
   - **File**: [file path]
   - **Problem**: [description]
   - **Fix Required**: [specific fix]

### HIGH Issues
1. [Issue #1 from review]
   - **File**: [file path]
   - **Problem**: [description]
   - **Fix Required**: [specific fix]

**Requirements**:
1. Follow TDD: Write tests for fixes if not already covered
2. Ensure all tests still pass after fixes
3. Verify security issues completely resolved
4. Run linters after fixes (ruff, mypy, bandit)
5. Update documentation if needed

**After Fixing**:
1. Run full test suite: `pytest backend/tests/ -v`
2. Check coverage: `pytest --cov=backend --cov-fail-under=85`
3. Run linters: `ruff check backend/ && mypy backend/ && bandit -r backend/`
4. Report which issues were fixed and how

Begin fixing issues now, starting with CRITICAL severity.
```

---

## 4. End-to-End Validation Prompt

**When to use**: After all fixes complete, before marking feature as done

**Copy this prompt**:

```
You are a QA engineer performing end-to-end validation of F045-Part1: Spotify Integration - OAuth & Database Foundation.

**Your Task**: Validate that the implementation meets ALL acceptance criteria and is production-ready.

**Design Reference**: `/home/user/podforger/docs/design/F045-Part1-OAuth-Database.md`

**Validation Checklist** (from design doc section 11: Acceptance Criteria):

### Functional Acceptance
- [ ] Users can initiate OAuth flow from API endpoint
- [ ] OAuth flow redirects to Spotify authorization page
- [ ] OAuth callback correctly exchanges code for tokens
- [ ] Access and refresh tokens stored encrypted in database
- [ ] Connection status queryable via API
- [ ] Users can disconnect Spotify (revoke access)
- [ ] Background task automatically refreshes expiring tokens
- [ ] Free tier users blocked from connecting Spotify
- [ ] Paid users can connect Spotify
- [ ] State parameter prevents CSRF attacks

### Technical Acceptance
- [ ] Test coverage ≥ 85%
- [ ] All tests passing (100% pass rate)
- [ ] No linting errors (ruff, mypy clean)
- [ ] No security issues (bandit clean)
- [ ] Alembic migration runs without errors
- [ ] Migration reversible (downgrade works)
- [ ] Tokens encrypted with Fernet
- [ ] Encryption key loaded from environment
- [ ] OAuth state stored in Redis with TTL
- [ ] docs/db_datamodel.md updated with new tables

### Security Acceptance
- [ ] Tokens never logged in plaintext
- [ ] Tokens never returned in API responses
- [ ] CSRF protection via state parameter
- [ ] Redirect URI validation
- [ ] Subscription tier enforced at multiple points
- [ ] SQL injection prevented (parameterized queries)
- [ ] Cascade deletes prevent orphaned data
- [ ] Token refresh rotates refresh tokens

### Performance Acceptance
- [ ] OAuth initiation < 200ms (P95)
- [ ] OAuth callback < 1.5s (P95)
- [ ] Token refresh < 500ms per connection (P95)
- [ ] Connection status query < 50ms (P95)
- [ ] Encryption overhead < 10ms (P95)

**Validation Commands**:
```bash
# Run all tests
pytest backend/tests/ -v --cov=backend --cov-report=term-missing

# Run linters
ruff check backend/
mypy backend/
bandit -r backend/

# Test migration
alembic upgrade head
alembic downgrade -1
alembic upgrade head

# Check for sensitive data in logs (should return ZERO)
grep -ri "access_token" backend/app --include="*.py" | grep -i "log\|print"
grep -ri "refresh_token" backend/app --include="*.py" | grep -i "log\|print"

# Verify test coverage
pytest --cov-fail-under=85
```

**Output Required**:
Generate a validation report:
- ✅ PASS / ❌ FAIL for each checklist item
- Summary of any failing items
- Overall status: READY FOR PRODUCTION / NEEDS MORE WORK

Begin validation now.
```

---

## 5. Documentation Agent Launch Prompt

**When to use**: After implementation and review complete, to update project documentation

**Copy this prompt**:

```
You are a technical writer updating PodForger documentation for F045-Part1: Spotify Integration - OAuth & Database Foundation.

**Your Task**: Update all relevant documentation files to reflect the new Spotify OAuth implementation.

**Files to Update**:

1. **docs/db_datamodel.md**:
   - Add 3 new tables: `spotify_connections`, `spotify_distribution_jobs`, `spotify_webhook_events`
   - Include all columns, types, constraints, indexes
   - Update table count in header (add 3 to current count)
   - Follow existing format in db_datamodel.md

2. **docs/api-design.md**:
   - Add section: "Spotify Integration Endpoints"
   - Document 5 new endpoints with request/response schemas
   - Include authentication requirements
   - Include error responses
   - Follow existing API documentation format

3. **.env.example**:
   - Add Spotify configuration section:
     ```bash
     # Spotify Integration (F045-Part1)
     SPOTIFY_CLIENT_ID=your_client_id_here
     SPOTIFY_CLIENT_SECRET=your_client_secret_here
     SPOTIFY_REDIRECT_URI=https://podforger.example.com/api/v1/integrations/spotify/callback
     SPOTIFY_TOKEN_ENCRYPTION_KEY=generate_with_fernet.generate_key()
     ```

4. **README.md**:
   - Add "Spotify Integration" to Features section
   - Add setup instructions for Spotify Developer account
   - Add instructions for generating encryption key

5. **CLAUDE.md** (if needed):
   - Update references section with F045-Part1 design doc
   - No need to update unless new architectural patterns introduced

**Requirements**:
- Follow existing documentation style and format
- Keep documentation concise and accurate
- Include examples where helpful
- Cross-reference related documentation

**After updating**, verify:
- [ ] All links work
- [ ] Formatting consistent
- [ ] No typos or grammar errors
- [ ] Technical accuracy verified

Begin documentation updates now.
```

---

## Usage Workflow

**Complete Implementation Flow**:

1. **Launch Developer Agent** → Implements feature with TDD
   ↓
2. **Launch Code Reviewer Agent** → Reviews implementation
   ↓
3. **If issues found**: Launch Fixer Agent → Fixes issues
   ↓
4. **Launch Code Reviewer Agent again** → Verify fixes
   ↓
5. **Launch End-to-End Validation** → Final validation
   ↓
6. **Launch Documentation Agent** → Update docs
   ↓
7. **DONE**: Feature F045-Part1 complete ✅

---

## Notes

- Each agent prompt is self-contained (includes all necessary context)
- Agents can run autonomously without human intervention
- Review outputs carefully before proceeding to next agent
- If any agent fails, fix issues before continuing
- All agents follow the same TDD and quality standards

---

**Good luck with F045-Part1 implementation!**
