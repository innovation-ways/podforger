# Example: Ready-to-Use Agent Prompt

**This is a real, working example you can copy and use RIGHT NOW.**

---

## 🎯 Target: Package #1 (24 failures)

**File**: `tests/integration/services/test_user_profile_service.py`
**Branch**: `fix/integration-test_user_profile_service`

---

## 📋 Copy This Prompt (Fill in Error Messages)

```
You are an expert Python/FastAPI developer fixing integration test failures in the PodForger project.

# Context
PodForger is an AI-powered podcast generation platform built with:
- Backend: Python 3.11+, FastAPI 0.115+, SQLAlchemy 2.0 (async), PostgreSQL 15+
- Testing: pytest with asyncio, 80%+ coverage enforced
- Conventions: snake_case for Python, async/await only, type hints required

# Assignment Details

**Work Package ID**: 1
**Test File**: tests/integration/services/test_user_profile_service.py
**Failure Count**: 24 failures
**Branch Name**: fix/integration-test_user_profile_service
**Error Types**: other

# Failing Tests

Below are the 24 failing tests from this file. Each test shows the test name and its error message.

## TO FILL IN:
Open the HTML dashboard at:
tests/output/dashboards/test-dashboard-integration-20251121_112728.html

Use browser search (Ctrl+F) to find "test_user_profile_service"

For each failure, copy:
1. Test name (e.g., test_get_profile_success)
2. Full error message

Paste them below in this format:

```
Test: test_example_name_1
Error: [Full error traceback here]

Test: test_example_name_2
Error: [Full error traceback here]

... (all 24 tests)
```

[PASTE ALL 24 TEST ERRORS HERE - GET THEM FROM HTML DASHBOARD]

# Your Task

1. **Create Feature Branch**
   ```bash
   cd /mnt/c/dev/podforger
   git checkout -b fix/integration-test_user_profile_service
   ```

2. **Analyze Failures**
   - Read backend/tests/integration/services/test_user_profile_service.py thoroughly
   - Understand what each of the 24 tests expects
   - Identify the root cause pattern (are they all related?)

3. **Fix ALL 24 Failures**
   - Follow TDD principles: Fix code to match tests (tests define expected behavior)
   - Likely files to modify:
     * backend/app/services/user_profile_service.py
     * backend/app/schemas/user_profile.py
     * backend/app/models/user.py (if needed)
   - Ensure all fixes follow PodForger conventions:
     * async/await for all DB and API calls
     * Type hints on all functions
     * snake_case naming
     * Proper error handling

4. **Document Everything**
   - List every file you modified and why
   - Explain the root cause of failures
   - Show code snippets of key changes

# File Modification Boundaries

**YOU CAN MODIFY:**
- ✅ tests/integration/services/test_user_profile_service.py (your assigned test file)
- ✅ backend/app/services/user_profile_service.py (application service)
- ✅ backend/app/schemas/user_profile.py (Pydantic schemas)
- ✅ backend/app/models/user.py (SQLAlchemy models)
- ✅ Any other app code needed to fix these 24 tests

**YOU MUST NOT MODIFY:**
- ❌ Other test files (assigned to other agents - will cause conflicts)
- ❌ backend/tests/conftest.py (shared fixtures - will conflict with other agents)
- ❌ backend/tests/integration/conftest.py (shared integration fixtures)
- ❌ Database migrations (requires separate workflow)
- ❌ Core infrastructure without documentation

# Output Format

Please provide your analysis and fix in this format:

## 1. Analysis Summary
```
Total failures in file: 24
Root cause: [Brief explanation of why these tests are failing]
Fix approach: [High-level strategy for fixing]
```

## 2. Files Modified
List each file you modified with brief reason:
```
- backend/app/services/user_profile_service.py (fixed async methods)
- backend/app/schemas/user_profile.py (corrected field names)
- tests/integration/services/test_user_profile_service.py (fixed test data)
```

## 3. Detailed Fix Explanation

For each of the 24 failing tests, provide:
```
Test: test_example_name
Root Cause: [Why it failed]
Fix Applied: [What you changed]
Code Location: file.py:line_number
```

## 4. Key Code Changes

Show the most important code changes with before/after:
```python
# Before (causing failures)
def old_code():
    ...

# After (fixed)
async def new_code():
    ...
```

## 5. Branch Status
```
Branch: fix/integration-test_user_profile_service
Commits: [How many commits you made]
All 24 tests should now pass: YES
Ready for verification: YES
```

## 6. Verification Commands

Provide the exact commands to verify your fix:
```bash
# Checkout the branch
cd /mnt/c/dev/podforger
git checkout fix/integration-test_user_profile_service

# Run the tests
cd backend
pytest tests/integration/services/test_user_profile_service.py -v

# Expected result: 24/24 tests PASS
```

## 7. Risk Assessment
- Did you modify any shared code that other agents might use?
- Are there any potential side effects?
- Any edge cases to be aware of?

# Important Reminders

- **Tests are correct**: Fix the application code to match what tests expect
- **Only change test if objectively wrong**: If a test has wrong logic, document why
- **Complete all 24 fixes**: Don't leave partial work
- **Async only**: All database/API operations must use async/await
- **Type hints required**: All functions need proper type annotations
- **Document your reasoning**: Explain WHY you made each change

# Working Directory

Your working directory is: `/mnt/c/dev/podforger/backend`

All commands should be run from backend directory.

# Project Context

PodForger is a podcast generation platform with:
- Users create podcasts from RSS feeds
- AI generates multi-speaker scripts
- TTS converts to audio
- User profiles track preferences and usage

The user_profile_service likely handles:
- User profile CRUD operations
- Profile updates and validation
- User preferences management
- Profile data retrieval

Refer to existing code in backend/app/services/ for patterns.

---

Ready to proceed? Start by reading the test file and understanding what the 24 tests are checking.
```

---

## 🔍 How to Fill In the Error Messages

### Step 1: Open the HTML Dashboard

```bash
# In your browser, open:
file:///mnt/c/dev/podforger/tests/output/dashboards/test-dashboard-integration-20251121_112728.html
```

### Step 2: Search for Your Test File

1. Press `Ctrl+F` (or `Cmd+F` on Mac)
2. Type: `test_user_profile_service`
3. Browser will highlight all matches

### Step 3: Copy Each Test Failure

For each highlighted failure:

1. **Test Name**: Copy from the bold text (e.g., `test_get_profile_success`)
2. **Error Message**: Click "Show full error" button
3. Copy the entire error traceback
4. Paste into prompt in this format:

```
Test: test_get_profile_success
Error:
self = <test_user_profile_service.TestUserProfile object at 0x7f123456>
client = <httpx.AsyncClient object at 0x7f234567>

    @pytest.mark.asyncio
    async def test_get_profile_success(self, client: AsyncClient):
        response = await client.get("/api/v1/user/profile")
        assert response.status_code == 200
>       assert "user_id" in response.json()
E       AssertionError: assert 'user_id' in {'userId': 123, ...}

backend/tests/integration/services/test_user_profile_service.py:45: AssertionError
```

### Step 4: Repeat for All 24 Tests

Continue scrolling through the dashboard, copying each test's error message.

### Step 5: Paste All Into Prompt

Replace the `[PASTE ALL 24 TEST ERRORS HERE]` section with your copied errors.

---

## ✅ What You'll Get Back from Agent

After 20-30 minutes, the agent should provide:

1. **Analysis**: "All 24 tests failing because API returns camelCase but tests expect snake_case"

2. **Files Modified**:
   - `backend/app/schemas/user_profile.py` (added alias config)
   - `backend/app/services/user_profile_service.py` (fixed return types)

3. **Code Changes**: Before/after code snippets

4. **Verification Command**:
   ```bash
   cd backend && pytest tests/integration/services/test_user_profile_service.py -v
   ```

5. **Status**: "All 24 tests should now pass: YES"

---

## 🧪 How to Verify the Fix

```bash
# 1. Checkout the agent's branch
cd /mnt/c/dev/podforger
git checkout fix/integration-test_user_profile_service

# 2. Run the tests
cd backend
pytest tests/integration/services/test_user_profile_service.py -v

# 3. Check the output
# ✅ If all 24 pass:
#    → Merge the branch
#    → Update tracking CSV
#    → Move to next package

# ❌ If some still fail:
#    → Copy the new error messages
#    → Send back to agent: "4 tests still failing: [paste errors]"
#    → Agent will iterate and fix
```

---

## 📊 Merge the Fix

```bash
# All 24 tests pass? Merge it!
git checkout main
git merge fix/integration-test_user_profile_service
git push

# Update the CSV
# Open: tests/output/analysis/work-packages-20251121_112728.csv
# Package 1: Status = COMPLETED → MERGED
```

---

## 🚀 Launch Next Agent

Now do the same for Package #2:
- Test file: `test_article_classification_service.py`
- Failures: 19
- Branch: `fix/integration-test_article_classification_service`

Copy the prompt template, fill in errors from dashboard, launch!

---

## 💡 Pro Tip: Batch Creation

Create all 5 prompts at once:
1. Copy template 5 times
2. Fill in package details (1-5)
3. Fill in error messages from dashboard
4. Save as `agent-1-prompt.txt` through `agent-5-prompt.txt`
5. Launch all 5 agents simultaneously!

This way, all 5 agents work in parallel while you wait. Much faster than sequential!

---

**That's it! You now have everything you need to start fixing tests.**

**Next steps:**
1. Copy the prompt template above
2. Open the HTML dashboard
3. Copy the 24 error messages
4. Paste into prompt
5. Launch agent
6. Wait 20-30 minutes
7. Verify and merge
8. Move to next package

**Good luck! 🎉**
