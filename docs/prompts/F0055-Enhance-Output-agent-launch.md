# Agent Launch Prompts: F055 - Enhance Podforger Output Audio Files

**Feature ID**: F055
**Design Document**: `docs/design/DD-F055-Enhance-Output.md`
**Created**: 2025-11-09

---

## Overview

This document contains the **copy-paste prompts** to launch each AI agent in sequence for implementing feature F055.

**Workflow**:
1. Launch **Developer Agent** → Implements feature → Generates implementation report
2. Launch **Code Reviewer Agent** → Reviews code → Generates review report (PASS/FAIL)
3. If FAIL: Launch **Fixer Agent** → Fixes issues → Return to step 2

---

## Agent 1: Developer Agent

### Purpose
Implement the enhanced audio file output system following TDD (Test-Driven Development) and PodForger coding guidelines.

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing feature F055: Enhance Podforger Output Audio Files.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/DD-F055-Enhance-Output.md
2. Implementation Prompt: docs/prompts/F0055-Enhance-Output-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Implement structured file naming and relocate output directory for TTS-generated audio files following strict Test-Driven Development (TDD):
- Write tests FIRST (RED phase)
- Write minimal code to pass (GREEN phase)
- Refactor for quality (BLUE phase)

FEATURE SUMMARY:
- Relocate audio output from /tts_service/output to /output
- Implement segment file naming: YYYYMMDD_Episode_<num>_<type>_<order>.mp3
- Implement episode file naming: <sanitized_title>_Episode_<num>.mp3
- Sanitize podcast titles (20 char max, special chars removed)
- Validate all inputs (prevent path traversal, injection)

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ Database queries updated: Add episode_number to POLL_PENDING_SEGMENT, create GET_EPISODE_METADATA
✅ Achieve 85%+ test coverage (90%+ for new file_naming.py module)
✅ All tests must pass
✅ No linting errors (ruff, mypy)
✅ No security issues (bandit clean)
✅ Path security: sanitize titles, validate IDs, prevent directory traversal
✅ Configuration: TTS_OUTPUT_DIR environment variable

WORKFLOW:
1. Create feature branch: git checkout -b feature/F055-enhance-output-audio-files

2. TDD Phase 1 - Write Tests FIRST (RED)
   - Create test file: tts_service/tests/unit/test_file_naming.py
   - Write 10+ test cases (see implementation prompt Section 4, Step 2)
   - Tests MUST cover:
     * Segment path generation (happy path)
     * Episode path generation (happy path)
     * Long title truncation (>20 chars)
     * Special character sanitization (/ \ : * ? " < > |)
     * Input validation (negative IDs, invalid segment_type)
     * Path security (no .., no absolute paths)
     * Date formatting (YYYYMMDD)
   - Run tests: pytest tts_service/tests/unit/test_file_naming.py -v
   - Verify tests FAIL (ImportError expected)

3. TDD Phase 2 - Write Implementation (GREEN)
   - Create file: tts_service/utils/file_naming.py
   - Create file: tts_service/utils/__init__.py
   - Implement FilenameGenerator class with:
     * generate_segment_path() method
     * generate_episode_path() method
     * sanitize_title() method
   - Run tests: pytest tts_service/tests/unit/test_file_naming.py -v
   - Verify tests PASS

4. TDD Phase 3 - Refactor (BLUE)
   - Add input validation (ValueError for invalid inputs)
   - Add comprehensive docstrings (Google style)
   - Add type hints
   - Run tests again - must still PASS

5. Update Database Queries
   - Modify tts_service/db/queries.py:
     * Update POLL_PENDING_SEGMENT: Add "e.episode_number" to SELECT
     * Create GET_EPISODE_METADATA query (JOIN episodes + podcasts)

6. Update segment_processor.py
   - Import FilenameGenerator
   - Modify _store_file(): Use generate_segment_path()
   - Modify _concatenate_episode(): Query GET_EPISODE_METADATA, use generate_episode_path()

7. Update Configuration
   - Modify tts_service/config/settings.py: Add tts_output_dir field (default: /output)
   - Update .env.example: Add TTS_OUTPUT_DIR example

8. Write Integration Tests
   - Create file: tts_service/tests/integration/test_segment_processing_paths.py
   - Test end-to-end path generation with real database

9. Verify Coverage
   - Run: pytest --cov=tts_service --cov-report=term-missing
   - Must show ≥ 85% coverage overall
   - Must show ≥ 90% coverage for file_naming.py

10. Run Linting & Type Checking
    - ruff check tts_service/
    - mypy tts_service/

11. Run Security Scan
    - bandit -r tts_service/
    - Must show no HIGH or CRITICAL issues

12. Manual Testing
    - Verify files created in /output/podcast_<id>/episode_<num>/
    - Verify segment filename format: YYYYMMDD_Episode_<num>_<type>_<order>.mp3
    - Verify episode filename format: <sanitized_title>_Episode_<num>.mp3

13. Commit Changes
    git add .
    git commit -m "Implement F055: Enhance Podforger output audio files

- Relocate audio files from /tts_service/output to /output
- Implement structured segment naming: YYYYMMDD_Episode_<num>_<type>_<order>.mp3
- Implement structured episode naming: <sanitized_title>_Episode_<num>.mp3
- Add FilenameGenerator utility class with validation
- Update segment_processor.py to use new path generation
- Update database queries (episode_number, podcast metadata)
- Add comprehensive tests with 90%+ coverage
- Add path security (sanitization, validation)
- Configure output directory via TTS_OUTPUT_DIR env var

Tests: 10 unit tests, 5 integration tests
Coverage: 90%
Security: Path traversal prevention, title sanitization

Co-Authored-By: Claude <noreply@anthropic.com>"

14. Generate Implementation Report
    - Create file: docs/reports/F055-implementation-report.md
    - Use template: docs/reports/template/Implementation-Report-Template.md
    - Include:
      * Files created/modified
      * Test coverage achieved
      * Any decisions made
      * Any challenges encountered

DELIVERABLES:
- Working code with 85%+ test coverage
- All tests passing
- Database queries updated (not schema)
- Updated configuration (TTS_OUTPUT_DIR)
- Implementation report

DO NOT:
❌ Skip tests
❌ Write implementation before tests
❌ Leave TODO comments
❌ Hardcode output directory path
❌ Skip input validation
❌ Allow unsanitized titles in filenames
❌ Commit broken code

FILES TO CREATE:
- tts_service/utils/file_naming.py (NEW)
- tts_service/utils/__init__.py (NEW)
- tts_service/tests/unit/test_file_naming.py (NEW)
- tts_service/tests/integration/test_segment_processing_paths.py (NEW)

FILES TO MODIFY:
- tts_service/worker/segment_processor.py
- tts_service/db/queries.py
- tts_service/config/settings.py
- .env.example

Start by reading the design document completely, then begin TDD implementation.
```

### Expected Output
- Implementation complete
- File created: `docs/reports/F055-implementation-report.md`
- All tests passing (≥85% coverage)
- Ready for code review

---

## Agent 2: Code Reviewer Agent

### Purpose
Review the implementation against design document and quality standards, generate PASS/FAIL report.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing feature F055: Enhance Podforger Output Audio Files.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/DD-F055-Enhance-Output.md
2. Implementation Report: docs/reports/F055-implementation-report.md
3. Review Prompt: docs/prompts/F0055-Enhance-Output-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Review the implemented code against the design document and PodForger quality standards. Generate a comprehensive code review report with PASS or FAIL decision.

REVIEW STAGES (follow in order):
1. Database Changes Verification ⚠️ CRITICAL (SKIP - N/A for F055)
2. API Endpoint Alignment ⚠️ CRITICAL (SKIP - N/A for F055)
3. TDD Compliance ⚠️ CRITICAL
4. Security Review ⚠️ HIGH
5. Code Quality Review 📊 MEDIUM
6. Performance Review 📊 MEDIUM
7. Implementation Verification 📊 MEDIUM

STAGE 3: TDD COMPLIANCE (CRITICAL)
- Run tests: cd tts_service && pytest -v
- Check coverage: pytest --cov=tts_service --cov-report=term-missing
- Verify ≥85% overall coverage
- Verify ≥90% coverage for file_naming.py
- Verify all required test cases exist (10+ tests):
  * test_generate_segment_path
  * test_generate_episode_path
  * test_episode_path_truncates_long_title
  * test_episode_path_sanitizes_special_characters
  * test_segment_path_validates_positive_ids
  * test_segment_path_validates_segment_type
  * test_sanitize_title_replaces_spaces
  * test_sanitize_title_removes_consecutive_underscores
  * test_date_formatting
  * test_path_structure

STAGE 4: SECURITY REVIEW (HIGH)
- Run bandit: cd tts_service && bandit -r tts_service/ -ll
- Verify path traversal prevention:
  * Check for ".." validation
  * Check for relative path validation (no leading /)
  * Check podcast_id/episode_number are positive integers
- Verify title sanitization:
  * Check special characters removed: / \ : * ? " < > |
  * Check title truncated to 20 chars
  * Check spaces replaced with underscores
  * Check consecutive underscores removed
- Verify segment_type validation:
  * Must be in: intro, news, main_transition, topic, quick_transition, outro

STAGE 5: CODE QUALITY (MEDIUM)
- Run linting: cd tts_service && ruff check tts_service/
- Run type checking: mypy tts_service/
- Verify docstrings (Google style) for all public methods
- Verify type hints on all functions

STAGE 6: PERFORMANCE (MEDIUM)
- Verify GET_EPISODE_METADATA uses JOIN (not N+1 queries)
- Verify POLL_PENDING_SEGMENT includes episode_number (single query)
- Verify no performance regression

STAGE 7: IMPLEMENTATION VERIFICATION (MEDIUM)
- Verify files created:
  * tts_service/utils/file_naming.py
  * tts_service/utils/__init__.py
  * tts_service/tests/unit/test_file_naming.py
  * tts_service/tests/integration/test_segment_processing_paths.py
- Verify files modified:
  * tts_service/worker/segment_processor.py
  * tts_service/db/queries.py
  * tts_service/config/settings.py
  * .env.example
- Verify database queries:
  * POLL_PENDING_SEGMENT includes "e.episode_number"
  * GET_EPISODE_METADATA exists (JOIN episodes + podcasts)
- Verify segment_processor.py:
  * Imports FilenameGenerator
  * _store_file() uses generate_segment_path()
  * _concatenate_episode() uses generate_episode_path()
- Verify configuration:
  * settings.py has tts_output_dir field
  * .env.example has TTS_OUTPUT_DIR

ACCEPTANCE CRITERIA VERIFICATION:
- [ ] Segment files follow format: YYYYMMDD_Episode_<num>_<type>_<order>.mp3
- [ ] Episode files follow format: <sanitized_title>_Episode_<num>.mp3
- [ ] Titles >20 chars truncated correctly
- [ ] Special characters sanitized (/ \ : * ? " < > | removed)
- [ ] Files stored in /output/podcast_<id>/episode_<num>/
- [ ] Path security validated (no .., no injection)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥85%
- [ ] No security vulnerabilities (bandit clean)
- [ ] No linting errors

SEVERITY LEVELS:
🔴 CRITICAL: Missing tests, security vulnerabilities, broken functionality → MUST FIX
🟠 HIGH: Missing validation, incomplete sanitization, performance issues → SHOULD FIX
🟡 MEDIUM: Code style, missing docstrings, edge cases → CAN DEFER
⚪ LOW: Suggestions only → NICE TO HAVE

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues + All acceptance criteria met
❌ FAIL: Any CRITICAL or unresolved HIGH issues

DELIVERABLES:
Generate code review report at: docs/reports/F055-code-review-report.md

The report must include:
- Review summary (all 7 stages)
- Issues found (categorized by severity)
- PASS/FAIL decision with justification
- Verification commands used
- Test coverage percentage
- Security scan results
- Acceptance criteria verification
- Next steps (merge if PASS, fix if FAIL)

Start by reading the design document and implementation report, then proceed with systematic review.
```

### Expected Output
- File created: `docs/reports/F055-code-review-report.md`
- Decision: PASS or FAIL
- If PASS: Code ready for merge
- If FAIL: Launch Fixer Agent (see below)

---

## Agent 3: Fixer Agent (Launch Only If Review FAILED)

### Purpose
Fix all CRITICAL and HIGH issues identified in code review report.

### When to Launch
**ONLY launch if Code Reviewer Agent returned FAIL status.**

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for feature F055: Enhance Podforger Output Audio Files.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/DD-F055-Enhance-Output.md
2. Implementation Report: docs/reports/F055-implementation-report.md
3. Code Review Report: docs/reports/F055-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for feature F055 has FAILED. The code review report contains a list of CRITICAL and HIGH severity issues that MUST be fixed before the code can be merged.

YOUR MISSION:
Fix all CRITICAL and HIGH issues identified in the code review report while maintaining test coverage and code quality.

COMMON ISSUES FOR F055:

CRITICAL ISSUES (Example):
1. Missing title sanitization (special characters allowed in filenames)
   - FIX: Implement sanitize_title() with special char removal
   - TEST: Add test_episode_path_sanitizes_special_characters

2. No path traversal validation (.. not checked)
   - FIX: Add validation in generate_segment_path() and generate_episode_path()
   - TEST: Add test_path_prevents_directory_traversal

3. Missing tests for edge cases
   - FIX: Add tests for long titles, empty strings, negative IDs
   - VERIFY: Coverage ≥85%

4. No segment_type validation (any string accepted)
   - FIX: Add validation against enum in generate_segment_path()
   - TEST: Add test_segment_path_validates_segment_type

HIGH ISSUES (Example):
1. Incomplete sanitization (missing some special characters)
   - FIX: Update sanitize_title() to remove all: / \ : * ? " < > |
   - TEST: Verify with test_episode_path_sanitizes_special_characters

2. No handling of consecutive underscores
   - FIX: Add re.sub(r'_+', '_', sanitized) in sanitize_title()
   - TEST: Add test_sanitize_title_removes_consecutive_underscores

3. Missing docstrings
   - FIX: Add Google-style docstrings to all public methods
   - VERIFY: No linting warnings

WORKFLOW:
1. Read the code review report completely
2. Identify all CRITICAL issues (🔴)
3. Identify all HIGH issues (🟠)
4. For each issue:
   a. Understand what's wrong
   b. Fix the issue following TDD (write test if needed, then fix)
   c. Verify the fix works
   d. Document what you changed

5. After all fixes:
   - Run all tests: cd tts_service && pytest -v (must pass 100%)
   - Check coverage: pytest --cov=tts_service --cov-report=term-missing (must be ≥85%)
   - Run linting: ruff check tts_service/ && mypy tts_service/
   - Run security scan: bandit -r tts_service/ (no HIGH/CRITICAL)
   - Verify all acceptance criteria now pass

6. Commit fixes with descriptive message:
   git add .
   git commit -m "Fix F055 code review issues

- Fix title sanitization (remove all special chars: / \ : * ? \" < > |)
- Add path traversal validation (prevent .. and absolute paths)
- Add segment_type validation (enum check)
- Add missing tests for edge cases
- Add comprehensive docstrings
- Remove consecutive underscores in sanitized titles

Issues Fixed:
- CRITICAL: [list issues]
- HIGH: [list issues]

All tests passing, coverage 90%

Co-Authored-By: Claude <noreply@anthropic.com>"

7. Update implementation report with fixes made

DO NOT:
❌ Skip any CRITICAL or HIGH issues
❌ Break existing tests while fixing
❌ Reduce test coverage
❌ Introduce new issues
❌ Leave TODO comments

AFTER FIXING:
Request a NEW code review by launching Code Reviewer Agent again (return to Agent 2).

Start by carefully reviewing all CRITICAL and HIGH issues, then fix them one by one.
```

### Expected Output
- All CRITICAL issues fixed
- All HIGH issues fixed
- Tests still passing (100%)
- Coverage still ≥85%
- Ready for re-review

### Next Step After Fixing
**Return to Agent 2** (Code Reviewer) to re-review the code with fixes applied.

---

## Workflow Summary

```
┌──────────────────────────┐
│ 1. Launch Developer      │
│    Agent                 │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ Code Implemented         │
│ Report Generated         │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ 2. Launch Code Reviewer  │
│    Agent                 │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ Review Report Generated  │
│ Decision: PASS or FAIL?  │
└─────────┬────────────────┘
          │
    ┌─────┴─────┐
    │           │
    ▼           ▼
  PASS        FAIL
    │           │
    │           ▼
    │     ┌──────────────────────────┐
    │     │ 3. Launch Fixer Agent    │
    │     └─────────┬────────────────┘
    │               │
    │               ▼
    │         Fix Issues
    │               │
    │               └──────────┐
    │                          │
    ▼                          ▼
  MERGE              Return to Step 2
                     (Re-review)
```

---

## Checklist for Feature Implementation

Use this checklist to track progress:

- [ ] Step 1: Design document created (`docs/design/DD-F055-Enhance-Output.md`)
- [ ] Step 2: Implementation prompt created (`docs/prompts/F0055-Enhance-Output-implementation-prompt.md`)
- [ ] Step 3: Review prompt created (`docs/prompts/F0055-Enhance-Output-review-prompt.md`)
- [ ] Step 4: Agent launch prompts created (`docs/prompts/F0055-Enhance-Output-agent-launch.md` - this file)
- [ ] Step 5: Launched Developer Agent
- [ ] Step 6: Implementation completed
- [ ] Step 7: Implementation report generated (`docs/reports/F055-implementation-report.md`)
- [ ] Step 8: Launched Code Reviewer Agent
- [ ] Step 9: Code review report generated (`docs/reports/F055-code-review-report.md`)
- [ ] Step 10a: If PASSED - Ready for merge ✅
- [ ] Step 10b: If FAILED - Launched Fixer Agent
- [ ] Step 11: Issues fixed, re-review completed
- [ ] Step 12: Final PASS, ready for merge ✅

---

## Notes

**Important Reminders**:
1. Always read design document COMPLETELY before starting
2. Follow TDD strictly (tests before code)
3. Check all critical verification points:
   - Path security (no .., sanitize titles)
   - Title sanitization (20 char max, special chars removed)
   - Input validation (positive IDs, valid segment_type)
   - Test coverage (≥85% overall, ≥90% for file_naming.py)
4. Database queries updated (not schema)
5. Configuration via TTS_OUTPUT_DIR
6. Fix all CRITICAL and HIGH issues before merging

**Success Criteria**:
✅ All tests passing
✅ Coverage ≥ 85%
✅ No CRITICAL or HIGH review issues
✅ Path security validated
✅ Title sanitization working (20 char, special chars removed)
✅ Files stored in /output/podcast_<id>/episode_<num>/
✅ Segment format: YYYYMMDD_Episode_<num>_<type>_<order>.mp3
✅ Episode format: <sanitized_title>_Episode_<num>.mp3
✅ Code review report shows PASS

---

**Document End**
