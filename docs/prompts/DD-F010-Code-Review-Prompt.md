# DD-F010: API User Endpoints - Code Review Prompt

## Task Overview

You are tasked with performing a comprehensive code review of the **User API Endpoints test implementation**. The AI developer has implemented ~50 integration tests for 3 user-facing endpoint modules, including the critical podcast creation workflow.

**Design Document:** `/mnt/c/dev/podforger/docs/design/DD-F010-API-User-Endpoints-TDD.md`
**Implementation Prompt:** `/mnt/c/dev/podforger/docs/prompts/DD-F010-Implementation-Prompt.md`

---

## Review Scope

### Test Files to Review (3 files)

```
tests/integration/api/
├── test_podcast_wizard_api.py (25-30 tests)
├── test_rss_sources_api.py (15-20 tests)
└── test_user_profile_api.py (10-15 tests)
```

### Source Files Being Tested (3 files)

```
app/api/v1/
├── podcast_wizard.py (65 lines) - Target: ≥90% coverage (critical)
├── rss_sources.py (43 lines) - Target: ≥80% coverage
└── user_profile.py (52 lines) - Target: ≥80% coverage
```

---

## Code Review Checklist

### 1. Coverage Requirements (CRITICAL)

**Verify:**
- [ ] podcast_wizard.py: ≥90% coverage (critical user journey)
- [ ] rss_sources.py: ≥80% coverage
- [ ] user_profile.py: ≥80% coverage

**Run:**
```bash
pytest tests/integration/api/ \
  --cov=app/api/v1/podcast_wizard \
  --cov=app/api/v1/rss_sources \
  --cov=app/api/v1/user_profile \
  --cov-report=term-missing
```

**Expected:**
```
app/api/v1/podcast_wizard.py    65     6   90.77%  ✅
app/api/v1/rss_sources.py       43     8   81.40%  ✅
app/api/v1/user_profile.py      52     9   82.69%  ✅
```

**If podcast_wizard.py <90% OR others <80%:** REJECT

### 2. Critical Workflow Testing (Podcast Wizard)

**Complete Podcast Creation Workflow**
- [ ] End-to-end workflow test exists
- [ ] Test creates podcast with all required fields
- [ ] Test verifies scheduled tasks created
- [ ] Test validates segment_mix rules
- [ ] Test checks publication_schedule

**Cover Image Upload**
- [ ] Valid image upload tested (JPEG, PNG, WebP)
- [ ] Invalid image type rejection tested
- [ ] Image size validation tested (>10MB rejected)
- [ ] Image dimensions validation tested
- [ ] Base64 preview generation tested
- [ ] Placeholder image generation tested

**Caster References**
- [ ] List caster templates tested
- [ ] Filter by gender tested
- [ ] Avatar retrieval tested (binary stream)
- [ ] Voice sample retrieval tested (binary stream)

**Content Areas**
- [ ] List content areas tested
- [ ] Authentication required tested

### 3. Ownership & Authorization

**RSS Sources**
- [ ] Users can only list their own RSS sources
- [ ] Users cannot access others' RSS sources (403)
- [ ] User isolation tested with multiple users

**User Profile**
- [ ] Users can only access their own profile
- [ ] Profile updates only affect own data
- [ ] Preferences scoped to user

### 4. Input Validation

**Podcast Wizard**
- [ ] Segment mix validation (4 rules tested)
- [ ] Publication schedule validation (ISO 8601)
- [ ] Cover image validation (type, size, dimensions)
- [ ] Required fields validation

**RSS Sources**
- [ ] URL format validation
- [ ] Duplicate RSS source detection

**User Profile**
- [ ] Email format validation
- [ ] Field length limits

### 5. File Upload Security

**Cover Images**
- [ ] MIME type validation
- [ ] File size limits enforced
- [ ] Binary data stored correctly
- [ ] No path traversal vulnerabilities

### 6. Test Quality

**Test Structure**
- [ ] Test names descriptive
- [ ] Docstrings explain purpose
- [ ] Arrange-Act-Assert pattern

**Test Independence**
- [ ] Database cleanup after tests
- [ ] No shared state
- [ ] Can run in parallel

**Fixtures**
- [ ] `client_user` fixture used
- [ ] Test image files created
- [ ] Podcast/caster/content_area fixtures

---

## Review Process

### Step 1: Automated Checks (5 minutes)

```bash
# Run tests
pytest tests/integration/api/test_podcast_wizard_api.py -v
pytest tests/integration/api/test_rss_sources_api.py -v
pytest tests/integration/api/test_user_profile_api.py -v

# Coverage
pytest tests/integration/api/ --cov=app/api/v1 --cov-report=html

# Count
pytest tests/integration/api/ --collect-only | grep "test session"
```

### Step 2: Critical Workflow Review (15 minutes)

1. Find complete podcast workflow test
2. Verify all steps covered
3. Check scheduling integration
4. Validate segment mix rules

### Step 3: Security Review (10 minutes)

1. File upload validation
2. User data isolation
3. Input sanitization

### Step 4: Generate Report (10 minutes)

---

## Rejection Criteria

- [ ] podcast_wizard.py <90% coverage
- [ ] rss_sources.py OR user_profile.py <80% coverage
- [ ] Missing complete workflow test
- [ ] Missing cover image validation tests
- [ ] Missing user isolation tests
- [ ] <40 total tests implemented
- [ ] ANY tests failing

---

## Report Template

```markdown
# DD-F010: API User Endpoints - Code Review Report

**Reviewer:** [Your Name/AI]
**Date:** [YYYY-MM-DD]

## Executive Summary

- **Total Tests:** [Number] / ~50 expected
- **Coverage:**
  - podcast_wizard.py: [X]% / 90% target
  - rss_sources.py: [X]% / 80% target
  - user_profile.py: [X]% / 80% target
- **Status:** ✅ APPROVED / ⚠️ APPROVED WITH CHANGES / ❌ REJECTED

## Critical Workflow Testing

### Podcast Creation Workflow
✅ PASS / ❌ FAIL
[Comments]

### Cover Image Upload
✅ PASS / ❌ FAIL
[Comments]

## Coverage Analysis

| File | Coverage | Status |
|------|----------|--------|
| podcast_wizard.py | [X]% | [✅/❌] |
| rss_sources.py | [X]% | [✅/❌] |
| user_profile.py | [X]% | [✅/❌] |

## Security Review

### File Upload Security
[Comments]

### User Data Isolation
[Comments]

## Detailed Findings

### High Priority
[P0/P1 issues]

### Medium Priority
[P2 issues]

### Low Priority
[P3 issues]

## Acceptance Decision

**DECISION:** ✅ APPROVED / ⚠️ APPROVED WITH CHANGES / ❌ REJECTED

**Rationale:** [Explain]

---

**Output:** `/mnt/c/dev/podforger/docs/reports/DD-F010-Code-Review-Report.md`
```

---

**Estimated Time:** 40 minutes
**Priority:** CRITICAL
