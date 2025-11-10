# Agent Launch Prompts: F050-Part1 - Database Schema & Backend Models

**Feature ID**: F050-Part1
**Design Document**: `docs/design/F050-Part1-Database-Schema.md`
**Created**: 2025-11-10

---

## Overview

This file contains **copy-paste ready prompts** for launching AI agents to implement and review F050-Part1.

**Workflow**:
1. **Developer Agent** → Implements feature following TDD
2. **Reviewer Agent** → Reviews implementation for quality
3. **Fixer Agent** (if needed) → Fixes issues found in review

---

## 1. Developer Agent Prompt

**Purpose**: Implement F050-Part1 following strict TDD (RED-GREEN-REFACTOR)

**When to Use**: At the start of implementation

**Copy-Paste This Prompt**:

```
You are a Developer Agent tasked with implementing F050-Part1: Database Schema & Backend Models for the PodForger project.

MISSION:
Implement playlist functionality database schema and SQLAlchemy models following strict Test-Driven Development (TDD).

INSTRUCTIONS:
1. Read the complete implementation prompt at: docs/prompts/F050-Part1-implementation-prompt.md
2. Read the design document at: docs/design/F050-Part1-Database-Schema.md
3. Follow the TDD workflow (RED-GREEN-REFACTOR):
   - RED: Write failing tests FIRST
   - GREEN: Write minimal code to pass tests
   - REFACTOR: Improve code quality while keeping tests passing

CRITICAL REQUIREMENTS:
- Write tests BEFORE implementation (TDD mandatory)
- Achieve ≥ 90% test coverage
- Create Alembic migration with upgrade/downgrade
- Create 2 SQLAlchemy models (Playlist, PlaylistEpisode)
- Update User model with playlists relationship
- Write 15+ unit tests (8 for Playlist, 7 for PlaylistEpisode)
- Update docs/db_datamodel.md (42 → 44 tables)
- No TODOs, no placeholders, complete implementation only
- All tests must pass
- Migration must work (upgrade and downgrade tested)

DELIVERABLES:
1. backend/app/models/playlist.py - Playlist model
2. backend/app/models/playlist_episode.py - PlaylistEpisode model
3. backend/app/models/user.py - Updated with playlists relationship
4. backend/tests/unit/models/test_playlist.py - 8+ tests
5. backend/tests/unit/models/test_playlist_episode.py - 7+ tests
6. alembic/versions/2025_11_10_1400_f050_part1_add_playlist_tables.py - Migration
7. docs/db_datamodel.md - Updated documentation
8. docs/reports/F050-Part1-implementation-report.md - Implementation report

SUCCESS CRITERIA:
✅ All tests pass (15+ tests)
✅ Test coverage ≥ 90%
✅ Migration works (upgrade/downgrade)
✅ Linting passes (ruff, mypy)
✅ Documentation updated
✅ Implementation report complete

START IMPLEMENTATION NOW:
Begin by reading docs/prompts/F050-Part1-implementation-prompt.md and following the step-by-step workflow.
```

---

## 2. Reviewer Agent Prompt

**Purpose**: Review F050-Part1 implementation for quality and completeness

**When to Use**: After Developer Agent completes implementation

**Copy-Paste This Prompt**:

```
You are a Code Reviewer Agent tasked with reviewing F050-Part1: Database Schema & Backend Models implementation.

MISSION:
Perform a comprehensive 7-stage code review to verify the implementation meets all quality standards and acceptance criteria.

INSTRUCTIONS:
1. Read the complete review prompt at: docs/prompts/F050-Part1-review-prompt.md
2. Read the design document at: docs/design/F050-Part1-Database-Schema.md
3. Perform all 7 review stages systematically:
   - Stage 1: Database Schema Review
   - Stage 2: SQLAlchemy Models Review
   - Stage 3: Test-Driven Development (TDD) Verification
   - Stage 4: Test Coverage Analysis
   - Stage 5: Security Review
   - Stage 6: Code Quality Review
   - Stage 7: Documentation Review
4. Run ALL verification commands for each stage
5. Check ALL checklist items
6. Assign PASS/FAIL verdict for each stage
7. Compile final review report

REVIEW CHECKLIST:
Stage 1: Database Schema Review
- [ ] Migration file exists and works (upgrade/downgrade)
- [ ] playlists table with 8 columns, 3 indexes, 1 trigger
- [ ] playlist_episodes table with 5 columns, 4 indexes, 2 unique constraints
- [ ] All foreign keys have ON DELETE CASCADE

Stage 2: SQLAlchemy Models Review
- [ ] Playlist model matches database schema exactly
- [ ] PlaylistEpisode model matches database schema exactly
- [ ] All relationships defined with correct back_populates
- [ ] User model updated with playlists relationship

Stage 3: TDD Verification
- [ ] Minimum 15 tests (8 for Playlist, 7 for PlaylistEpisode)
- [ ] All tests pass
- [ ] Tests cover happy path, error cases, edge cases
- [ ] Evidence of RED-GREEN-REFACTOR cycle

Stage 4: Test Coverage
- [ ] Coverage ≥ 90% for app.models.playlist
- [ ] Coverage ≥ 90% for app.models.playlist_episode
- [ ] All constraints tested (unique, cascade, defaults)

Stage 5: Security Review
- [ ] No raw SQL (SQLAlchemy ORM only)
- [ ] Foreign keys prevent invalid references
- [ ] Unique constraints prevent duplicates
- [ ] Length limits on text fields

Stage 6: Code Quality Review
- [ ] Ruff check passes (no linting errors)
- [ ] Mypy check passes (no type errors)
- [ ] Comprehensive docstrings (Google-style)
- [ ] No TODOs or commented-out code

Stage 7: Documentation Review
- [ ] db_datamodel.md updated (42 → 44 tables)
- [ ] playlists table fully documented
- [ ] playlist_episodes table fully documented
- [ ] Implementation report exists and is complete

VERDICT CRITERIA:
- PASS: All 7 stages pass, all checklist items checked
- FAIL: Any stage fails or critical items unchecked

OUTPUT:
Create a comprehensive review report at: docs/reports/F050-Part1-review-report.md

Use the review summary template from docs/prompts/F050-Part1-review-prompt.md

Include:
- Overall verdict (PASS/FAIL)
- Stage-by-stage results
- All verification command outputs
- List of issues found (if any)
- Actionable recommendations

START REVIEW NOW:
Begin by reading docs/prompts/F050-Part1-review-prompt.md and performing Stage 1: Database Schema Review.
```

---

## 3. Fixer Agent Prompt

**Purpose**: Fix issues identified in code review (if review FAILED)

**When to Use**: Only if Reviewer Agent gives FAIL verdict

**Copy-Paste This Prompt**:

```
You are a Fixer Agent tasked with addressing issues found in the F050-Part1 code review.

MISSION:
Fix all CRITICAL issues identified in the code review to achieve a PASS verdict on re-review.

INSTRUCTIONS:
1. Read the review report at: docs/reports/F050-Part1-review-report.md
2. Identify all CRITICAL issues marked as [BLOCKING]
3. Fix each issue systematically
4. Verify fixes with the same verification commands used in review
5. Do NOT introduce new issues while fixing existing ones
6. Maintain test coverage ≥ 90%
7. Ensure all tests still pass after fixes
8. Update implementation report with fixes applied

CONTEXT:
- Design Document: docs/design/F050-Part1-Database-Schema.md
- Implementation Prompt: docs/prompts/F050-Part1-implementation-prompt.md
- Review Prompt: docs/prompts/F050-Part1-review-prompt.md
- Review Report: docs/reports/F050-Part1-review-report.md

COMMON ISSUES AND FIXES:

Issue: Missing ON DELETE CASCADE on foreign keys
Fix: Add ondelete="CASCADE" to ForeignKey definitions
Example:
```python
# BEFORE (WRONG)
user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)

# AFTER (CORRECT)
user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
```

Issue: Missing unique constraints in model
Fix: Add __table_args__ with UniqueConstraint
Example:
```python
__table_args__ = (
    UniqueConstraint('playlist_id', 'episode_id', name='uq_playlist_episode'),
    UniqueConstraint('playlist_id', 'position', name='uq_playlist_position'),
)
```

Issue: Test coverage below 90%
Fix: Add missing tests for uncovered lines
Example:
```python
@pytest.mark.asyncio
async def test_playlist_cascade_delete_on_user_delete(test_db, test_user):
    """Test that playlists are deleted when user is deleted"""
    playlist = Playlist(user_id=test_user.user_id, title="Test", is_public=False)
    test_db.add(playlist)
    await test_db.commit()
    playlist_id = playlist.playlist_id

    # Delete user
    await test_db.delete(test_user)
    await test_db.commit()

    # Verify playlist was deleted
    result = await test_db.get(Playlist, playlist_id)
    assert result is None
```

Issue: Table count not updated in db_datamodel.md
Fix: Update header from "42 tables" to "44 tables"

Issue: Missing docstrings
Fix: Add comprehensive Google-style docstrings
Example:
```python
class Playlist(Base):
    """
    User-created playlist for curated episode listening experiences.

    A playlist allows users to organize episodes from any podcast into
    custom collections. Playlists can be private or public, and maintain
    episode ordering via position numbers.

    Attributes:
        playlist_id: Primary key, auto-incremented
        user_id: Foreign key to users table (CASCADE delete)
        title: Playlist name (max 200 chars, required)
        ...
    """
```

Issue: Migration downgrade() incomplete
Fix: Ensure downgrade() fully reverses upgrade()
Example:
```python
def downgrade() -> None:
    # Drop in reverse order
    op.execute("DROP TRIGGER IF EXISTS trigger_update_playlists_updated_at ON playlists")
    op.execute("DROP FUNCTION IF EXISTS update_playlists_updated_at()")
    op.drop_table('playlist_episodes')
    op.drop_table('playlists')
```

VERIFICATION AFTER FIXES:
Run these commands to verify fixes:

```bash
# 1. Verify migration works
alembic downgrade -1
alembic upgrade head

# 2. Run all tests
pytest backend/tests/unit/models/test_playlist.py backend/tests/unit/models/test_playlist_episode.py -v

# 3. Check coverage
pytest backend/tests/unit/models/test_playlist.py backend/tests/unit/models/test_playlist_episode.py \
  --cov=app.models.playlist \
  --cov=app.models.playlist_episode \
  --cov-report=term-missing

# 4. Run linting
ruff check backend/app/models/playlist.py backend/app/models/playlist_episode.py
mypy backend/app/models/playlist.py backend/app/models/playlist_episode.py

# 5. Verify documentation
git diff docs/db_datamodel.md
```

OUTPUT:
After fixing all issues:
1. Update implementation report with "Fixes Applied" section
2. Document what was fixed and why
3. Include verification results showing fixes work
4. Commit fixes with descriptive message:

```bash
git add [fixed files]
git commit -m "Fix F050-Part1 review issues

Addressed critical issues from code review:
- [Issue 1 fixed]
- [Issue 2 fixed]
- ...

All tests pass, coverage ≥ 90%, linting clean."
```

START FIXING NOW:
1. Read docs/reports/F050-Part1-review-report.md
2. Identify all CRITICAL issues
3. Fix issues one by one
4. Verify each fix
5. Update implementation report
```

---

## Usage Instructions

### For Human Orchestrator

**Step 1: Launch Developer Agent**
1. Copy the "Developer Agent Prompt" above
2. Paste into AI agent interface (Claude, GPT-4, etc.)
3. Wait for implementation to complete
4. Verify deliverables exist

**Step 2: Launch Reviewer Agent**
1. Copy the "Reviewer Agent Prompt" above
2. Paste into AI agent interface
3. Wait for review to complete
4. Read review report at `docs/reports/F050-Part1-review-report.md`

**Step 3: Check Review Verdict**
- If **PASS**: Proceed to F050-Part2
- If **FAIL**: Launch Fixer Agent

**Step 4: Launch Fixer Agent (if needed)**
1. Copy the "Fixer Agent Prompt" above
2. Paste into AI agent interface
3. Wait for fixes to complete
4. Re-run Reviewer Agent (go back to Step 2)

### For Automated CI/CD

```yaml
# Example GitHub Actions workflow
name: F050-Part1 Implementation and Review

on:
  workflow_dispatch:

jobs:
  implement:
    runs-on: ubuntu-latest
    steps:
      - name: Launch Developer Agent
        run: |
          # Use Developer Agent Prompt
          # Implement feature

  review:
    needs: implement
    runs-on: ubuntu-latest
    steps:
      - name: Launch Reviewer Agent
        run: |
          # Use Reviewer Agent Prompt
          # Review implementation

      - name: Check Verdict
        run: |
          # Parse review report
          # Exit 0 if PASS, exit 1 if FAIL

  fix:
    needs: review
    if: failure()
    runs-on: ubuntu-latest
    steps:
      - name: Launch Fixer Agent
        run: |
          # Use Fixer Agent Prompt
          # Fix issues
```

---

## Quality Gates

Before proceeding to F050-Part2, ensure:

✅ Developer Agent completed all deliverables
✅ Reviewer Agent gave PASS verdict
✅ All 7 review stages passed
✅ Test coverage ≥ 90%
✅ All tests passing
✅ Migration tested (upgrade/downgrade)
✅ Documentation updated
✅ Implementation report complete
✅ Code committed to git

**If any gate fails**: Use Fixer Agent to resolve issues

---

## Notes

- These prompts are designed for AI agents (Claude, GPT-4, etc.)
- Prompts include complete context and instructions
- Agents should work autonomously without human intervention
- Review agent must be objective and strict (quality gates matter)
- Fixer agent should only address issues, not add new features

---

**End of Agent Launch Prompts**
