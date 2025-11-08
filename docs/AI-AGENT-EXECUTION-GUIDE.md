# AI Agent Execution Guide - Test Coverage Implementation

This guide provides step-by-step instructions for executing AI developer and code reviewer agents to implement and verify test coverage for the PodForger project.

**Goal:** Increase test coverage from **38.46% to 82%** through 5 sequential modules.

---

## Table of Contents

1. [Module Overview](#module-overview)
2. [Execution Prerequisites](#execution-prerequisites)
3. [Module 1: API Admin Endpoints (DD-F009)](#module-1-api-admin-endpoints-dd-f009)
4. [Module 2: API User Endpoints (DD-F010)](#module-2-api-user-endpoints-dd-f010)
5. [Module 3: TTS Worker (DD-F011)](#module-3-tts-worker-dd-f011)
6. [Module 4: Authentication User Manager (DD-F012)](#module-4-authentication-user-manager-dd-f012)
7. [Module 5: Service Layer Coverage (DD-F013)](#module-5-service-layer-coverage-dd-f013)
8. [Final Verification](#final-verification)

---

## Module Overview

### Coverage Impact Timeline

| Module | Files | Tests | Coverage Impact | Status |
|--------|-------|-------|-----------------|--------|
| DD-F009: API Admin Endpoints | 11 | ~150 | 38% → 55% (+17%) | ⏳ Pending |
| DD-F010: API User Endpoints | 3 | ~50 | 55% → 60% (+5%) | ⏳ Pending |
| DD-F011: TTS Worker | 1 | ~40 | 60% → 63% (+3%) | ⏳ Pending |
| DD-F012: Auth User Manager | 1 | ~20 | 63% → 65% (+2%) | ⏳ Pending |
| DD-F013: Service Layer | 18 | ~240 | 65% → 82% (+17%) | ⏳ Pending |
| **TOTAL** | **34** | **~500** | **38% → 82%** | - |

### Module Execution Order

**IMPORTANT:** Execute modules in sequence. Each module's coverage builds on the previous.

1. ✅ DD-F009 (CRITICAL) → Developer → Code Reviewer → Approval
2. ✅ DD-F010 (CRITICAL) → Developer → Code Reviewer → Approval
3. ✅ DD-F011 (HIGH) → Developer → Code Reviewer → Approval
4. ✅ DD-F012 (HIGH) → Developer → Code Reviewer → Approval
5. ✅ DD-F013 (MEDIUM) → Developer → Code Reviewer → Approval

---

## Execution Prerequisites

### Required Files Present

Verify all documentation exists:

```bash
# Design documents
ls -l docs/design/DD-F009-API-Admin-Endpoints-TDD.md
ls -l docs/design/DD-F010-API-User-Endpoints-TDD.md
ls -l docs/design/DD-F011-TTS-Worker-TDD.md
ls -l docs/design/DD-F012-Auth-User-Manager-TDD.md
ls -l docs/design/DD-F013-Services-Coverage-TDD.md

# Implementation prompts
ls -l docs/prompts/DD-F009-Implementation-Prompt.md
ls -l docs/prompts/DD-F010-Implementation-Prompt.md
ls -l docs/prompts/DD-F011-Implementation-Prompt.md
ls -l docs/prompts/DD-F012-Implementation-Prompt.md
ls -l docs/prompts/DD-F013-Implementation-Prompt.md

# Code review prompts
ls -l docs/prompts/DD-F009-Code-Review-Prompt.md
ls -l docs/prompts/DD-F010-Code-Review-Prompt.md
ls -l docs/prompts/DD-F011-Code-Review-Prompt.md
ls -l docs/prompts/DD-F012-Code-Review-Prompt.md
ls -l docs/prompts/DD-F013-Code-Review-Prompt.md
```

### Test Infrastructure Ready

```bash
# Verify test environment
cd /mnt/c/dev/podforger/backend
source .venv/bin/activate
pytest --version

# Verify database running
docker ps | grep postgres

# Verify current coverage baseline
pytest --cov=app --cov-report=term-missing
# Should show ~38.46% overall coverage
```

### Create Reports Directory

```bash
mkdir -p docs/reports
```

---

## Module 1: API Admin Endpoints (DD-F009)

**Priority:** CRITICAL
**Impact:** 38% → 55% coverage (+17%)
**Files:** 11 admin API endpoints
**Tests:** ~150 integration tests

### Step 1: Execute AI Developer Agent

**Prompt to AI Developer:**

```
You are implementing comprehensive test coverage for API Admin Endpoints as specified in DD-F009.

CONTEXT:
- Project: PodForger Backend (FastAPI)
- Location: /mnt/c/dev/podforger/backend
- Current Coverage: 38.46%
- Target: ≥80% coverage for all 11 admin endpoint files

TASK:
Read and implement ALL requirements from:
/mnt/c/dev/podforger/docs/prompts/DD-F009-Implementation-Prompt.md

IMPORTANT:
- You MUST complete ALL tasks before stopping
- You MUST achieve ≥80% coverage for EACH of the 11 admin endpoint files
- You MUST create ALL ~150 integration tests
- You MUST ensure ALL tests pass
- DO NOT stop until ALL acceptance criteria are met

VERIFICATION:
Run these commands before marking complete:
```bash
pytest tests/integration/api/admin/ -v
pytest tests/integration/api/admin/ --cov=app/api/v1/admin --cov-report=term-missing
```

Expected output: All 11 files ≥80% coverage, all tests passing.

Begin implementation now.
```

**Expected Duration:** 6-8 hours

### Step 2: Execute AI Code Reviewer

**Prompt to AI Code Reviewer:**

```
You are performing a comprehensive code review of the API Admin Endpoints test implementation for DD-F009.

CONTEXT:
- Project: PodForger Backend
- Module: DD-F009 API Admin Endpoints
- Developer has completed implementation
- You are validating quality and coverage

TASK:
Read and execute ALL review requirements from:
/mnt/c/dev/podforger/docs/prompts/DD-F009-Code-Review-Prompt.md

IMPORTANT:
- Verify ≥80% coverage for ALL 11 admin endpoint files
- Verify ALL ~150 tests pass
- Check test quality, security, completeness
- Generate comprehensive review report

OUTPUT:
Save review report to:
/mnt/c/dev/podforger/docs/reports/DD-F009-Code-Review-Report.md

DECISION:
Make approval decision: APPROVED / APPROVED WITH CHANGES / REJECTED

Begin review now.
```

**Expected Duration:** 1 hour

### Step 3: Human Approval Gate

**Review the code review report:**

```bash
cat docs/reports/DD-F009-Code-Review-Report.md
```

**Approval Criteria:**
- ✅ Coverage ≥80% for all 11 files
- ✅ All tests passing
- ✅ No critical issues (P0/P1)
- ✅ Code reviewer approved

**If REJECTED:** Address issues and re-run developer agent
**If APPROVED:** Proceed to Module 2

---

## Module 2: API User Endpoints (DD-F010)

**Priority:** CRITICAL
**Impact:** 55% → 60% coverage (+5%)
**Files:** 3 user-facing API endpoints
**Tests:** ~50 integration tests

### Step 1: Execute AI Developer Agent

**Prompt to AI Developer:**

```
You are implementing comprehensive test coverage for API User Endpoints as specified in DD-F010.

CONTEXT:
- Project: PodForger Backend (FastAPI)
- Location: /mnt/c/dev/podforger/backend
- Current Coverage: ~55% (after DD-F009)
- Target: ≥90% coverage for podcast_wizard.py, ≥80% for others

TASK:
Read and implement ALL requirements from:
/mnt/c/dev/podforger/docs/prompts/DD-F010-Implementation-Prompt.md

CRITICAL USER JOURNEY:
- You MUST test the complete podcast creation workflow end-to-end
- You MUST test cover image upload and validation thoroughly
- This is a critical user-facing feature

IMPORTANT:
- You MUST complete ALL tasks before stopping
- You MUST achieve ≥90% coverage for podcast_wizard.py
- You MUST achieve ≥80% coverage for rss_sources.py and user_profile.py
- You MUST create ALL ~50 integration tests
- DO NOT stop until ALL acceptance criteria are met

VERIFICATION:
```bash
pytest tests/integration/api/ --cov=app/api/v1 --cov-report=term-missing
```

Begin implementation now.
```

**Expected Duration:** 5-7 hours

### Step 2: Execute AI Code Reviewer

**Prompt to AI Code Reviewer:**

```
You are performing a comprehensive code review of the API User Endpoints test implementation for DD-F010.

CONTEXT:
- Module: DD-F010 API User Endpoints
- Critical user journey: Podcast creation workflow
- Developer has completed implementation

TASK:
Read and execute ALL review requirements from:
/mnt/c/dev/podforger/docs/prompts/DD-F010-Code-Review-Prompt.md

CRITICAL CHECKS:
- Verify complete podcast workflow test exists and passes
- Verify cover image upload validation is comprehensive
- Verify user data isolation (users can't access others' data)

OUTPUT:
/mnt/c/dev/podforger/docs/reports/DD-F010-Code-Review-Report.md

Begin review now.
```

**Expected Duration:** 40 minutes

### Step 3: Human Approval Gate

**Review and approve before continuing to Module 3.**

---

## Module 3: TTS Worker (DD-F011)

**Priority:** HIGH
**Impact:** 60% → 63% coverage (+3%)
**Files:** 1 worker module
**Tests:** ~40 unit tests

### Step 1: Execute AI Developer Agent

**Prompt to AI Developer:**

```
You are implementing comprehensive test coverage for the TTS Worker module as specified in DD-F011.

CONTEXT:
- Project: PodForger Backend
- Location: /mnt/c/dev/podforger/backend
- Current Coverage: ~60% (after DD-F010)
- Target: ≥80% coverage for tts_worker.py

TASK:
Read and implement ALL requirements from:
/mnt/c/dev/podforger/docs/prompts/DD-F011-Implementation-Prompt.md

CRITICAL COMPONENTS:
- Worker lifecycle (fetch → generate → validate → save)
- Retry logic with exponential backoff
- Audio quality validation
- Storage (local and S3)

IMPORTANT:
- You MUST complete ALL 6 test categories
- You MUST test error handling and retry logic thoroughly
- You MUST achieve ≥80% coverage
- Create ALL ~40 unit tests

VERIFICATION:
```bash
pytest tests/unit/workers/test_tts_worker.py --cov=app/workers/tts_worker --cov-report=term-missing
```

Begin implementation now.
```

**Expected Duration:** 4-5 hours

### Step 2: Execute AI Code Reviewer

**Prompt to AI Code Reviewer:**

```
You are performing a comprehensive code review of the TTS Worker test implementation for DD-F011.

TASK:
Read and execute ALL review requirements from:
/mnt/c/dev/podforger/docs/prompts/DD-F011-Code-Review-Prompt.md

CRITICAL CHECKS:
- Verify worker lifecycle tested completely
- Verify exponential backoff logic validated
- Verify all error paths tested

OUTPUT:
/mnt/c/dev/podforger/docs/reports/DD-F011-Code-Review-Report.md

Begin review now.
```

**Expected Duration:** 40 minutes

### Step 3: Human Approval Gate

**Review and approve before continuing to Module 4.**

---

## Module 4: Authentication User Manager (DD-F012)

**Priority:** HIGH
**Impact:** 63% → 65% coverage (+2%)
**Files:** 1 auth module
**Tests:** ~20 unit tests

### Step 1: Execute AI Developer Agent

**Prompt to AI Developer:**

```
You are implementing comprehensive test coverage for the Authentication User Manager as specified in DD-F012.

CONTEXT:
- Project: PodForger Backend
- Location: /mnt/c/dev/podforger/backend
- Current Coverage: ~63% (after DD-F011)
- Target: ≥80% coverage for user_manager.py

TASK:
Read and implement ALL requirements from:
/mnt/c/dev/podforger/docs/prompts/DD-F012-Implementation-Prompt.md

CRITICAL SECURITY COMPONENTS:
- Password hashing (bcrypt verification required)
- Password strength validation
- Token security (≥32 characters, expiration)
- Email validation

IMPORTANT:
- You MUST verify bcrypt password hashing
- You MUST test password security thoroughly
- You MUST test all 4 test categories
- Create ALL ~20 unit tests

VERIFICATION:
```bash
pytest tests/unit/auth/test_user_manager.py --cov=app/auth/user_manager --cov-report=term-missing
```

Begin implementation now.
```

**Expected Duration:** 3-4 hours

### Step 2: Execute AI Code Reviewer

**Prompt to AI Code Reviewer:**

```
You are performing a comprehensive code review of the Authentication User Manager test implementation for DD-F012.

TASK:
Read and execute ALL review requirements from:
/mnt/c/dev/podforger/docs/prompts/DD-F012-Code-Review-Prompt.md

CRITICAL SECURITY CHECKS:
- Password hashing verified (bcrypt)
- Weak passwords rejected
- Token security validated
- Email validation comprehensive

OUTPUT:
/mnt/c/dev/podforger/docs/reports/DD-F012-Code-Review-Report.md

Begin review now.
```

**Expected Duration:** 40 minutes

### Step 3: Human Approval Gate

**Review and approve before continuing to Module 5.**

---

## Module 5: Service Layer Coverage (DD-F013)

**Priority:** MEDIUM
**Impact:** 65% → 82% coverage (+17%)
**Files:** 18 service modules
**Tests:** ~240 unit tests

### Step 1: Execute AI Developer Agent

**Prompt to AI Developer:**

```
You are implementing comprehensive test coverage for the Service Layer as specified in DD-F013.

CONTEXT:
- Project: PodForger Backend
- Location: /mnt/c/dev/podforger/backend
- Current Coverage: ~65% (after DD-F012)
- Target: ≥80% coverage for ALL 18 service modules

TASK:
Read and implement ALL requirements from:
/mnt/c/dev/podforger/docs/prompts/DD-F013-Implementation-Prompt.md

SCOPE:
- 18 service modules requiring enhancement
- ~240 unit tests total
- 5 high-priority services (12-50% → 80%)
- 5 medium-priority services (50-70% → 80%)
- 8 lower-priority services (70-79% → 80%)

IMPORTANT:
- You MUST complete ALL 18 service test files
- You MUST achieve ≥80% coverage for EACH service
- You MUST properly mock all LLM integrations
- Create ALL ~240 unit tests
- Follow 5-week phased implementation plan

VERIFICATION:
```bash
pytest tests/unit/services/ --cov=app/services --cov-report=term-missing
```

Expected: All 18 services ≥80%, overall ≥82%

Begin implementation now.
```

**Expected Duration:** 5 weeks (phased)

### Step 2: Execute AI Code Reviewer

**Prompt to AI Code Reviewer:**

```
You are performing a comprehensive code review of the Service Layer test implementation for DD-F013.

TASK:
Read and execute ALL review requirements from:
/mnt/c/dev/podforger/docs/prompts/DD-F013-Code-Review-Prompt.md

SCOPE:
- 18 service modules
- ~240 unit tests
- Overall service layer coverage ≥82%

CRITICAL CHECKS:
- Verify ALL 18 services ≥80% coverage
- Verify LLM integrations properly mocked
- Verify database operations use test database
- Verify async testing done correctly

OUTPUT:
/mnt/c/dev/podforger/docs/reports/DD-F013-Code-Review-Report.md

Begin review now.
```

**Expected Duration:** 90 minutes

### Step 3: Human Approval Gate

**Final module approval.**

---

## Final Verification

### Overall Coverage Check

After all 5 modules complete, verify overall project coverage:

```bash
cd /mnt/c/dev/podforger/backend
pytest --cov=app --cov-report=term-missing --cov-report=html

# Expected output:
# TOTAL coverage: ≥82%
```

### Review All Generated Reports

```bash
ls -l docs/reports/
# Should contain:
# - DD-F009-Code-Review-Report.md
# - DD-F010-Code-Review-Report.md
# - DD-F011-Code-Review-Report.md
# - DD-F012-Code-Review-Report.md
# - DD-F013-Code-Review-Report.md
```

### Final Test Suite Execution

```bash
# Run ALL tests
make test

# Expected:
# - ~1070 tests total (~1570 existing + ~500 new)
# - All tests passing
# - Coverage ≥82%
```

---

## Success Criteria

**Project is COMPLETE when:**

1. ✅ All 5 modules implemented (DD-F009 through DD-F013)
2. ✅ Overall coverage ≥82% (from 38.46%)
3. ✅ All ~500 new tests passing
4. ✅ All 5 code review reports generated
5. ✅ All modules approved by code reviewers
6. ✅ No critical issues (P0/P1) unresolved
7. ✅ Full test suite passing in CI/CD

---

## Troubleshooting

### If Module is Rejected

1. Review code review report in `docs/reports/`
2. Address all P0/P1 issues listed
3. Re-run AI developer agent with fixes
4. Re-run AI code reviewer
5. Get approval before proceeding

### If Coverage Target Not Met

```bash
# Identify gaps
pytest --cov=app --cov-report=html
# Open htmlcov/index.html
# Find files below 80%
# Add tests for uncovered lines
```

### If Tests Are Failing

```bash
# Run with verbose output
pytest -vv --tb=long

# Run specific failing test
pytest path/to/test_file.py::test_name -vv

# Check logs for details
```

---

## Estimated Total Time

| Module | Development | Code Review | Total |
|--------|------------|-------------|-------|
| DD-F009 | 6-8 hours | 1 hour | 7-9 hours |
| DD-F010 | 5-7 hours | 40 min | 6-8 hours |
| DD-F011 | 4-5 hours | 40 min | 5-6 hours |
| DD-F012 | 3-4 hours | 40 min | 4-5 hours |
| DD-F013 | 5 weeks | 90 min | 5 weeks |
| **TOTAL** | **~6 weeks** | **~5 hours** | **~6 weeks** |

---

## Contact & Support

**Documentation Location:**
- Design Documents: `/mnt/c/dev/podforger/docs/design/DD-F0*.md`
- Implementation Prompts: `/mnt/c/dev/podforger/docs/prompts/DD-F0*-Implementation-Prompt.md`
- Code Review Prompts: `/mnt/c/dev/podforger/docs/prompts/DD-F0*-Code-Review-Prompt.md`
- Review Reports: `/mnt/c/dev/podforger/docs/reports/DD-F0*-Code-Review-Report.md`

**Last Updated:** 2025-11-08
**Document Version:** 1.0
