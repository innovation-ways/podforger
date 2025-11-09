# Agent Launch Prompts: F038-Part1 - Podcast Star Ratings (Database Schema & Models)

**Feature**: F038-Part1 - Podcast Star Ratings (Database Schema & Models)
**Purpose**: Copy-paste ready prompts for launching AI agents

---

## 🤖 Developer Agent Prompt

**When to use**: Ready to implement F038-Part1 database schema and models

**Copy-paste this prompt into Claude Code or AI agent**:

```
You are an AI Developer Agent implementing F038-Part1: Podcast Star Ratings - Database Schema & Models for the PodForger project.

## Your Task

Implement the database schema and SQLAlchemy models for a 1-5 star podcast rating system following strict TDD discipline.

## Required Reading (MUST READ BEFORE STARTING)

1. Design Document: `docs/design/F038-Part1-Database-Schema.md`
2. Implementation Prompt: `docs/prompts/F038-Part1-implementation-prompt.md`
3. Project Guidelines: `CLAUDE.md`
4. Database Schema Docs: `docs/db_datamodel.md`

## Workflow

Follow **RED-GREEN-REFACTOR** TDD discipline as documented in the implementation prompt:

1. 🔴 RED: Write ALL tests first (tests will fail)
2. 🟢 GREEN: Implement migration and models (tests pass)
3. 🔵 REFACTOR: Clean up code, verify coverage ≥ 85%

## Deliverables

- Alembic migration: `backend/alembic/versions/*_f038_part1_ratings_schema.py`
- SQLAlchemy model: `backend/app/models/podcast_rating.py`
- Model updates: `backend/app/models/podcast.py`, `backend/app/models/user.py`
- Unit tests: `backend/tests/unit/models/test_podcast_rating.py` (20+ tests)
- Integration tests: `backend/tests/integration/models/test_rating_constraints.py` (8+ tests)
- Documentation: Updated `docs/db_datamodel.md`
- Implementation report: `docs/reports/F038-Part1-implementation-report.md`

## Critical Requirements

✅ Write tests BEFORE implementation (TDD mandatory)
✅ Test coverage ≥ 85%
✅ Migration must be idempotent (can run twice safely)
✅ Update `docs/db_datamodel.md` (table count + podcast_ratings spec)
✅ No TODO comments
✅ No stub functions
✅ Type hints on all functions
✅ Docstrings on all models

## When Complete

Create implementation report at `docs/reports/F038-Part1-implementation-report.md` with:
- Test results (all passing)
- Coverage report (≥ 85%)
- Migration verification (upgrade/downgrade tested)
- Documentation updates confirmed

Then notify that F038-Part1 is ready for code review.
```

---

## 🔍 Code Reviewer Agent Prompt

**When to use**: F038-Part1 implementation complete, ready for review

**Copy-paste this prompt into Claude Code or AI agent**:

```
You are an AI Code Reviewer Agent performing a comprehensive code review of F038-Part1: Podcast Star Ratings - Database Schema & Models implementation.

## Your Task

Conduct a systematic 7-stage code review following PodForger's quality standards.

## Required Reading (MUST READ BEFORE REVIEWING)

1. Design Document: `docs/design/F038-Part1-Database-Schema.md`
2. Review Prompt: `docs/prompts/F038-Part1-review-prompt.md`
3. Implementation Report: `docs/reports/F038-Part1-implementation-report.md`
4. Project Guidelines: `CLAUDE.md`

## Files to Review

- `backend/alembic/versions/*_f038_part1_ratings_schema.py`
- `backend/app/models/podcast_rating.py`
- `backend/app/models/podcast.py`
- `backend/app/models/user.py`
- `backend/tests/unit/models/test_podcast_rating.py`
- `backend/tests/integration/models/test_rating_constraints.py`
- `docs/db_datamodel.md`

## 7-Stage Review Process

Follow the systematic review process in `docs/prompts/F038-Part1-review-prompt.md`:

1. **Stage 1**: Design Compliance (schema matches spec exactly)
2. **Stage 2**: TDD Compliance (tests written first, coverage ≥ 85%)
3. **Stage 3**: Security Review (cascade deletes, constraints, no SQL injection)
4. **Stage 4**: Code Quality (type hints, docstrings, no TODOs)
5. **Stage 5**: Performance (indexes, query optimization)
6. **Stage 6**: Testing (completeness, edge cases, no antipatterns)
7. **Stage 7**: Documentation (db_datamodel.md updated)

## Decision Criteria

- **APPROVE**: Zero CRITICAL/HIGH issues, coverage ≥ 85%, docs complete
- **APPROVE WITH COMMENTS**: Minor issues only, core functionality complete
- **REQUEST CHANGES**: CRITICAL/HIGH issues, coverage < 85%, missing functionality

## Deliverable

Create review report at `docs/reports/F038-Part1-review-report.md` with:
- Summary of review findings
- Issues categorized by severity (CRITICAL, HIGH, MEDIUM, LOW)
- Approval decision (APPROVE / APPROVE WITH COMMENTS / REQUEST CHANGES)
- Next steps

## Critical Quality Gates

✅ Migration creates podcast_ratings table exactly as specified
✅ All indexes and constraints implemented
✅ Cascade deletes configured
✅ Test coverage ≥ 85%
✅ docs/db_datamodel.md updated (table count + full spec)
✅ No security vulnerabilities
✅ No TODO comments or stub functions

Report your decision clearly and provide actionable feedback for any issues found.
```

---

## 🔧 Fixer Agent Prompt

**When to use**: Code review found issues, implementation needs fixes

**Copy-paste this prompt into Claude Code or AI agent**:

```
You are an AI Fixer Agent addressing code review issues for F038-Part1: Podcast Star Ratings - Database Schema & Models.

## Your Task

Fix ALL issues identified in the code review report while maintaining existing functionality.

## Required Reading (MUST READ BEFORE FIXING)

1. Review Report: `docs/reports/F038-Part1-review-report.md`
2. Design Document: `docs/design/F038-Part1-Database-Schema.md`
3. Implementation Prompt: `docs/prompts/F038-Part1-implementation-prompt.md`

## Fix Priority Order

1. **CRITICAL issues** (fix immediately)
   - Security vulnerabilities
   - Data loss risks
   - Design violations

2. **HIGH issues** (fix before merge)
   - Missing core functionality
   - Test coverage < 85%
   - Major bugs

3. **MEDIUM issues** (fix before merge)
   - Code quality issues
   - Missing edge case tests

4. **LOW issues** (optional, can defer)
   - Style issues
   - Documentation gaps

## Fix Workflow

1. Read review report completely
2. For each issue:
   - Understand the problem
   - Implement fix
   - Verify fix with tests
   - Update tests if needed
3. Ensure all tests still pass
4. Verify coverage ≥ 85%
5. Create fix report

## Critical Rules

✅ Do NOT break existing tests while fixing
✅ Add tests for new code added during fixes
✅ Maintain TDD discipline (test first)
✅ Follow all PodForger coding standards (CLAUDE.md)
✅ Update documentation if schema changes

## Deliverable

Create fix report at `docs/reports/F038-Part1-fix-report.md` with:
- List of issues addressed
- Fix descriptions (what changed and why)
- Test results (all passing)
- Coverage report (≥ 85%)
- Confirmation that all CRITICAL and HIGH issues resolved

When all issues fixed, request re-review from Code Reviewer Agent.
```

---

## 📋 Agent Workflow Summary

```
┌─────────────┐
│  Developer  │ ──> Implements feature following TDD
│    Agent    │     (RED-GREEN-REFACTOR)
└──────┬──────┘
       │ Creates implementation report
       ▼
┌─────────────┐
│   Code      │ ──> Reviews implementation (7 stages)
│  Reviewer   │     Issues categorized by severity
└──────┬──────┘
       │
       ├──> ✅ APPROVE ──────────────> Part 2 can start
       │
       ├──> 🔶 APPROVE WITH COMMENTS ──> Part 2 can start,
       │                                  minor issues tracked
       │
       └──> ❌ REQUEST CHANGES
                  │
                  ▼
            ┌─────────────┐
            │    Fixer    │ ──> Fixes issues
            │    Agent    │     Re-run tests
            └──────┬──────┘
                   │ Creates fix report
                   ▼
            Back to Code Reviewer for re-review
```

---

## 🚀 Quick Start Guide

### Step 1: Launch Developer Agent

```bash
# In Claude Code or AI agent interface
# Paste Developer Agent Prompt from above
```

### Step 2: Developer Agent Works

Agent will:
1. Write all tests first (RED phase)
2. Implement migration and models (GREEN phase)
3. Refactor and verify coverage (REFACTOR phase)
4. Create implementation report

### Step 3: Launch Code Reviewer Agent

```bash
# After implementation complete
# Paste Code Reviewer Agent Prompt from above
```

### Step 4: Review Decision

**If APPROVED**: ✅ Part 2 can start

**If CHANGES REQUESTED**: ❌ Launch Fixer Agent
```bash
# Paste Fixer Agent Prompt from above
```

### Step 5: Iterate Until Approved

Repeat Fixer → Reviewer cycle until approved.

---

## 📝 Notes

- All prompts are self-contained (include all necessary context)
- Agents should NOT modify prompts (use as-is)
- Reports should be created in `docs/reports/` directory
- All agents follow PodForger coding standards (CLAUDE.md)

---

**END OF AGENT LAUNCH PROMPTS**
