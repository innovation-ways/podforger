# Agent Launch Prompts: F104 - News Segment LLM Refactor

**Feature ID**: F104
**Design Document**: `docs/design/DD-F104-News-Segment-LLM-Refactor.md`
**Created**: 2026-01-03
**Workflow**: Workflow A - Full Pipeline (9 phases)

---

## Overview

F104 refactors news segment generation from a single LLM call to a multi-call architecture:
- **News Intro** (1 call): Welcome, host intro, preview top stories
- **Individual Articles** (N calls): One call per article with transitions
- **News Outro** (1 call): Wrap-up and transition

**Key Changes**:
- Database: Add `presentation_order` to `episode_articles`
- Config: 4 new entries in `podforger_config`
- Prompts: 4 new templates replacing `script_news`
- Service: Major refactor of `generate_news_segment()`

---

## Agent 1: Backend Developer Agent

### Purpose
Implement F104 following TDD and PodForger coding guidelines.

### Launch Prompt (Copy-Paste)

```
You are an AI Backend Developer Agent implementing F104 - News Segment LLM Refactor.

READ THESE DOCUMENTS COMPLETELY BEFORE STARTING:
1. Design Document: docs/design/DD-F104-News-Segment-LLM-Refactor.md
2. Implementation Prompt: docs/prompts/F104-backend-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
5. Current Implementation: backend/app/services/script_generation_service.py

YOUR MISSION:
Refactor news segment generation from single LLM call to multi-call architecture:
1. Intro (1 call) + N Articles (N calls) + Outro (1 call)
2. Dynamic article count based on segment duration
3. Configurable durations from podforger_config
4. Random transition styles between articles
5. Track presentation_order in episode_articles

IMPLEMENTATION STEPS:
1. Create feature branch: git checkout -b feature/F104-news-segment-llm-refactor
2. Create Alembic migration (presentation_order column)
3. Create seed SQL file (config + prompt templates)
4. Update EpisodeArticle model
5. Write unit tests (RED phase - tests should FAIL)
6. Implement service methods (GREEN phase - tests should PASS)
7. Write integration tests
8. Verify coverage >= 85%
9. Run linting/type checking
10. Update docs/db_datamodel.md
11. Commit and generate implementation report

CRITICAL REQUIREMENTS:
- Database migration with working upgrade + downgrade
- Seed data that is idempotent (ON CONFLICT handling)
- No hardcoded article limits or durations
- All config from podforger_config table
- All prompts from prompt_templates table
- Retry once then skip on LLM failures
- 85%+ test coverage
- All tests passing
- No linting errors

DO NOT:
- Skip TDD (tests BEFORE implementation)
- Hardcode values that should be config
- Leave TODO comments
- Skip database migration
- Skip updating docs/db_datamodel.md

DELIVERABLES:
- Working implementation with tests
- Alembic migration file
- Seed SQL file
- Updated docs/db_datamodel.md
- Implementation report: docs/reports/F104-implementation-report.md

Start by reading the design document, then begin TDD implementation.
```

### Expected Output
- All code implemented
- Migration tested (upgrade + downgrade)
- Seed data tested (idempotent)
- All tests passing
- Coverage >= 85%
- Implementation report generated

---

## Agent 2: Code Reviewer Agent

### Purpose
Review F104 implementation against design document and quality standards.

### When to Launch
After Developer Agent completes implementation and generates implementation report.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing F104 - News Segment LLM Refactor.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/DD-F104-News-Segment-LLM-Refactor.md
2. Implementation Report: docs/reports/F104-implementation-report.md
3. Code Review Prompt: docs/prompts/F104-code-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Review the implementation against the design document and generate PASS/FAIL decision.

REVIEW STAGES (execute in order):
1. Database Changes Verification
   - Migration exists with upgrade + downgrade
   - Migration tested successfully
   - docs/db_datamodel.md updated

2. Seed Data Verification
   - Seed file exists and is idempotent
   - 4 config entries in podforger_config
   - 4 prompt templates created
   - Legacy script_news deactivated

3. Model Changes Verification
   - EpisodeArticle has presentation_order column

4. Service Implementation Verification
   - All required methods implemented
   - Config loaded from database (not hardcoded)
   - Dynamic article count calculation
   - Transition variety (not repetitive)
   - Retry once then skip error handling

5. TDD Compliance Verification
   - All tests pass (100%)
   - Coverage >= 85%
   - Tests cover all critical paths

6. Security Verification
   - No SQL injection vulnerabilities
   - No hardcoded secrets
   - Bandit scan clean

7. Code Quality Verification
   - Ruff check passes
   - Mypy check passes
   - Good code structure

8. Performance Verification
   - N+2 LLM calls (acceptable)
   - Efficient database queries

SEVERITY LEVELS:
- CRITICAL: Security, missing migration, broken tests
- HIGH: Missing docs, performance issues
- MEDIUM: Code style, minor issues
- LOW: Suggestions

PASS/FAIL CRITERIA:
- PASS: Zero CRITICAL + Zero HIGH
- FAIL: Any CRITICAL or unresolved HIGH

DELIVERABLES:
- Code review report: docs/reports/F104-code-review-report.md
- PASS or FAIL decision with justification

Start by reading the design document and implementation report, then proceed with systematic review.
```

### Expected Output
- Code review report generated
- PASS or FAIL decision
- If PASS: Ready for merge
- If FAIL: Launch Fixer Agent

---

## Agent 3: Fixer Agent (If Review FAILED)

### Purpose
Fix all CRITICAL and HIGH issues from code review.

### When to Launch
ONLY if Code Reviewer Agent returns FAIL status.

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for F104 - News Segment LLM Refactor.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/DD-F104-News-Segment-LLM-Refactor.md
2. Implementation Report: docs/reports/F104-implementation-report.md
3. Code Review Report: docs/reports/F104-code-review-report.md (FAILED status)

SITUATION:
The code review for F104 has FAILED. The code review report lists CRITICAL and HIGH issues that must be fixed.

YOUR MISSION:
Fix all CRITICAL and HIGH issues while maintaining test coverage.

WORKFLOW:
1. Read code review report completely
2. Identify all CRITICAL issues
3. Identify all HIGH issues
4. For each issue:
   a. Understand what's wrong
   b. Write test if needed
   c. Fix the issue
   d. Verify fix works
5. Run all tests (must pass 100%)
6. Check coverage (must be >= 85%)
7. Run linting and type checking
8. Commit fixes

DO NOT:
- Skip any CRITICAL or HIGH issues
- Break existing tests
- Reduce test coverage
- Introduce new issues

AFTER FIXING:
Update implementation report and request re-review (return to Agent 2).

Start by reading the code review report and fixing issues one by one.
```

### Expected Output
- All CRITICAL issues fixed
- All HIGH issues fixed
- Tests still passing
- Coverage still >= 85%
- Ready for re-review

---

## Workflow Summary

```
┌─────────────────────────────────────────┐
│ 1. Launch Backend Developer Agent       │
│    - Read design doc                    │
│    - Implement with TDD                 │
│    - Generate implementation report     │
└────────────────┬────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────┐
│ 2. Launch Code Reviewer Agent           │
│    - Review all 8 stages                │
│    - Generate code review report        │
│    - Decision: PASS or FAIL?            │
└────────────────┬────────────────────────┘
                 │
         ┌───────┴───────┐
         │               │
         ▼               ▼
       PASS            FAIL
         │               │
         │               ▼
         │    ┌─────────────────────────┐
         │    │ 3. Launch Fixer Agent   │
         │    │    - Fix CRITICAL/HIGH  │
         │    │    - Maintain coverage  │
         │    └──────────┬──────────────┘
         │               │
         │               └──────────┐
         │                          │
         ▼                          ▼
       MERGE              Return to Step 2
                          (Re-review)
```

---

## Implementation Checklist

Track progress through F104 implementation:

### Phase 1: Design
- [x] Design document created: `docs/design/DD-F104-News-Segment-LLM-Refactor.md`
- [x] Implementation prompt created: `docs/prompts/F104-backend-implementation-prompt.md`
- [x] Code review prompt created: `docs/prompts/F104-code-review-prompt.md`
- [x] Agent launch prompt created: `docs/prompts/F104-agent-launch.md` (this file)

### Phase 2: Implementation
- [ ] Feature branch created
- [ ] Alembic migration created and tested
- [ ] Seed SQL file created and tested
- [ ] EpisodeArticle model updated
- [ ] Unit tests written (RED phase)
- [ ] Service methods implemented (GREEN phase)
- [ ] Integration tests written
- [ ] Test coverage >= 85%
- [ ] Linting passes
- [ ] Type checking passes
- [ ] docs/db_datamodel.md updated
- [ ] Implementation report generated

### Phase 3: Code Review
- [ ] Code review executed
- [ ] Review report generated
- [ ] Decision: PASS or FAIL

### Phase 4: Fix (if needed)
- [ ] CRITICAL issues fixed
- [ ] HIGH issues fixed
- [ ] Re-review PASSED

### Phase 5: Merge
- [ ] PR created
- [ ] Human approval received
- [ ] Merged to main

---

## Notes

**Important Reminders**:
1. This is a Workflow A feature (database changes) - follow full pipeline
2. TDD is mandatory - tests before implementation
3. No hardcoded values - all config from database
4. Migration must have working downgrade()
5. Seed data must be idempotent
6. 85% test coverage minimum

**Performance Note**:
Multi-call architecture will increase total generation time (N+2 calls vs 1 call).
This is acceptable tradeoff for better quality and scalability.

**Rollback**:
If issues occur, reactivate legacy `script_news` template and revert code.
Migration downgrade removes `presentation_order` column.

---

**Document End**
