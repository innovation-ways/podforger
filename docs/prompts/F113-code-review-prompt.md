# F113 Code Review Prompt

**Feature:** Content Area Default Podcast Covers
**Design Document:** `docs/design/DD-F113-Content-Area-Default-Covers.md`
**Components:** Backend + Frontend

---

## Overview

You are reviewing the implementation of F113, which adds content-area-specific default podcast covers to the wizard. Review BOTH backend and frontend implementations against the design document.

---

## Review Checklist

### 1. Database Migration Verification ⚠️ CRITICAL

**Triggered when:** ANY code touches database schema

```markdown
[ ] 1.1 Migration File Exists
    - File: backend/alembic/versions/2026_01_*_f113_*.py
    - Has descriptive name including "f113" and "default_cover"
    - upgrade() function is complete
    - downgrade() function is complete

[ ] 1.2 Migration Tested
    - Run: alembic upgrade head (no errors)
    - Run: alembic downgrade -1 (successful rollback)
    - Run: alembic upgrade head (re-apply works)
    - Verify column exists: SELECT column_name FROM information_schema.columns WHERE table_name='content_areas' AND column_name='default_cover_filename';

[ ] 1.3 docs/db_datamodel.md Updated
    - content_areas table section updated
    - New column documented with:
      * Type: VARCHAR(100)
      * Nullable: Yes
      * Description: Filename of default cover image

[ ] 1.4 Column Specification
    - Type: String(100) or VARCHAR(100)
    - Nullable: True
    - No default value (NULL is acceptable)
```

**Auto-Fail Criteria:**
- ❌ Migration exists but `docs/db_datamodel.md` not updated
- ❌ Migration missing `downgrade()` function
- ❌ Column type is not VARCHAR(100) as specified

---

### 2. Seed Data Verification ⚠️ HIGH

**Triggered when:** Seed data modified

```markdown
[ ] 2.1 Seed File Updated
    - File: database/seed/002_content_areas.sql
    - All 11 content areas have default_cover_filename

[ ] 2.2 Correct Filenames
    | Content Area | Expected Filename |
    |--------------|-------------------|
    | Society & Culture | society_culture.png |
    | Health & Wellness | health_wellness.png |
    | Science & Discovery | science_discovery.png |
    | History & Ideas | history_ideas.png |
    | Business & Career | business_career.png |
    | Finance & Investing | finance_investing.png |
    | Technology & AI | tech_ai.png |
    | Lifestyle & Hobbies | lyfestyle_hobbies.png |
    | Parenting & Family | parenting_family.png |
    | Arts & Creativity | arts_creativity.png |
    | News & Current Events | news_events.png |

[ ] 2.3 Idempotent Seed
    - Uses ON CONFLICT DO UPDATE
    - default_cover_filename included in UPDATE clause
    - Can run multiple times without error

[ ] 2.4 Seed Tested
    - Run seed file
    - Verify: SELECT name, default_cover_filename FROM content_areas ORDER BY display_order;
```

**Auto-Fail Criteria:**
- ❌ Missing filenames for any content area
- ❌ Incorrect filenames (typos, wrong mapping)
- ❌ Seed file not idempotent

---

### 3. Backend Model & Schema Verification ⚠️ CRITICAL

```markdown
[ ] 3.1 ContentArea Model
    - File: backend/app/models/content_area.py
    - New column: default_cover_filename = Column(String(100), nullable=True)
    - Column positioned correctly (after is_active, before timestamps)

[ ] 3.2 ContentAreaResponse Schema
    - File: backend/app/schemas/content_area.py (or podcast_wizard.py)
    - New field: default_cover_filename: str | None
    - Serialization alias: serialization_alias="defaultCoverFilename"
    - Default value: = Field(default=None, ...)

[ ] 3.3 All Response Schemas Updated
    - Check if ContentAreaResponse exists in multiple files
    - All instances must have the new field
    - Verify: grep -r "class ContentAreaResponse" backend/app/schemas/
```

**Auto-Fail Criteria:**
- ❌ Model column missing or wrong type
- ❌ Schema field missing or wrong alias
- ❌ Inconsistent schemas (some updated, some not)

---

### 4. API Response Verification ⚠️ CRITICAL

```markdown
[ ] 4.1 API Returns New Field
    - Endpoint: GET /api/v1/podcasts/content-areas
    - Response includes: "defaultCoverFilename" for each content area
    - Value matches database

[ ] 4.2 Admin API Returns New Field
    - Endpoint: GET /api/v1/admin/content-areas
    - Response includes: "defaultCoverFilename"

[ ] 4.3 Null Handling
    - Content areas without default_cover_filename return null (not omitted)
```

**Verification Command:**
```bash
curl -X GET http://localhost:8000/api/v1/podcasts/content-areas \
  -H "Authorization: Bearer <token>" | jq '.[0]'
# Should include "defaultCoverFilename": "filename.png"
```

---

### 5. Frontend Type Verification ⚠️ HIGH

```markdown
[ ] 5.1 TypeScript Types Updated
    - ContentAreaResponse interface includes:
      defaultCoverFilename: string | null;

[ ] 5.2 No Type Errors
    - Run: npm run typecheck (or tsc --noEmit)
    - No errors related to ContentArea types

[ ] 5.3 Consistent Naming
    - Uses camelCase: defaultCoverFilename (not default_cover_filename)
    - Matches backend alias
```

---

### 6. Frontend Utility Functions ⚠️ HIGH

```markdown
[ ] 6.1 getDefaultCoverUrl Function
    - Location: frontend/lib/utils/cover-image.ts
    - Handles null/undefined/empty string inputs
    - Returns correct path format: /assets/podcast_covers/{filename}

[ ] 6.2 fetchImageAsBase64 Function
    - Location: frontend/lib/utils/cover-image.ts
    - Handles fetch errors properly
    - Returns proper base64 data URL format
    - Cleans up FileReader properly

[ ] 6.3 Fallback Function
    - fetchDefaultCoverWithFallback or equivalent
    - Tries primary URL first
    - Falls back to generic default on failure
    - Handles both failures gracefully (returns null)
```

---

### 7. Wizard State Management ⚠️ HIGH

```markdown
[ ] 7.1 isCustomCover State Exists
    - Tracks whether user uploaded a custom cover
    - Initial value: false
    - Set to true when user uploads
    - Set to false when user clears/removes

[ ] 7.2 Content Area Change Handling
    - When content area changes AND isCustomCover is false:
      * Updates coverPreviewUrl to default cover
    - When content area changes AND isCustomCover is true:
      * Does NOT override custom cover

[ ] 7.3 Cover Clear Handling
    - Reverts to content area default (if available)
    - Sets isCustomCover to false
```

---

### 8. Form Submission Logic ⚠️ CRITICAL

```markdown
[ ] 8.1 Custom Cover Submission
    - If isCustomCover is true:
      * Converts coverImage File to base64
      * Sends as coverImageData

[ ] 8.2 Default Cover Submission
    - If isCustomCover is false AND content area has defaultCoverFilename:
      * Fetches image from /assets/podcast_covers/{filename}
      * Converts to base64
      * Sends as coverImageData

[ ] 8.3 Fallback on Failure
    - If default cover fetch fails:
      * Tries generic fallback
      * If fallback fails, proceeds with null (acceptable)

[ ] 8.4 No Empty Submissions
    - Never sends empty string for coverImageData
    - Sends null or valid base64 data URL
```

---

### 9. Static Assets Verification ⚠️ HIGH

```markdown
[ ] 9.1 All PNG Files Exist
    - Directory: frontend/public/assets/podcast_covers/
    - Files verified:
      [ ] society_culture.png
      [ ] health_wellness.png
      [ ] science_discovery.png
      [ ] history_ideas.png
      [ ] business_career.png
      [ ] finance_investing.png
      [ ] tech_ai.png
      [ ] lyfestyle_hobbies.png
      [ ] parenting_family.png
      [ ] arts_creativity.png
      [ ] news_events.png
      [ ] default.png (fallback)

[ ] 9.2 File Sizes Reasonable
    - Each file < 500KB (ideally < 200KB)
    - Total < 5MB

[ ] 9.3 Image Dimensions
    - Minimum: 200x200 pixels (backend validation requirement)
    - Recommended: 400x400 pixels
```

---

### 10. Test Coverage ⚠️ CRITICAL

```markdown
[ ] 10.1 Backend Unit Tests
    - File: backend/tests/unit/models/test_content_area_f113.py
    - Model column tests exist
    - File: backend/tests/unit/schemas/test_content_area_schema_f113.py
    - Schema field tests exist

[ ] 10.2 Backend Integration Tests
    - File: backend/tests/integration/api/test_content_areas_api_f113.py
    - API response tests exist
    - Null handling tests exist

[ ] 10.3 Frontend Unit Tests
    - Utility function tests exist
    - Component tests for default cover logic exist

[ ] 10.4 Frontend E2E Tests
    - Wizard default cover flow tested
    - Custom upload override tested
    - Form submission with default cover tested

[ ] 10.5 Coverage Maintained
    - Backend: pytest --cov shows ≥85%
    - Frontend: npm run test -- --coverage shows adequate coverage
```

**Auto-Fail Criteria:**
- ❌ Test coverage < 85%
- ❌ No tests for critical functionality
- ❌ Tests don't cover error cases

---

### 11. Security Verification ⚠️ HIGH

```markdown
[ ] 11.1 No Path Traversal
    - Frontend: filename is used directly without user input modification
    - Filename comes from trusted backend response

[ ] 11.2 No XSS Vulnerabilities
    - Filename is not rendered as HTML
    - Used only in img src attribute (safe)

[ ] 11.3 Static Files Access
    - PNG files in /public/assets/ are served correctly
    - No authentication required for static assets (expected behavior)
```

---

### 12. TDD Compliance ⚠️ HIGH

```markdown
[ ] 12.1 Tests Written First
    - Git commit history shows tests before implementation
    - Or tests are comprehensive covering all functionality

[ ] 12.2 RED-GREEN-REFACTOR
    - Tests initially failed (RED)
    - Implementation made them pass (GREEN)
    - Code is clean and refactored

[ ] 12.3 All Tests Pass
    - Backend: pytest shows 100% pass rate
    - Frontend: npm run test shows 100% pass rate
    - E2E: All specs pass
```

---

## Severity Levels

### CRITICAL 🔴 (Must Fix Before Merge)

- Migration missing or incorrect
- API response missing new field
- Form submission doesn't include default cover
- Test coverage < 85%
- Security vulnerability

### HIGH 🟠 (Should Fix Before Merge)

- Seed data incorrect
- TypeScript types not updated
- Missing utility functions
- State management issues
- Missing fallback behavior
- `docs/db_datamodel.md` not updated

### MEDIUM 🟡 (Should Fix, Can Defer)

- Code style inconsistencies
- Suboptimal error handling
- Missing edge case tests
- Performance concerns

### LOW ⚪ (Nice to Have)

- Variable naming suggestions
- Code comment improvements
- Refactoring opportunities

---

## Review PASS/FAIL Decision

**PASS:** Zero CRITICAL + Zero HIGH issues
**FAIL:** Any CRITICAL or unresolved HIGH issues

---

## Review Report Template

```markdown
# F113 Code Review Report

**Date:** YYYY-MM-DD
**Reviewer:** AI Code Reviewer Agent
**Decision:** PASS / FAIL

## Summary
[Brief summary of implementation quality]

## Issues Found

### CRITICAL 🔴
[List any critical issues or "None"]

### HIGH 🟠
[List any high-priority issues or "None"]

### MEDIUM 🟡
[List any medium-priority issues or "None"]

### LOW ⚪
[List any low-priority suggestions or "None"]

## Checklist Results

| Category | Status | Notes |
|----------|--------|-------|
| Database Migration | ✅/❌ | |
| Seed Data | ✅/❌ | |
| Backend Model/Schema | ✅/❌ | |
| API Response | ✅/❌ | |
| Frontend Types | ✅/❌ | |
| Utility Functions | ✅/❌ | |
| Wizard State | ✅/❌ | |
| Form Submission | ✅/❌ | |
| Static Assets | ✅/❌ | |
| Test Coverage | ✅/❌ | |
| Security | ✅/❌ | |
| TDD Compliance | ✅/❌ | |

## Files Reviewed

[List all files reviewed]

## Recommendations

[Any recommendations for improvement]
```

---

**Document End**
