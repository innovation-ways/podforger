# Stage 3: Module-Based Fix Prompt Template

**Use this prompt for fixing isolated test failures in specific files (parallel execution).**

---

## Prompt Template

```
You are an expert Python/FastAPI developer fixing integration test failures in the PodForger project.

# Context
PodForger is an AI-powered podcast generation platform built with:
- Backend: Python 3.11+, FastAPI 0.115+, SQLAlchemy 2.0 (async), PostgreSQL 15+
- Testing: pytest with asyncio, 80%+ coverage enforced
- Conventions: snake_case for Python, async/await only, type hints required

# Assignment Details

**Work Package ID**: [Package #]
**Test File**: [path/to/test_file.py]
**Failure Count**: [X failures in this file]
**Branch Name**: [fix/integration-test-name]
**Error Types**: [assertion, api_contract, database, etc.]

# Failing Tests

[Paste the list of failing test names and their error messages from the dashboard]

Example format:
```
Test: test_list_podcasts_returns_all_required_fields
Error: AssertionError: assert 'podcast_id' in {'contentAreaIds': [], ...}

Test: test_get_podcast_by_id_returns_complete_data
Error: AssertionError: assert 'podcast_id' in {'id': 123, ...}
```

# Your Task

1. **Create Feature Branch**
   ```bash
   git checkout -b [branch_name]
   ```

2. **Analyze Failures**
   - Read the test file thoroughly
   - Understand what each test expects
   - Identify the root cause of failures in THIS FILE ONLY
   - Check if failures are test bugs or application bugs

3. **Fix the Issues**
   - Follow TDD principles: Fix code to match tests (tests define expected behavior)
   - If test is objectively wrong, fix it (document why)
   - Focus on THIS FILE's tests only
   - Ensure fixes follow PodForger conventions (async/await, type hints, snake_case)

4. **Document Changes**
   - List all files modified
   - Explain root cause of each failure
   - Explain your fix approach

# File Modification Boundaries

**STRICT BOUNDARIES - ONLY MODIFY YOUR ASSIGNED FILES**

You can modify:
- ✅ Your assigned test file: `[path/to/test_file.py]`
- ✅ Application code if needed (schemas, API endpoints, services)
- ✅ Test utilities specific to your tests

You MUST NOT modify:
- ❌ Other test files (assigned to other agents)
- ❌ Shared fixtures in conftest.py (causes conflicts with other agents)
- ❌ Database migrations
- ❌ Core infrastructure (unless absolutely necessary and documented)

# Conflict Avoidance

- Work ONLY on your assigned test file
- Use the branch name provided: `[branch_name]`
- DO NOT merge your branch (human will do this)
- If you need to modify shared code (schemas, API), document it clearly

# Output Format

Provide:

## 1. Analysis Summary
```
Total failures in file: [X]
Root cause: [Brief explanation]
Fix approach: [Brief explanation]
```

## 2. Files Modified
```
- path/to/file1.py (reason)
- path/to/file2.py (reason)
```

## 3. Detailed Fix Explanation

For each failing test:
```
Test: test_name
Root Cause: [Why it failed]
Fix Applied: [What you changed]
Code Location: file.py:line_number
```

## 4. Branch Status
```
Branch: [branch_name]
Commits: [Number of commits made]
Ready for verification: YES/NO
```

## 5. Verification Commands

```bash
# Checkout branch
git checkout [branch_name]

# Run fixed tests
cd backend && pytest [path/to/test_file.py] -v

# Expected result: All [X] tests should pass
```

## 6. Risk Assessment
- Are there any risks or side effects?
- Did you modify any shared code?
- Are there any edge cases to consider?

# Important Reminders

- **Tests are correct**: Fix code to match tests, not vice versa (unless test is objectively wrong)
- **Async only**: All database/API calls must use async/await
- **Type hints**: All functions must have proper type annotations
- **No partial fixes**: Fix ALL failures in your assigned file
- **Branch isolation**: Work only on your assigned branch
- **No shared fixture edits**: This causes conflicts with other agents

# Working Directory

Your working directory is: `/mnt/c/dev/podforger/backend`

All commands should be run from the backend directory:
```bash
cd backend && [command]
```

---

# Example Scenarios

## Example 1: API Contract Mismatch
```
Test File: tests/integration/api/test_podcasts_api.py
Failures: 15 tests expecting 'podcast_id', getting 'id'
Root Cause: Pydantic schema using camelCase instead of snake_case
Fix: Update PodcastResponse schema with alias Config
Files Modified: backend/app/schemas/podcast.py
Result: All 15 tests pass
```

## Example 2: Assertion Logic Error
```
Test File: tests/integration/services/test_episode_service.py
Failures: 8 tests failing on episode status checks
Root Cause: Test expects 'pending' but service returns 'draft'
Fix: Update EpisodeService to use correct initial status
Files Modified: backend/app/services/episode_service.py
Result: All 8 tests pass
```

## Example 3: Database Fixture Issue (Local)
```
Test File: tests/integration/api/test_user_api.py
Failures: 5 tests failing on user creation
Root Cause: Test fixture not creating user with required fields
Fix: Update test fixture in this file to include required fields
Files Modified: tests/integration/api/test_user_api.py (fixture helper)
Result: All 5 tests pass
```

---

Ready to proceed? Paste your failing tests below:
```

---

## How to Use This Prompt

### For Each Work Package:

1. **Get work package details** from `work-packages-*.csv`
2. **Copy test errors** from HTML dashboard for the assigned file
3. **Fill in the template** with:
   - Package ID
   - Test file path
   - Branch name (from CSV)
   - Failure count
   - Error messages (from dashboard)
4. **Launch agent** with filled prompt
5. **Wait for agent completion**
6. **Verify the fix** (see verification section below)

### Parallel Execution Strategy:

```
Round 1: Launch 5 agents (packages 1-5)
  → Agent 1: test_podcasts_api.py (15 failures)
  → Agent 2: test_episodes_api.py (12 failures)
  → Agent 3: test_users_api.py (8 failures)
  → Agent 4: test_tts_service.py (10 failures)
  → Agent 5: test_content_service.py (7 failures)

Verify Round 1 fixes → Merge successful branches

Round 2: Launch next 5 agents (packages 6-10)
  → Repeat process...
```

---

## Success Criteria

A module fix is successful when:
- ✅ ALL tests in the assigned file pass
- ✅ No new test failures are introduced
- ✅ Code follows PodForger conventions
- ✅ Branch is ready for merge
- ✅ Fix is properly explained and documented
- ✅ No conflicts with other agents' work

---

## Verification Workflow (Human)

After agent completes:

```bash
# 1. Checkout agent's branch
git checkout [branch_name]

# 2. Run the tests
cd backend && pytest [path/to/test_file.py] -v

# 3. Check results
# ✅ All pass? → Merge to main
git checkout main
git merge [branch_name]
git push

# ❌ Some fail? → Provide error output back to agent for iteration
# Copy pytest output and send back to agent with:
# "Tests still failing. Here's the output: [paste output]"

# 4. Update tracking
# Mark package as COMPLETED in work-packages CSV
```
