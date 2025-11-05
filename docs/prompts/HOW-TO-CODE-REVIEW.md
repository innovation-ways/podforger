# How to Trigger Code Review After Implementation

## Overview

After completing the implementation of a design document, you should trigger a **Code Review Agent** to validate your work before proceeding to the next phase. This ensures quality, catches issues early, and validates that all requirements are met.

---

## Step-by-Step Guide: DD-01 Example

### 1. Complete Implementation

First, ensure you've completed the implementation following the implementation prompt:

```bash
# You should have completed all phases from DD-01-Implementation-Prompt.md:
# ✅ Phase 1: Project Structure
# ✅ Phase 2: Database Configuration
# ✅ Phase 3: TDD - All tests written FIRST
# ✅ Phase 4: SQLAlchemy Models (all 38 tables)
# ✅ Phase 5: Alembic Migrations
# ✅ Phase 6: Test Execution (80%+ coverage)
# ✅ Phase 7: Quality Validation
```

### 2. Run Pre-Review Automated Checks

Before triggering the code review, run basic automated checks to catch obvious issues:

```bash
# Type checking
mypy backend/

# Linting
ruff check backend/
black --check backend/

# Tests with coverage
pytest tests/ -v --cov=backend --cov-report=term-missing

# Migration validation
docker-compose up -d
alembic upgrade head
alembic downgrade base
alembic upgrade head
```

**These should all pass** before requesting code review. Fix any failures first.

### 3. Prepare Context for Code Review Agent

The code review agent needs access to:

- **Design Document**: `docs/design/DD-01-Project-Setup-Database-Foundation.md`
- **Database Schema**: `docs/db_datamodel.md`
- **Implementation Prompt**: `docs/prompts/DD-01-Implementation-Prompt.md`
- **Code Review Prompt**: `docs/prompts/DD-01-Code-Review-Prompt.md`
- **Your Implementation**: All files in `backend/`, `tests/`, `database/migrations/`

### 4. Trigger Code Review Agent

**Option A: Using Claude Code (Recommended)**

Start a new conversation with Claude Code and provide this prompt:

```
I have completed the implementation of DD-01 (Database Foundation) for PodForger.

Please conduct a comprehensive code review following the instructions in:
docs/prompts/DD-01-Code-Review-Prompt.md

Required context:
- Design Document: docs/design/DD-01-Project-Setup-Database-Foundation.md
- Database Schema: docs/db_datamodel.md
- Implementation Prompt: docs/prompts/DD-01-Implementation-Prompt.md

Implementation files to review:
- backend/models/ (all 38 model files)
- backend/database.py
- backend/config.py
- database/migrations/
- tests/unit/test_models.py
- tests/unit/test_relationships.py
- tests/conftest.py

Please provide a detailed code review report following the format specified in the prompt.
```

**Option B: Using Task Agent**

If using the Task tool with a specialized code-reviewer agent:

```python
Task(
    subagent_type="code-reviewer",
    description="Review DD-01 implementation",
    prompt="""
    Conduct a comprehensive code review of DD-01 (Database Foundation) implementation.

    Follow the review checklist in: docs/prompts/DD-01-Code-Review-Prompt.md

    Focus areas:
    1. All 38 database models implemented correctly
    2. Alembic migrations working (upgrade/downgrade)
    3. Test coverage ≥80%
    4. Type checking and linting passing
    5. Database schema compliance with docs/db_datamodel.md

    Provide a detailed report with:
    - Issue severity (🔴 CRITICAL, 🟡 MAJOR, 🟢 MINOR)
    - Specific file locations
    - Recommendations for fixes
    - Approval decision (APPROVED / REQUIRES REVISION)
    """
)
```

### 5. Review the Code Review Report

The code review agent will provide a comprehensive report including:

**Executive Summary**:
```markdown
# DD-01 Code Review Report

## Executive Summary
Overall assessment: APPROVED WITH MINOR REVISIONS

## Review Statistics
- Total files reviewed: 45
- Issues found: 8 (0 critical, 2 major, 6 minor)
- Test coverage: 87%
- Models implemented: 38/38
- Automated checks: PASS
```

**Issues Found**:
```markdown
## Major Issues

### Issue #1: Missing Index on episode_articles
**Severity**: 🟡 MAJOR
**Location**: `backend/models/episode_article.py:15`
**Problem**: Missing composite index on (episode_id, selection_order)
**Expected**: Index for efficient episode article retrieval
**Recommendation**: Add index in model definition and migration
```

**Approval Decision**:
```markdown
## Approval Decision
CONDITIONAL APPROVAL - Address 2 major issues before proceeding to DD-02

Major issues must be fixed:
1. Add missing index on episode_articles
2. Fix cascade delete on user_podcasts

Minor issues can be addressed in future iterations.
```

### 6. Address Issues and Re-Review

**If APPROVED**: Proceed to next design document (DD-02)

**If APPROVED WITH MINOR REVISIONS**:
- Fix minor issues
- Document them for future cleanup
- Proceed to DD-02

**If REQUIRES MAJOR REVISION**:
1. Fix all critical and major issues
2. Re-run automated checks
3. Trigger code review again with prompt:
   ```
   I have addressed the following issues from the previous code review:
   - Issue #1: Added missing index on episode_articles
   - Issue #2: Fixed cascade delete on user_podcasts

   Please re-review DD-01 implementation focusing on these fixes.
   Follow: docs/prompts/DD-01-Code-Review-Prompt.md
   ```

### 7. Document Review Outcome

After approval, document the review outcome:

```bash
# Create review summary file
cat > docs/reviews/DD-01-Review-Summary.md << 'EOF'
# DD-01 Code Review Summary

**Date**: 2025-10-25
**Reviewer**: Claude Code Review Agent
**Outcome**: APPROVED

## Review Statistics
- Files reviewed: 45
- Test coverage: 87%
- Issues found: 8 (2 major, 6 minor)
- All major issues resolved

## Key Validations
✅ All 38 models implemented
✅ Alembic migrations working
✅ Test coverage ≥80%
✅ Type checking passing
✅ Database schema compliant

## Approval
Implementation approved for production.
Ready to proceed to DD-02.
EOF
```

---

## Quick Reference for All Design Documents

Apply the same process for each design document:

| DD | Implementation Prompt | Code Review Prompt | Estimated Review Time |
|----|----------------------|-------------------|---------------------|
| DD-01 | `DD-01-Implementation-Prompt.md` | `DD-01-Code-Review-Prompt.md` | 4.5-5.5 hours |
| DD-02 | `DD-02-Implementation-Prompt.md` | `DD-02-Code-Review-Prompt.md` | 4.5-5.5 hours |
| DD-03 | `DD-03-Implementation-Prompt.md` | `DD-03-Code-Review-Prompt.md` | 5-6 hours |
| DD-04 | `DD-04-Implementation-Prompt.md` | `DD-04-Code-Review-Prompt.md` | 4.5-5.5 hours |
| DD-05 | `DD-05-Implementation-Prompt.md` | `DD-05-Code-Review-Prompt.md` | 5-6 hours |
| DD-06 | `DD-06-Implementation-Prompt.md` | `DD-06-Code-Review-Prompt.md` | 5-6 hours |
| DD-07 | `DD-07-Implementation-Prompt.md` | `DD-07-Code-Review-Prompt.md` | 5-6 hours |
| DD-08 | `DD-08-Implementation-Prompt.md` | `DD-08-Code-Review-Prompt.md` | 5-6 hours |
| DD-09 | `DD-09-Implementation-Prompt.md` | `DD-09-Code-Review-Prompt.md` | 4-5 hours |
| DD-10 | `DD-10-Implementation-Prompt.md` | `DD-10-Code-Review-Prompt.md` | 4-5 hours |
| DD-11 | `DD-11-Implementation-Prompt.md` | `DD-11-Code-Review-Prompt.md` | 4.5-5.5 hours |
| DD-12 | `DD-12-Implementation-Prompt.md` | `DD-12-Code-Review-Prompt.md` | 5-6 hours |

---

## Best Practices

### ✅ DO:
- Run automated checks BEFORE requesting code review
- Provide all required context (design docs, schema, implementation)
- Address all critical and major issues before proceeding
- Document review outcomes

### ❌ DON'T:
- Request review with failing tests
- Skip automated checks
- Ignore major issues and proceed anyway
- Skip documentation of review results

---

## Troubleshooting

**Q: Code review agent says "files not found"**
A: Ensure you're in the project root directory and all paths are correct. Use absolute paths if needed.

**Q: Code review takes too long**
A: The agent may be doing comprehensive analysis. For DD-01, expect 4.5-5.5 hours of review time.

**Q: Review found critical security issues**
A: **STOP**. Do not proceed to next DD. Fix all critical issues immediately and re-review.

**Q: Coverage below 80%**
A: Add more tests to reach 80% threshold. This is a hard requirement.

**Q: Can I proceed with minor issues?**
A: Yes, minor issues can be documented and addressed later. Major/critical issues must be fixed before proceeding.

---

## Example: Complete DD-01 Review Flow

```bash
# 1. Implementation complete (all phases from implementation prompt)
# ... implementation work ...

# 2. Pre-review automated checks
mypy backend/
ruff check backend/
pytest tests/ --cov=backend --cov-report=term-missing
# ✅ All passing

# 3. Trigger code review
# (Use Claude Code with prompt from step 4 above)

# 4. Receive review report
# - 2 major issues found
# - 6 minor issues found
# - Outcome: REQUIRES REVISION

# 5. Fix major issues
# ... fix issues ...

# 6. Re-run automated checks
pytest tests/ --cov=backend --cov-report=term-missing
# ✅ All passing, coverage now 87%

# 7. Request re-review
# (Use Claude Code with re-review prompt)

# 8. Receive approval
# - Outcome: APPROVED
# - Ready for DD-02

# 9. Document and proceed
echo "DD-01 APPROVED - 2025-10-25" > docs/reviews/DD-01-approved.txt
git add .
git commit -m "DD-01: Database Foundation implementation approved"

# 10. Move to DD-02
# Read docs/prompts/DD-02-Implementation-Prompt.md and begin
```

---

**Remember**: Code review is a quality gate. Take it seriously. A thorough review now saves debugging time later.
