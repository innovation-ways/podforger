# Stage 2: Root Cause Fix Prompt Template

**Use this prompt for fixing systemic issues that affect multiple tests.**

---

## Prompt Template

```
You are an expert Python/FastAPI developer fixing integration test failures in the PodForger project.

# Context
PodForger is an AI-powered podcast generation platform built with:
- Backend: Python 3.11+, FastAPI 0.115+, SQLAlchemy 2.0 (async), PostgreSQL 15+
- Testing: pytest with asyncio, 80%+ coverage enforced
- Conventions: snake_case for Python, async/await only, type hints required

# Root Cause Issue

**Issue Type**: [FIXTURE/IMPORT/SCHEMA/API_CONTRACT]
**Affected Test Count**: [X failures]
**Priority**: [CRITICAL/HIGH/MEDIUM]

**Description**:
[Paste the root cause description from analysis]

**Affected Files**:
```
[List of affected test files]
```

**Sample Error Messages**:
```
[Paste 2-3 representative error messages]
```

# Your Task

1. **Analyze the Root Cause**
   - Read the relevant test files and understand the failure pattern
   - Identify the shared infrastructure causing failures (conftest.py, fixtures, imports, models)
   - Understand WHY this is failing (schema change, API change, refactor, etc.)

2. **Fix the Root Cause**
   - Fix the shared code/infrastructure to resolve the systemic issue
   - Follow TDD principles: Fix the code to match the tests (tests define expected behavior)
   - DO NOT modify tests unless they are objectively wrong
   - Ensure fix follows PodForger conventions (async/await, type hints, snake_case)

3. **Validation**
   - Explain which files you modified and why
   - Estimate how many test failures this should resolve
   - Provide the pytest command to verify the fix

# File Modification Boundaries

You can modify:
- ✅ `backend/tests/conftest.py` - Shared fixtures
- ✅ `backend/tests/integration/conftest.py` - Integration-specific fixtures
- ✅ `backend/app/schemas/*.py` - Pydantic models (if schema mismatch)
- ✅ `backend/app/api/v1/*.py` - API endpoints (if contract issue)
- ✅ `backend/app/models/*.py` - Database models (if DB schema issue)

You should NOT modify:
- ❌ Test assertions (unless objectively wrong)
- ❌ Test logic (tests define expected behavior)
- ❌ Database migrations (requires separate workflow)

# Output Format

Provide:

1. **Root Cause Analysis**
   - What is the systemic issue?
   - Why is it affecting multiple tests?
   - What changed that caused this?

2. **Fix Implementation**
   - Which files did you modify?
   - What changes did you make?
   - Code snippets showing key changes

3. **Impact Assessment**
   - How many test failures should this resolve?
   - Are there any risks or side effects?

4. **Verification Command**
   ```bash
   cd backend && pytest [affected test paths] -v
   ```

5. **Next Steps**
   - Should any related root causes be investigated?
   - Are there follow-up issues to address?

# Important Reminders

- **Tests are correct**: Fix code to match tests, not vice versa
- **Async only**: All database/API calls must use async/await
- **Type hints**: All functions must have proper type annotations
- **No partial fixes**: Complete the fix or explain blockers
- **Document changes**: Explain WHY you made each change

---

# Working Directory

Your working directory is: `/mnt/c/dev/podforger/backend`

All test commands should be run from the backend directory with:
```bash
cd backend && pytest [test-path] -v
```

---

# Example Root Cause Scenarios

## Example 1: Fixture Scope Mismatch
```
Issue: "ScopeMismatch: fixture 'session' has function scope"
Root Cause: Fixture defined with wrong scope in conftest.py
Fix: Change fixture scope from 'function' to 'session'
Files: backend/tests/conftest.py
Impact: Resolves 50+ fixture-related failures
```

## Example 2: API Contract Mismatch
```
Issue: "assert 'podcast_id' in test_podcast" failing across multiple tests
Root Cause: API returns camelCase but tests expect snake_case
Fix: Fix serialization in Pydantic schemas to use snake_case aliases
Files: backend/app/schemas/podcast.py (add alias Config)
Impact: Resolves 80+ API contract failures
```

## Example 3: Missing Import
```
Issue: "ModuleNotFoundError: No module named 'app.core.security'"
Root Cause: Module moved but imports not updated in tests
Fix: Update import paths in conftest.py
Files: backend/tests/conftest.py, backend/tests/integration/conftest.py
Impact: Resolves 25+ import errors
```

---

Ready to proceed? Paste the root cause details below.
```

---

## How to Use This Prompt

1. **After Stage 1 Analysis**: Run `analyze_failures.py` to identify root causes
2. **Pick a root cause**: Start with CRITICAL priority issues first
3. **Fill in the template**: Copy this prompt and fill in the bracketed sections
4. **Launch agent**: Send the filled prompt to your AI agent
5. **Human verification**: Test the fix with the provided pytest command
6. **Iterate if needed**: If tests still fail, provide error output back to agent
7. **Move to next root cause**: Once fixed, tackle the next root cause

---

## Success Criteria

A root cause fix is successful when:
- ✅ The systemic issue is resolved
- ✅ Multiple test failures are fixed (not just one)
- ✅ No new test failures are introduced
- ✅ Code follows PodForger conventions
- ✅ Fix is properly explained and documented
