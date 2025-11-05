# How to Conduct Combined Code Review: DD-01 through DD-04

## Overview

You have **already implemented** DD-01 (Database Foundation), DD-02 (Authentication), DD-03 (Task Queue), and DD-04 (RSS Feeds). This guide shows you how to trigger a **retrospective code review** of all four design documents in a single comprehensive review session.

---

## Why Combined Review?

**Situation**: You implemented DD-01 through DD-04 without conducting code reviews after each phase. The context is now disconnected from the original implementation prompts.

**Solution**: Conduct a combined retrospective review that:
- Validates all four implementations together
- Checks integration between the four systems
- Provides comprehensive feedback on the entire foundation
- Allows you to fix issues across all four DDs before proceeding to DD-05

---

## Prerequisites

Before starting the code review, ensure:

1. ✅ **All four implementations are complete**:
   - DD-01: Database models and migrations working
   - DD-02: Authentication and RBAC functional
   - DD-03: Task queue and scheduler running
   - DD-04: RSS fetching and content extraction working

2. ✅ **Code is committed to version control**:
   ```bash
   git status  # Should show clean working directory
   git log --oneline -10  # Review recent commits
   ```

3. ✅ **Development environment is working**:
   ```bash
   # Database running
   docker-compose ps  # PostgreSQL should be up

   # Migrations applied
   alembic current  # Should show current revision

   # Dependencies installed
   poetry install  # or pip install -e .
   ```

4. ✅ **Basic automated checks pass**:
   ```bash
   # Tests run (don't need to all pass yet)
   pytest tests/ -v

   # Type checking runs
   mypy backend/

   # Linting runs
   ruff check backend/
   ```

---

## Step 1: Prepare Context for Code Reviewer

The code reviewer needs to understand that this is a **retrospective review of existing code**, not a review during development.

### Gather File Paths

List the key files that have been implemented:

```bash
# Create a summary of implemented files
cat > /tmp/implemented_files.txt << 'EOF'
## Implemented Files Summary

### Backend Models
$(find backend -name "*.py" -path "*/models/*" | sort)

### Backend Services
$(find backend -name "*.py" -path "*/services/*" | sort)

### Backend Workers
$(find backend -name "*.py" -path "*/workers/*" | sort)

### Backend API Routers
$(find backend -name "*.py" -path "*/*router*" -o -name "*.py" -path "*/*api*" | sort)

### Tests
$(find tests -name "test_*.py" | sort)

### Migrations
$(ls -1 database/migrations/versions/*.py 2>/dev/null || echo "No migrations found")

### Configuration Files
backend/database.py
backend/config.py
pyproject.toml
docker-compose.yml
alembic.ini
EOF

bash /tmp/implemented_files.txt > implemented_files_list.txt
cat implemented_files_list.txt
```

### Generate Coverage Report (Current State)

```bash
# Generate HTML coverage report to understand current test coverage
pytest tests/ --cov=backend --cov-report=html --cov-report=term-missing > coverage_report.txt 2>&1

# Extract coverage percentage
grep "TOTAL" coverage_report.txt
```

---

## Step 2: Trigger Combined Code Review

### Option A: Using Claude Code (Recommended)

**Start a new conversation** with Claude Code and provide this prompt:

```markdown
I have completed the implementation of DD-01, DD-02, DD-03, and DD-04 for PodForger.

**IMPORTANT CONTEXT**: All four design documents have been FULLY IMPLEMENTED and are operational in the codebase. This is a retrospective code review to validate the existing implementation.

Please conduct a comprehensive combined code review following the instructions in:
docs/prompts/DD-01-to-04-Combined-Code-Review-Prompt.md

## Required Context Documents

**Design Documents** (what was implemented):
- docs/design/DD-01-Project-Setup-Database-Foundation.md
- docs/design/DD-02-Authentication-Authorization-System.md
- docs/design/DD-03-Task-Queue-Scheduling-System.md
- docs/design/DD-04-RSS-Feed-Retrieval-Tracking.md

**Database Schema** (single source of truth):
- docs/db_datamodel.md

**Original Implementation Prompts**:
- docs/prompts/DD-01-Implementation-Prompt.md
- docs/prompts/DD-02-Implementation-Prompt.md
- docs/prompts/DD-03-Implementation-Prompt.md
- docs/prompts/DD-04-Implementation-Prompt.md

**Individual Review Checklists**:
- docs/prompts/DD-01-Code-Review-Prompt.md
- docs/prompts/DD-02-Code-Review-Prompt.md
- docs/prompts/DD-03-Code-Review-Prompt.md
- docs/prompts/DD-04-Code-Review-Prompt.md

## Implementation Scope

The following have been implemented and should be reviewed:

**DD-01 - Database Foundation**:
- 38 database models in backend/models/
- Alembic migrations in database/migrations/versions/
- Database configuration in backend/database.py
- Tests in tests/unit/test_models.py and related files

**DD-02 - Authentication & Authorization**:
- FastAPI-Users integration
- JWT authentication with access/refresh tokens
- RBAC system (system_admin, podcast_owner, editor, viewer roles)
- Auth API endpoints (registration, login, logout)
- Password security (bcrypt hashing)
- Tests in tests/unit/test_authentication.py and tests/unit/test_authorization.py

**DD-03 - Task Queue & Scheduling**:
- PostgreSQL-based task queue
- Worker process with concurrent task execution
- Scheduled tasks with cron support
- Task handlers and retry logic
- Tests in tests/unit/test_task_queue.py and related files

**DD-04 - RSS Feed Retrieval**:
- RSS source management with SSRF protection
- Feed fetching with feedparser
- Full content extraction (1500+ words target)
- Article storage and duplicate detection
- Tests in tests/unit/test_rss_fetcher.py and related files

## Current Test Coverage

Current test coverage status:
[Paste output from: pytest tests/ --cov=backend --cov-report=term-missing | grep -A 20 "TOTAL"]

## Review Focus

Please conduct the review following the 8-phase approach in the combined review prompt:

1. **Codebase Discovery** - Map what exists first
2. **DD-01 Validation** - Database foundation (all 38 tables)
3. **DD-02 Validation** - Authentication & RBAC
4. **DD-03 Validation** - Task queue & scheduling
5. **DD-04 Validation** - RSS feeds & content extraction
6. **Integration Validation** - How the four systems work together
7. **Code Quality** - Type hints, linting, documentation
8. **Test Coverage** - Current coverage and gaps

## Deliverable Expected

Please provide a comprehensive report following the format specified in the combined review prompt, including:

- Executive summary with overall assessment
- Per-DD validation results (DD-01, DD-02, DD-03, DD-04)
- Integration review
- Critical/major/minor issues with severity ratings
- Test coverage analysis
- Security assessment
- Final approval decision (APPROVED / CONDITIONAL / REQUIRES REVISION)
- Specific recommendations for fixes

## Important Notes

- This is **retrospective review of working code** - don't assume things are missing without verification
- Start with **discovery phase** to understand what exists
- Focus on **critical issues** (security, data integrity, functionality)
- Provide **actionable recommendations** for each issue
- Consider **integration** between the four systems

Thank you for conducting this thorough review!
```

### Option B: Using Task Agent

If using a specialized code-reviewer agent:

```python
Task(
    subagent_type="code-reviewer",
    description="Combined review DD-01 to DD-04",
    prompt="""
    Conduct comprehensive retrospective code review of DD-01, DD-02, DD-03, and DD-04.

    CONTEXT: All four design documents are FULLY IMPLEMENTED. This is retrospective validation.

    Follow the 8-phase review process in:
    docs/prompts/DD-01-to-04-Combined-Code-Review-Prompt.md

    Start with Phase 1 (Codebase Discovery) to map what exists before validating requirements.

    Focus areas:
    - DD-01: 38 database models, Alembic migrations
    - DD-02: JWT auth, RBAC, FastAPI-Users
    - DD-03: Task queue, scheduling, workers
    - DD-04: RSS fetching, content extraction, SSRF protection
    - Integration between all four systems
    - Test coverage ≥80%
    - Security validation

    Provide detailed report with:
    - Executive summary
    - Per-DD validation results
    - Issue severity (🔴 CRITICAL, 🟡 MAJOR, 🟢 MINOR)
    - Specific file locations for issues
    - Fix recommendations
    - Final approval decision
    """
)
```

---

## Step 3: Review Process Timeline

The code reviewer will follow this timeline:

### Phase 1: Discovery (1 hour)
The reviewer will:
- Map the codebase structure
- Count implemented files (models, services, tests)
- List migration files
- Get initial test coverage

**You'll see output like**:
```markdown
## Codebase Discovery Summary

### Models Implemented
- Found 42 model files in backend/models/
- Core models: user.py, podcast.py, episode.py, rss_source.py, task.py, etc.

### Services Implemented
- Found 18 service files in backend/services/
- Key services: auth_service.py, task_queue_service.py, rss_fetcher.py, etc.

### Tests Implemented
- Found 35 test files in tests/
- Test coverage: 73% (needs improvement to reach 80%)

### Migrations
- Found 4 migration files
- Latest migration: 20251025_initial_schema.py
```

### Phase 2-5: Per-DD Validation (7.5 hours)
The reviewer will validate each DD:
- DD-01: 2 hours (38 database models)
- DD-02: 2 hours (authentication & RBAC)
- DD-03: 2 hours (task queue & scheduling)
- DD-04: 1.5 hours (RSS feeds)

### Phase 6-8: Integration & Quality (2.5 hours)
- Integration validation: 1 hour
- Code quality checks: 1 hour
- Test coverage analysis: 30 minutes

### Report Writing (1.5 hours)
- Compile findings
- Write comprehensive report
- Provide recommendations

**Total Expected Time**: 12-15 hours

---

## Step 4: Interpret the Code Review Report

The reviewer will provide a comprehensive report. Here's how to interpret it:

### Executive Summary

```markdown
# DD-01 to DD-04 Combined Code Review Report

**Overall Assessment**: APPROVED WITH MINOR REVISIONS

**Key Metrics**:
- Total files reviewed: 95
- Issues found: 14 (1 critical, 4 major, 9 minor)
- Test coverage: 73% (needs improvement to 80%)
- Database models: 38/38 ✅
- Automated checks: PASS (with warnings)
```

**What this means**:
- **APPROVED**: Core functionality works, can proceed to DD-05 after fixes
- **APPROVED WITH MINOR REVISIONS**: Fix minor issues, document major issues for future
- **REQUIRES MAJOR REVISION**: Must fix critical/major issues before proceeding

### Per-DD Results

Each DD will have a section like:

```markdown
## DD-02: Authentication & Authorization Review

### ✅ Implemented Correctly
- FastAPI-Users integrated properly
- JWT tokens with 1-hour expiration
- Password hashing with bcrypt (12 rounds)
- RBAC roles defined and enforced

### ⚠️ Issues Found

#### Issue #5: Missing Rate Limiting on Login Endpoint
**Severity**: 🟡 MAJOR
**Location**: `backend/api/routers/auth.py:45`
**Problem**: Login endpoint has no rate limiting, vulnerable to brute force
**Recommendation**: Add rate limiting (max 5 attempts per minute)

### 📊 Metrics
- Auth endpoints: 6/6 ✅
- RBAC roles: 4/4 ✅
- Test coverage: 82% ✅
```

### Issue Severity Guide

**🔴 CRITICAL** (Must fix immediately):
- Security vulnerabilities (auth bypass, SQL injection, SSRF)
- Data loss risks
- System crashes
- Missing core functionality

**🟡 MAJOR** (Should fix before proceeding):
- Missing important features
- Poor error handling
- Performance issues
- Test coverage gaps

**🟢 MINOR** (Can fix later):
- Code style issues
- Missing documentation
- Minor optimizations
- Non-critical edge cases

---

## Step 5: Address Issues Based on Severity

### For CRITICAL Issues (🔴)

**STOP. Fix immediately before doing anything else.**

Example:
```markdown
## Issue #1: Authentication Bypass via Direct Database Access
**Severity**: 🔴 CRITICAL
**Location**: `backend/api/routers/podcasts.py:23`
**Problem**: Podcast creation doesn't verify authentication
**Fix**: Add authentication dependency to endpoint
```

**Your action**:
```python
# Before (CRITICAL BUG)
@router.post("/podcasts")
async def create_podcast(podcast: PodcastCreate):
    # No auth check!
    return await podcast_service.create(podcast)

# After (FIXED)
@router.post("/podcasts")
async def create_podcast(
    podcast: PodcastCreate,
    user: User = Depends(get_current_user)  # ← Added auth
):
    return await podcast_service.create(podcast, user.id)
```

### For MAJOR Issues (🟡)

**Fix before proceeding to DD-05**, or document as technical debt with clear plan.

Example:
```markdown
## Issue #7: Missing Test Coverage for RSS Content Extraction
**Severity**: 🟡 MAJOR
**Location**: `backend/services/content_extractor.py` (coverage: 45%)
**Recommendation**: Add tests for extraction success, fallback, timeout scenarios
```

**Your action**:
```python
# Add missing tests
def test_extract_full_content_success():
    """Test successful content extraction with 1500+ words"""
    extractor = ContentExtractor()
    content = await extractor.extract("https://example.com/article")
    assert len(content.split()) >= 1500

def test_extract_full_content_fallback():
    """Test fallback to summary when extraction fails"""
    # ... implementation
```

### For MINOR Issues (🟢)

**Document and fix in future iterations**.

Example:
```markdown
## Issue #12: Missing Docstring on TaskQueueService.claim_next_task()
**Severity**: 🟢 MINOR
**Location**: `backend/services/task_queue.py:89`
**Recommendation**: Add docstring explaining SELECT FOR UPDATE SKIP LOCKED
```

**Your action**:
- Create issue tracker entry: "Add docstring to claim_next_task()"
- Fix when you have time (not blocking)

---

## Step 6: Verify Fixes and Re-Review (If Needed)

### If You Had CRITICAL Issues

After fixing all critical issues:

1. **Run automated checks**:
   ```bash
   pytest tests/ -v --cov=backend --cov-report=term-missing
   mypy backend/
   ruff check backend/
   ```

2. **Request targeted re-review**:
   ```markdown
   I have fixed all CRITICAL issues from the DD-01 to DD-04 code review:

   - Issue #1: Added authentication to podcast creation endpoint
   - Issue #3: Fixed SSRF vulnerability in RSS URL validation

   Please re-review these specific fixes:
   - backend/api/routers/podcasts.py:23 (authentication)
   - backend/services/rss_source_service.py:45 (SSRF protection)

   Use the same review prompt: docs/prompts/DD-01-to-04-Combined-Code-Review-Prompt.md
   ```

### If APPROVED or APPROVED WITH MINOR REVISIONS

**You're good to proceed to DD-05!**

Document the review outcome:

```bash
# Create review summary
cat > docs/reviews/DD-01-to-04-Review-Summary.md << 'EOF'
# DD-01 to DD-04 Combined Code Review Summary

**Date**: 2025-10-25
**Reviewer**: Claude Code Review Agent
**Outcome**: APPROVED WITH MINOR REVISIONS

## Review Statistics
- Files reviewed: 95
- Test coverage: 73% → 81% (after adding tests)
- Issues found: 14 (1 critical → fixed, 4 major → 2 fixed / 2 documented, 9 minor → documented)

## Critical Issues (All Fixed)
- ✅ Issue #1: Authentication bypass - FIXED

## Major Issues
- ✅ Issue #7: Test coverage gaps - FIXED (now 81%)
- ✅ Issue #9: Rate limiting missing - FIXED
- 📋 Issue #11: Worker process monitoring - DOCUMENTED (future improvement)
- 📋 Issue #13: Content extraction timeout - DOCUMENTED (acceptable for now)

## Minor Issues (Documented for Future)
- 9 minor issues documented in GitHub issues

## Approval
Implementation approved with noted minor improvements.
Ready to proceed to DD-05 (Article Classification).

## Next Steps
1. Begin DD-05 implementation
2. Address minor issues incrementally
3. Monitor technical debt backlog
EOF

git add docs/reviews/DD-01-to-04-Review-Summary.md
git commit -m "docs: DD-01 to DD-04 code review completed - APPROVED"
```

---

## Step 7: Proceed to DD-05

Once approved, you can confidently move forward:

```bash
# Read the next implementation prompt
cat docs/prompts/DD-05-Implementation-Prompt.md

# Start DD-05 implementation
# Follow TDD approach
# Complete DD-05
# Then trigger DD-05 code review using docs/prompts/DD-05-Code-Review-Prompt.md
```

---

## Troubleshooting

### Q: Code review says "I can't find the implementation files"

**A**: The reviewer needs to discover what exists first. Reply with:
```
Please start with Phase 1 (Codebase Discovery) from the review prompt.

Run these commands to understand the codebase structure:
- tree -L 3 backend/
- find backend -name "*.py" | sort
- ls -la database/migrations/versions/

Then proceed with validation phases.
```

### Q: Review says test coverage is only 45%, but I have tests!

**A**: The reviewer might not be running tests correctly. Provide actual coverage:
```
Here is the actual test coverage report:

[Run and paste output from: pytest tests/ --cov=backend --cov-report=term-missing]

The coverage is actually 73%. Please review based on this data.
```

### Q: Review found 20+ critical issues - this seems wrong!

**A**: The reviewer might be checking for things that weren't in DD-01 to DD-04 scope. Clarify:
```
Some issues identified are out of scope for DD-01 to DD-04:
- OAuth2 providers → Planned for DD-15 (future)
- 2FA authentication → Not in current scope
- Email sending → Mocked for Phase 1

Please focus the review ONLY on requirements from DD-01, DD-02, DD-03, and DD-04 design documents.
```

### Q: Review is taking longer than 15 hours

**A**: Complex codebases may take longer. If it's stuck, ask for progress update:
```
Can you provide a progress update on the code review?
- Which phase are you currently on? (1-8)
- What have you validated so far?
- Are there any blockers preventing completion?
```

---

## Best Practices

### ✅ DO:
- Provide complete context to the reviewer (all design docs, prompts, schema)
- Emphasize this is retrospective review of working code
- Run basic automated checks before requesting review
- Address critical issues immediately
- Document minor issues for future work
- Create a review summary document when approved

### ❌ DON'T:
- Request review while tests are failing
- Skip the discovery phase - let reviewer understand what exists
- Ignore critical issues
- Argue about major issues without data
- Proceed to DD-05 with unresolved critical issues

---

## Example: Complete DD-01 to DD-04 Review Flow

```bash
# 1. Implementations complete (DD-01, DD-02, DD-03, DD-04)
# ... all code implemented and committed ...

# 2. Pre-review checks
pytest tests/ --cov=backend --cov-report=term-missing > coverage.txt
mypy backend/ > typecheck.txt
ruff check backend/ > lint.txt

# 3. Review coverage report
cat coverage.txt | grep "TOTAL"
# TOTAL: 73%

# 4. Trigger combined code review
# (Use Claude Code with prompt from Step 2 above)

# 5. Wait for comprehensive report (12-15 hours)
# ...

# 6. Receive report
# - 1 critical issue (auth bypass)
# - 4 major issues (test coverage, rate limiting, etc.)
# - 9 minor issues (documentation, code style)
# - Outcome: REQUIRES MAJOR REVISION

# 7. Fix critical issue
# ... fix authentication bypass in podcasts.py ...

# 8. Fix major issues
# ... add missing tests ...
# ... add rate limiting ...

# 9. Re-run coverage
pytest tests/ --cov=backend --cov-report=term-missing | grep "TOTAL"
# TOTAL: 81% ✅

# 10. Request targeted re-review of fixes
# (Use Claude Code with re-review prompt)

# 11. Receive re-review approval
# - Outcome: APPROVED
# - Critical issue: FIXED ✅
# - Major issues: 2 fixed, 2 documented
# - Ready for DD-05

# 12. Document and commit
git add docs/reviews/DD-01-to-04-Review-Summary.md
git commit -m "docs: DD-01 to DD-04 code review approved"
git tag -a "dd-01-to-04-complete" -m "DD-01 to DD-04 reviewed and approved"

# 13. Proceed to DD-05
cat docs/prompts/DD-05-Implementation-Prompt.md
# Begin implementation...
```

---

**Remember**: This combined review is your quality gate. Take it seriously. Fix critical issues immediately, address major issues before proceeding, and document minor issues for future work. Your foundation (DD-01 to DD-04) must be solid before building the rest of the system (DD-05 to DD-12).

Good luck with your code review! 🚀
