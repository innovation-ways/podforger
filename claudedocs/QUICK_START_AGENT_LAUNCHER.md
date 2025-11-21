# Quick Start: Launch Agents to Fix Tests

**Fast reference for launching AI agents to fix integration test failures.**

---

## 📊 Analysis Results Summary

- **Total Failures**: 358
- **Error Types**:
  - other: 209 failures (58%)
  - assertion: 128 failures (36%)
  - api_contract: 16 failures (4%)
  - database: 4 failures (1%)
  - timeout: 1 failure (<1%)

- **Top 10 Problem Files**:
  1. test_user_profile_service.py (24 failures)
  2. test_article_classification_service.py (19 failures)
  3. test_tts_worker.py (16 failures)
  4. test_episode_publishing_f025.py (15 failures)
  5. test_script_generation_service.py (15 failures)
  6. test_episode_service.py (12 failures)
  7. test_launch_processes_api.py (12 failures)
  8. test_caster_reference_api.py (11 failures)
  9. test_caster_matching_service.py (10 failures)
  10. test_user_podcast_service.py (10 failures)

- **Root Cause Detection**: No systemic root causes detected (failures are spread across files)
- **Strategy**: Skip Stage 2, go directly to Stage 3 (parallel module fixes)

---

## 🚀 Quick Start: Launch First Agent

### Option A: Start with Biggest Problem File

**Target**: `test_user_profile_service.py` (24 failures)

1. **Get failure details from dashboard**:
   - Open: `tests/output/dashboards/test-dashboard-integration-20251121_112728.html`
   - Search for: "test_user_profile_service"
   - Copy all error messages for that file

2. **Use this prompt** (copy/paste to your AI agent):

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

[PASTE THE 24 ERROR MESSAGES FROM THE HTML DASHBOARD HERE]

# Your Task

1. **Create Feature Branch**
   ```bash
   cd /mnt/c/dev/podforger
   git checkout -b fix/integration-test_user_profile_service
   ```

2. **Analyze Failures**
   - Read backend/tests/integration/services/test_user_profile_service.py
   - Understand what each test expects
   - Identify root cause of failures

3. **Fix Issues**
   - Follow TDD: Fix code to match tests
   - Fix ALL 24 failures in this file
   - Use async/await, type hints, snake_case

4. **Document**
   - List files modified
   - Explain root cause
   - Provide verification command

# File Modification Boundaries

You can modify:
- ✅ tests/integration/services/test_user_profile_service.py (your file)
- ✅ backend/app/services/user_profile_service.py (if needed)
- ✅ backend/app/schemas/*.py (if schema issues)
- ✅ backend/app/models/*.py (if model issues)

DO NOT modify:
- ❌ Other test files (assigned to other agents)
- ❌ backend/tests/conftest.py (shared fixtures)
- ❌ Database migrations

# Output Format

Provide:
1. Root cause analysis
2. Files modified (with reasons)
3. Fix explanation for each failure
4. Verification command: `cd backend && pytest tests/integration/services/test_user_profile_service.py -v`
5. Branch ready for merge (YES/NO)

# Working Directory
/mnt/c/dev/podforger/backend

# Important
- Fix ALL 24 tests in this file
- Tests define expected behavior
- Use async/await, type hints
- Branch: fix/integration-test_user_profile_service
```

### Option B: Start with Multiple Agents in Parallel

Launch 5 agents simultaneously for maximum speed:

**Agent 1**: test_user_profile_service.py (24 failures)
**Agent 2**: test_article_classification_service.py (19 failures)
**Agent 3**: test_tts_worker.py (16 failures)
**Agent 4**: test_episode_publishing_f025.py (15 failures)
**Agent 5**: test_script_generation_service.py (15 failures)

For each agent, use the template from Option A but change:
- **Work Package ID**: 1, 2, 3, 4, 5
- **Test File**: (from list above)
- **Failure Count**: (from list above)
- **Branch Name**: fix/integration-[test-file-name]
- **Failing Tests**: (copy from HTML dashboard for that specific file)

---

## 📝 Step-by-Step Process

### 1. Prepare Agent Prompt

```bash
# Open HTML dashboard to see errors
open tests/output/dashboards/test-dashboard-integration-20251121_112728.html

# Or in browser
file:///mnt/c/dev/podforger/tests/output/dashboards/test-dashboard-integration-20251121_112728.html
```

### 2. Get Error Messages for Specific File

In the HTML dashboard:
1. Use browser search (Ctrl+F) to find test file name
2. Copy all error messages for that file
3. Paste into agent prompt

### 3. Launch Agent

Send the filled prompt to your AI agent server

### 4. Wait for Completion

Agent will:
- Create branch
- Analyze failures
- Fix all tests
- Document changes
- Provide verification command

Typical time: 20-30 minutes per agent

### 5. Verify the Fix

```bash
# Checkout agent's branch
cd /mnt/c/dev/podforger
git checkout [branch-name]

# Run tests
cd backend && pytest [test-file-path] -v

# Check results
# ✅ All pass? → Merge
# ❌ Some fail? → Send error output back to agent
```

### 6. Merge if Successful

```bash
git checkout main
git merge [branch-name]
git push
```

### 7. Update Tracking

Open `tests/output/analysis/work-packages-20251121_112728.csv`

Update the row for this package:
- Status: PENDING → COMPLETED → MERGED
- Assigned Agent: [Your agent identifier]
- Notes: [Any observations]

### 8. Launch Next Round

Repeat for next 5 packages from the CSV

---

## 🎯 Recommended Execution Plan

### Round 1: Top 5 Files (89 failures total)
```
Agent 1: Package 1  - test_user_profile_service.py (24)
Agent 2: Package 2  - test_article_classification_service.py (19)
Agent 3: Package 3  - test_tts_worker.py (16)
Agent 4: Package 4  - test_episode_publishing_f025.py (15)
Agent 5: Package 5  - test_script_generation_service.py (15)

Expected time: 30-40 minutes
Expected reduction: 358 → 269 failures
```

### Round 2: Next 5 Files (59 failures total)
```
Agent 1: Package 6  - test_episode_service.py (12)
Agent 2: Package 7  - test_launch_processes_api.py (12)
Agent 3: Package 8  - test_caster_reference_api.py (11)
Agent 4: Package 9  - test_caster_matching_service.py (10)
Agent 5: Package 10 - test_user_podcast_service.py (10)

Expected time: 25-35 minutes
Expected reduction: 269 → 210 failures
```

### Round 3: Next 5 Files (43 failures total)
```
Agent 1: Package 11 - test_user_podcast_api.py (9)
Agent 2: Package 12 - test_dd17_security.py (9)
Agent 3: Package 13 - test_fetch_job_service.py (9)
Agent 4: Package 14 - test_caster_model_updates.py (8)
Agent 5: Package 15 - test_llm_models.py (8)

Expected time: 20-30 minutes
Expected reduction: 210 → 167 failures
```

### Continue until all packages complete...

**Total Rounds Needed**: ~7-8 rounds
**Total Time Estimate**: 3-4 hours (with parallel execution)
**Time Saved vs Sequential**: ~15-20 hours!

---

## 💡 Pro Tips

### 1. Batch Prompt Creation
Create all 5 agent prompts at once before launching:
- `agent-1-prompt.txt`
- `agent-2-prompt.txt`
- `agent-3-prompt.txt`
- `agent-4-prompt.txt`
- `agent-5-prompt.txt`

Then launch all 5 simultaneously.

### 2. Track Progress in Real-Time
Use a simple text file:
```
Round 1: Started 10:00 AM
- Agent 1: IN_PROGRESS (test_user_profile_service)
- Agent 2: IN_PROGRESS (test_article_classification_service)
- Agent 3: IN_PROGRESS (test_tts_worker)
- Agent 4: COMPLETED (test_episode_publishing_f025) ✅
- Agent 5: COMPLETED (test_script_generation_service) ✅

Round 1: Completed 10:35 AM
Failures: 358 → 269 (-89) 🎉
```

### 3. Verify in Batches
Don't wait for all 5 agents to complete before verifying.
As each agent finishes:
1. Verify immediately
2. Merge if successful
3. Move on to next

This keeps momentum going!

### 4. Handle Iterations Efficiently
If a test still fails:
```
Agent: "I fixed test_user_profile_service"
You: Verify → 20/24 pass, 4 still fail

Quick iteration:
"4 tests still failing. Here are the errors: [paste].
Please investigate and fix the remaining issues."

Agent: Provides updated fix
You: Verify → All 24 pass ✅
```

### 5. Monitor for Patterns
If multiple agents hit the same issue:
- Stop current round
- Investigate potential root cause
- Fix root cause first
- Resume parallel execution

---

## 🚨 Common Issues & Solutions

### Issue: Agent can't access test file
**Solution**: Ensure working directory is `/mnt/c/dev/podforger/backend`

### Issue: Tests pass for agent but fail for you
**Solution**: Agent doesn't have database access. Review SQL queries and schema assumptions.

### Issue: Merge conflicts
**Solution**: Review files modified by both agents. Coordinate changes manually.

### Issue: Agent modifies shared fixtures
**Solution**: Reject the change. Ask agent to fix without modifying conftest.py.

### Issue: Too many failures in one file
**Solution**: Break into smaller chunks or give agent more specific guidance.

---

## ✅ Success Checklist

Before launching agents:
- [ ] HTML dashboard is open
- [ ] CSV tracking file is ready
- [ ] Git status is clean
- [ ] You understand the verification process

For each agent:
- [ ] Prompt filled with correct package details
- [ ] Error messages copied from dashboard
- [ ] Branch name is correct
- [ ] Agent has clear boundaries

After each agent completes:
- [ ] Checkout branch
- [ ] Run pytest verification
- [ ] All tests pass
- [ ] Merge to main
- [ ] Update CSV tracking
- [ ] Delete branch (optional)

---

**Ready to start? Launch your first agent now!**

Use the template from Option A above, just fill in the error messages from the HTML dashboard.
