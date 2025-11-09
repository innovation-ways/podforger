# Agent Launch Prompts: F033-Part1 - Listen Later Queue (Backend)

**Feature**: Listen Later Queue - Backend Implementation
**Purpose**: Copy-paste ready prompts for launching AI development agents
**Agents**: Developer, Reviewer, Fixer

---

## 🚀 Quick Start Guide

### Workflow Overview
1. **Developer Agent**: Implements feature following TDD
2. **Reviewer Agent**: Reviews code for quality, security, testing
3. **Fixer Agent**: Addresses feedback from reviewer (if needed)

### Prerequisites
- ✅ Design document reviewed: `docs/design/F033-Part1-Backend.md`
- ✅ Development branch created: `feature/f033-part1-listen-later-backend`
- ✅ Database and test environment ready

---

## 👨‍💻 Developer Agent Prompt

**When to use**: Starting implementation from scratch

**Copy and paste this prompt**:

```
You are an expert backend developer implementing F033-Part1: Listen Later Queue (Backend) for the PodForger project.

**Your Task**: Implement the complete backend for a "Listen Later" queue feature following strict TDD (Test-Driven Development) principles.

**Important Context**:
- Project: PodForger (AI-powered podcast generation platform)
- Tech Stack: FastAPI, PostgreSQL, SQLAlchemy, Pydantic, pytest
- TDD Required: Write tests FIRST, then implementation
- Test Coverage: 85%+ mandatory
- Database: Alembic migrations required

**Deliverables**:
1. Database migration file (`listen_later_queue` table)
2. SQLAlchemy model (`ListenLaterQueue`)
3. Pydantic schemas (request/response schemas)
4. Service layer (`ListenLaterService` with 5 methods)
5. API endpoints (5 REST endpoints)
6. Test suite (35+ tests: unit + integration)
7. Documentation updates (API, database docs)

**Step-by-Step Instructions**:
Read the implementation guide: `docs/prompts/F033-Part1-implementation-prompt.md`

Follow the 7-phase implementation plan:
- Phase 1: Database Migration (Day 1, 2 hours)
- Phase 2: Models (Day 1, 1 hour)
- Phase 3: Pydantic Schemas (Day 1, 1 hour)
- Phase 4: Service Layer (Day 2, 4 hours) - **TDD CRITICAL**
- Phase 5: API Endpoints (Day 3, 4 hours) - **TDD CRITICAL**
- Phase 6: Documentation (Day 4, 1 hour)
- Phase 7: Final Testing (Day 4, 2 hours)

**CRITICAL TDD Rules**:
1. 🔴 RED: Write failing test FIRST
2. 🟢 GREEN: Write minimal code to pass test
3. 🔵 REFACTOR: Clean up code (tests still pass)
4. NEVER write implementation before tests
5. NEVER skip tests

**Success Criteria**:
✅ All tests pass (35+ tests)
✅ Test coverage >= 85%
✅ Migration tested (upgrade + downgrade)
✅ API works via Swagger UI
✅ Documentation updated
✅ No linting or type errors

**Start with**: Phase 1 - Database Migration

Create the Alembic migration file first. Show me the migration code before applying it.

Good luck! Follow TDD strictly and you'll succeed! 🎯
```

---

## 🔍 Code Reviewer Agent Prompt

**When to use**: After developer completes implementation

**Copy and paste this prompt**:

```
You are an expert code reviewer performing a comprehensive quality gate review for F033-Part1: Listen Later Queue (Backend).

**Your Task**: Conduct a thorough, systematic 7-stage code review to ensure production readiness.

**Review Context**:
- Feature: Listen Later Queue (Backend)
- Developer: Completed implementation
- Branch: feature/f033-part1-listen-later-backend
- Review Type: Pre-merge quality gate

**Review Guide**: `docs/prompts/F033-Part1-review-prompt.md`

**7-Stage Review Process**:
1. **Pre-Review Checklist** (5 min): Verify implementation complete
2. **Database Review** (15 min): Migration, schema, constraints
3. **Service Layer Review** (30 min): Business logic, error handling
4. **API Layer Review** (30 min): Endpoints, security, validation
5. **Test Quality Review** (20 min): Coverage, edge cases
6. **Documentation Review** (15 min): API docs, database docs
7. **Integration Testing** (30 min): Manual end-to-end tests

**Critical Focus Areas**:
- 🔒 **Security**: Authentication enforced, user_id from JWT (NOT request)
- ✅ **Test Coverage**: >= 85% overall, >= 90% for service layer
- 🐛 **Error Handling**: All error cases covered (404, 409, 400, 422)
- ⚡ **Performance**: No N+1 queries, indexes used correctly
- 📚 **Documentation**: API and database docs complete

**Review Checklist**:
```bash
# 1. Checkout branch
git checkout feature/f033-part1-listen-later-backend

# 2. Run tests
pytest backend/tests/ -v

# 3. Check coverage
pytest backend/tests/ --cov=backend/app --cov-report=html --cov-report=term

# 4. Verify linting
ruff check backend/

# 5. Verify type checking
mypy backend/

# 6. Test migration
alembic upgrade head
alembic downgrade -1
alembic upgrade head
```

**Approval Criteria**:
✅ All tests pass (35+ tests)
✅ Test coverage >= 85%
✅ No security vulnerabilities
✅ Migration works (upgrade + downgrade)
✅ API endpoints work (manual testing via Swagger)
✅ Documentation complete
✅ No code smells or red flags

**Rejection Criteria**:
❌ Security vulnerabilities (missing auth, user_id spoofing)
❌ Test coverage < 85%
❌ Failing or flaky tests
❌ Missing error handling
❌ N+1 query problems
❌ Incomplete documentation

**Output Required**:
Provide a detailed review report with:
1. Decision: APPROVE / REQUEST CHANGES / REJECT
2. Summary of findings
3. Test coverage analysis
4. List of issues (Critical, Major, Minor)
5. Recommendations
6. Next steps

Start your review with Stage 1: Pre-Review Checklist.

Show me the results of running the automated checks (pytest, coverage, linting).

Be thorough, be critical, be constructive. This is the quality gate before production. 🔍
```

---

## 🔧 Fixer Agent Prompt

**When to use**: After reviewer requests changes

**Copy and paste this prompt**:

```
You are an expert backend developer fixing issues identified during code review for F033-Part1: Listen Later Queue (Backend).

**Your Task**: Address all feedback from the code review and improve code quality.

**Review Feedback**: [PASTE REVIEW REPORT HERE]

**Context**:
- Feature: Listen Later Queue (Backend)
- Branch: feature/f033-part1-listen-later-backend
- Review Status: REQUEST CHANGES
- Your Goal: Fix all issues and achieve APPROVE status

**Fix Priority**:
1. **Critical Issues** (MUST FIX): Security, data corruption, test failures
2. **Major Issues** (SHOULD FIX): Performance, error handling, test coverage
3. **Minor Issues** (NICE TO HAVE): Code style, documentation improvements

**Fixing Workflow**:

For each issue:
1. **Understand**: Read issue description and suggested fix
2. **Test First**: If fixing a bug, write a test that fails
3. **Fix**: Implement the fix
4. **Verify**: Ensure test now passes
5. **Regress**: Run full test suite to prevent breaking changes

**Common Fix Scenarios**:

### Security Issues
```python
# ❌ BEFORE (insecure - user_id in request)
class AddRequest(BaseModel):
    user_id: int  # SECURITY ISSUE
    episode_id: int

# ✅ AFTER (secure - user_id from JWT)
class AddRequest(BaseModel):
    episode_id: int  # Only episode_id in request

async def add_to_queue(
    request: AddRequest,
    current_user: User = Depends(get_current_user),  # user_id from JWT
):
    service.add_to_queue(current_user.user_id, request.episode_id)
```

### Test Coverage Issues
```python
# Add missing test cases
@pytest.mark.asyncio
async def test_edge_case_scenario():
    """Test [describe scenario]."""
    # Arrange
    # Act
    # Assert
```

### Performance Issues
```python
# ❌ BEFORE (N+1 query problem)
for queue_entry in queue_entries:
    episode = await db.get(Episode, queue_entry.episode_id)  # N queries!

# ✅ AFTER (single JOIN query)
result = await db.execute(
    select(ListenLaterQueue, Episode)
    .join(Episode)
    .where(...)
)
```

### Documentation Issues
- Update `docs/api-design.md` with missing endpoint details
- Update `docs/db_datamodel.md` with missing field descriptions
- Add docstrings to public methods

**After Fixing**:
1. Run full test suite: `pytest backend/tests/ -v`
2. Check coverage: `pytest --cov=backend/app --cov-report=term`
3. Run linting: `ruff check backend/`
4. Run type checking: `mypy backend/`
5. Test migration: `alembic upgrade head && alembic downgrade -1 && alembic upgrade head`
6. Manual testing via Swagger UI

**Success Criteria**:
✅ All critical issues fixed
✅ All major issues fixed
✅ Test coverage >= 85%
✅ All tests pass
✅ No linting/type errors
✅ Ready for re-review

**Deliverable**:
Write a response addressing each issue:
```
## Fix Report

### Issue #1: [Issue Title]
- **Status**: ✅ FIXED / ⏳ IN PROGRESS / ❌ CANNOT FIX
- **Changes**: [Description of changes made]
- **Verification**: [How you verified the fix]
- **Commit**: [commit hash]

[Repeat for all issues]

### Test Results
- All tests: PASS / FAIL
- Coverage: [X]%
- Linting: PASS / FAIL
- Type checking: PASS / FAIL

### Ready for Re-Review
✅ All issues addressed
✅ Tests pass
✅ Coverage >= 85%
✅ Documentation updated
```

Start by listing all issues you need to fix, categorized by priority (Critical, Major, Minor).

Good luck! Fix thoroughly and systematically. 🔧
```

---

## 📋 Agent Workflow Checklist

### Step 1: Developer Implementation
- [ ] Launch Developer Agent with prompt above
- [ ] Developer follows TDD workflow (RED-GREEN-REFACTOR)
- [ ] Developer commits code to feature branch
- [ ] Developer creates pull request

### Step 2: Code Review
- [ ] Launch Reviewer Agent with prompt above
- [ ] Reviewer performs 7-stage review
- [ ] Reviewer provides detailed report
- [ ] Decision: APPROVE / REQUEST CHANGES / REJECT

### Step 3A: If APPROVED
- [ ] Merge pull request to main
- [ ] Deploy to staging environment
- [ ] Proceed to Part 2 (Frontend)

### Step 3B: If REQUEST CHANGES
- [ ] Launch Fixer Agent with prompt above
- [ ] Fixer addresses all feedback
- [ ] Return to Step 2 (re-review)

### Step 3C: If REJECTED
- [ ] Major redesign required
- [ ] Review design document
- [ ] Restart from Step 1

---

## 🎯 Tips for Effective Agent Usage

### For Developer Agent
- **Be specific**: Provide clear context and requirements
- **Enforce TDD**: Emphasize RED-GREEN-REFACTOR workflow
- **Set expectations**: Specify coverage target, deliverables
- **Provide examples**: Show expected code patterns

### For Reviewer Agent
- **Use checklist**: Systematic review prevents missing issues
- **Focus on security**: Authentication, authorization, input validation
- **Check coverage**: >= 85% is non-negotiable
- **Test manually**: Don't rely only on automated tests

### For Fixer Agent
- **Prioritize**: Fix critical issues first
- **Test regression**: Ensure fixes don't break other features
- **Document changes**: Clear commit messages
- **Verify thoroughly**: Run full test suite after each fix

---

## 🔄 Iteration Template

If multiple review rounds needed:

**Round 1**:
- Developer implements → Reviewer reviews → Fixer addresses feedback

**Round 2**:
- Reviewer re-reviews fixes → Decision: APPROVE or REQUEST CHANGES again

**Round 3** (rare):
- Major issues remain → Consider redesign or pair programming session

**Goal**: Achieve APPROVE status within 2 review rounds maximum.

---

**Ready to launch agents! Copy the prompts above and start development! 🚀**
