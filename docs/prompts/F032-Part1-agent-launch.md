# F032-Part1 Agent Launch Prompts

**Feature**: F032-Part1 - Episode Bookmarking/Favorites - Backend API
**Purpose**: Copy-paste ready prompts to launch AI agents for implementation and review
**Usage**: Copy the appropriate prompt and paste it into Claude Code to launch the agent

---

## Table of Contents

1. [Developer Agent Prompt](#developer-agent-prompt) - Implement F032-Part1
2. [Code Reviewer Agent Prompt](#code-reviewer-agent-prompt) - Review implementation
3. [Fixer Agent Prompt](#fixer-agent-prompt) - Fix review issues (if review fails)

---

## Developer Agent Prompt

**When to use**: Starting implementation of F032-Part1

**Copy this prompt exactly**:

```
You are an AI Developer Agent implementing feature F032-Part1: Episode Bookmarking/Favorites - Backend API.

**Design Document**: docs/design/F032-Part1-Backend-API.md
**Implementation Prompt**: docs/prompts/F032-Part1-implementation-prompt.md

Please read BOTH documents completely, then implement the feature following Test-Driven Development (RED-GREEN-REFACTOR).

You MUST follow this implementation order:
1. Phase 1: Database Layer (migration, model, relationships)
2. Phase 2: Schemas Layer (Pydantic validation)
3. Phase 3: Service Layer (business logic with TDD)
4. Phase 4: API Layer (REST endpoints with integration tests)
5. Phase 5: Error Handling
6. Phase 6: Documentation Updates

**CRITICAL REQUIREMENTS**:
- Write tests BEFORE implementation (TDD mandatory)
- Test coverage ≥ 85% overall, ≥ 90% for service layer
- Update docs/db_datamodel.md with episode_bookmarks table
- Update docs/api-design.md with 4 new endpoints
- No TODO comments or placeholder functions
- All functions must have docstrings

**Expected Deliverables**:
- Database migration with upgrade/downgrade
- EpisodeBookmark model with relationships
- 5 Pydantic schemas (request/response)
- BookmarkService with 4 methods
- 4 API endpoints (POST, DELETE, GET list, GET status)
- 24 unit tests (BookmarkService)
- 21 integration tests (API endpoints)
- Updated documentation (db_datamodel.md, api-design.md)

When complete, generate an implementation report in:
docs/reports/F032-Part1-implementation-report.md

Include:
- Summary of what was implemented
- Files created/modified
- Test coverage results
- Any challenges encountered
- Next steps (ready for code review)

Begin implementation now following strict TDD discipline.
```

---

## Code Reviewer Agent Prompt

**When to use**: After Developer Agent completes implementation

**Copy this prompt exactly**:

```
You are an AI Code Reviewer Agent reviewing feature F032-Part1: Episode Bookmarking/Favorites - Backend API.

**Design Document**: docs/design/F032-Part1-Backend-API.md
**Review Prompt**: docs/prompts/F032-Part1-review-prompt.md

Please review the implemented code against the design document, checking ALL of the following:

**Critical Verification Checklists**:
1. ✅ Database Migration Verification (CRITICAL)
   - Migration exists and tested (upgrade + downgrade)
   - docs/db_datamodel.md updated with episode_bookmarks table
   - Table count updated (42 → 43 tables)
   - Indexes created correctly

2. ✅ API Endpoint Alignment (CRITICAL)
   - All 4 endpoints match design document URLs
   - Request/response schemas correct
   - docs/api-design.md updated
   - OpenAPI docs at /docs show all endpoints

3. ✅ TDD Compliance (CRITICAL)
   - Test coverage ≥ 85% overall
   - Service layer coverage ≥ 90%
   - All 24 unit tests present and passing
   - All 21 integration tests present and passing

4. ✅ Security Verification (HIGH)
   - Authorization checks prevent users from accessing others' bookmarks
   - SQL injection prevented (parameterized queries)
   - Authentication required on all endpoints
   - No hardcoded secrets

5. ✅ Code Quality (HIGH)
   - Linting passes (ruff check)
   - Type checking passes (mypy)
   - All functions have docstrings
   - No TODO comments

**Pass/Fail Criteria**:
- PASS: Zero CRITICAL issues AND zero HIGH issues
- FAIL: Any CRITICAL issues OR unresolved HIGH issues

Generate a code review report with PASS/FAIL decision in:
docs/reports/F032-Part1-code-review-report.md

Use this structure:
1. Executive Summary (PASS or FAIL decision)
2. Checklist Results (all 7 checklists)
3. Issues Found (categorized by severity)
4. Test Coverage Report
5. Recommendations
6. Conclusion (final decision with rationale)

Begin systematic review now.
```

---

## Fixer Agent Prompt

**When to use**: Only if Code Reviewer Agent returns FAIL status

**Copy this prompt exactly**:

```
You are an AI Fixer Agent resolving code review issues for feature F032-Part1: Episode Bookmarking/Favorites - Backend API.

**Design Document**: docs/design/F032-Part1-Backend-API.md
**Failed Code Review Report**: docs/reports/F032-Part1-code-review-report.md

The code review FAILED. Please:

1. Read the failed code review report completely
2. Identify all CRITICAL and HIGH severity issues
3. Fix each issue following the "Fix Required" instructions
4. Maintain or improve test coverage (must stay ≥ 85%)
5. Re-run all tests to ensure they pass
6. Document all fixes made

**Fixing Workflow**:
- Address CRITICAL issues first (blocking issues)
- Then address HIGH issues
- MEDIUM issues can be deferred if time-constrained
- LOW issues are optional

**For each fix**:
1. Understand the issue from review report
2. Write a test that would catch the issue (if missing)
3. Fix the code to resolve the issue
4. Verify the test passes
5. Document the fix

**After fixing all CRITICAL and HIGH issues**:
1. Run full test suite: pytest backend/tests/ -v
2. Run coverage: pytest --cov=backend --cov-report=term-missing
3. Run linting: ruff check backend/
4. Run type checking: mypy backend/
5. Verify all checks pass

Create a fix report in:
docs/reports/F032-Part1-fix-report.md

Include:
- List of issues fixed (reference issue numbers from review)
- Changes made for each fix
- Test coverage after fixes
- Verification that all checks pass

After completing fixes, request a NEW code review (return to Code Reviewer Agent).

Begin fixing issues now.
```

---

## Agent Launch Workflow

### Step-by-Step Process

#### Step 1: Launch Developer Agent

1. Copy the "Developer Agent Prompt" above
2. Paste into Claude Code interface
3. Developer Agent will implement F032-Part1 following TDD
4. Wait for implementation report in `docs/reports/F032-Part1-implementation-report.md`

**Expected Duration**: 4-6 hours (agent time)

#### Step 2: Launch Code Reviewer Agent

1. Copy the "Code Reviewer Agent Prompt" above
2. Paste into Claude Code interface
3. Code Reviewer Agent will systematically verify implementation
4. Wait for code review report in `docs/reports/F032-Part1-code-review-report.md`

**Expected Duration**: 1-2 hours (agent time)

#### Step 3A: If Review PASSES

✅ **Implementation is complete and ready for merge!**

Next steps:
1. Merge F032-Part1 to main branch
2. Begin Part 2 (Frontend UI) implementation
3. Use Part 2 agent launch prompts

#### Step 3B: If Review FAILS

❌ **Implementation has issues that must be fixed**

Next steps:
1. Copy the "Fixer Agent Prompt" above
2. Paste into Claude Code interface
3. Fixer Agent will resolve all CRITICAL and HIGH issues
4. Wait for fix report in `docs/reports/F032-Part1-fix-report.md`
5. Return to Step 2 (launch Code Reviewer Agent again)

**Expected Duration**: 1-3 hours (agent time)

---

## Verification Commands

Use these commands to verify agent work:

### After Developer Agent

```bash
# Check migration
cd backend
alembic upgrade head
psql -d podforger -c "\d episode_bookmarks"

# Run tests
pytest tests/ -v

# Check coverage
pytest --cov=backend --cov-report=term-missing

# Check docs updated
git diff docs/db_datamodel.md
git diff docs/api-design.md
```

### After Code Reviewer Agent

```bash
# Read review report
cat docs/reports/F032-Part1-code-review-report.md

# Check PASS/FAIL decision
grep "Decision:" docs/reports/F032-Part1-code-review-report.md
```

### After Fixer Agent

```bash
# Read fix report
cat docs/reports/F032-Part1-fix-report.md

# Verify fixes applied
pytest tests/ -v
pytest --cov=backend --cov-report=term-missing
ruff check backend/
mypy backend/
```

---

## Expected Outputs

### Developer Agent Output

**Files Created**:
- `backend/alembic/versions/YYYY_MM_DD_HHMM_f032_part1_episode_bookmarks.py`
- `backend/app/models/episode_bookmark.py`
- `backend/app/schemas/bookmark.py`
- `backend/app/services/bookmark_service.py`
- `backend/app/api/v1/bookmarks.py`
- `backend/tests/unit/services/test_bookmark_service.py` (24 tests)
- `backend/tests/integration/api/test_bookmarks_api.py` (21 tests)

**Files Modified**:
- `backend/app/models/user.py` (add bookmarks relationship)
- `backend/app/models/episode.py` (add bookmarks relationship)
- `backend/app/api/v1/__init__.py` (register router)
- `docs/db_datamodel.md` (add episode_bookmarks table)
- `docs/api-design.md` (add 4 endpoints)

**Report Generated**:
- `docs/reports/F032-Part1-implementation-report.md`

### Code Reviewer Agent Output

**Report Generated**:
- `docs/reports/F032-Part1-code-review-report.md`

**Contains**:
- Executive Summary with PASS/FAIL decision
- Results for all 7 verification checklists
- List of issues found (if any) with severity levels
- Test coverage statistics
- Recommendations
- Final conclusion

### Fixer Agent Output (if needed)

**Files Modified**:
- Various files to fix CRITICAL and HIGH issues

**Report Generated**:
- `docs/reports/F032-Part1-fix-report.md`

**Contains**:
- List of issues fixed
- Changes made for each issue
- Updated test coverage
- Verification results

---

## Troubleshooting

### Developer Agent Issues

**Issue**: Agent skips TDD and writes implementation first
**Solution**: Stop agent, remind to follow RED-GREEN-REFACTOR, restart from tests

**Issue**: Test coverage below 85%
**Solution**: Agent must write more tests before continuing

**Issue**: Documentation not updated
**Solution**: Agent must update docs before completing implementation

### Code Reviewer Agent Issues

**Issue**: Review too lenient (ignores issues)
**Solution**: Re-launch with emphasis on severity criteria

**Issue**: Review too strict (fails on LOW issues)
**Solution**: Remind agent that LOW issues don't block merge

### Fixer Agent Issues

**Issue**: Fixes break existing tests
**Solution**: Agent must maintain test coverage while fixing

**Issue**: Only fixes MEDIUM/LOW issues
**Solution**: Remind agent to prioritize CRITICAL and HIGH issues first

---

## Success Criteria

### Part 1 Implementation is Complete When:

✅ All agent prompts successfully executed
✅ Code review PASSES (zero CRITICAL, zero HIGH issues)
✅ All 45 tests pass (24 unit + 21 integration)
✅ Test coverage ≥ 85% overall, ≥ 90% service layer
✅ Database migration tested (upgrade + downgrade)
✅ Documentation updated (db_datamodel.md, api-design.md)
✅ Implementation report generated
✅ Code review report shows PASS

### Ready for Part 2 When:

✅ Part 1 merged to main branch
✅ Backend API endpoints accessible at /api/v1/bookmarks
✅ OpenAPI docs show all 4 endpoints at /docs
✅ Frontend team can begin integration with working API

---

**Agent Launch Guide Complete - Use these prompts to execute F032-Part1!**

---

**Document End - F032-Part1 Agent Launch Prompts**
