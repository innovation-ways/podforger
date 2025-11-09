# Code Review Prompt: F038-Part1 - Podcast Star Ratings (Database Schema & Models)

**AI Agent Role**: Code Reviewer Agent
**Feature**: F038-Part1 - Podcast Star Ratings (Database Schema & Models)
**Design Document**: `docs/design/F038-Part1-Database-Schema.md`
**Implementation Report**: `docs/reports/F038-Part1-implementation-report.md`

---

## Instructions for AI Code Reviewer Agent

You are performing a comprehensive code review of **F038-Part1: Podcast Star Ratings - Database Schema & Models** implementation.

### Review Scope

**Files to Review**:
- `backend/alembic/versions/*_f038_part1_ratings_schema.py` - Database migration
- `backend/app/models/podcast_rating.py` - PodcastRating model
- `backend/app/models/podcast.py` - Podcast model updates
- `backend/app/models/user.py` - User model updates
- `backend/tests/unit/models/test_podcast_rating.py` - Unit tests
- `backend/tests/integration/models/test_rating_constraints.py` - Integration tests
- `docs/db_datamodel.md` - Documentation updates

---

## 7-Stage Systematic Review Process

### Stage 1: Design Compliance Review

**Checklist**:
- [ ] Migration creates `podcast_ratings` table with ALL specified fields
- [ ] Migration adds `avg_rating` and `rating_count` to `podcasts` table
- [ ] All indexes created as specified (5 indexes on podcast_ratings, 1 on podcasts)
- [ ] All constraints implemented (unique, check, foreign key)
- [ ] Cascade deletes configured correctly
- [ ] Trigger for updated_at timestamp implemented
- [ ] PodcastRating model matches migration schema exactly
- [ ] Podcast model has avg_rating (DECIMAL 3,2) and rating_count (INTEGER)
- [ ] User model has podcast_ratings relationship

**Critical**: Migration schema MUST match design document section 2.1 and 2.2 exactly.

**Output**: List any deviations from design spec. If none, state "✅ Design compliance verified."

---

### Stage 2: TDD Compliance Review

**Checklist**:
- [ ] Tests written BEFORE implementation (verify git history or implementation report)
- [ ] Tests failed initially (RED phase documented)
- [ ] Tests pass after implementation (GREEN phase successful)
- [ ] Test coverage ≥ 85% for models
- [ ] Unit tests: 20+ tests covering all scenarios
- [ ] Integration tests: 8+ tests covering database constraints
- [ ] No skipped tests (`@pytest.mark.skip`)
- [ ] No commented-out tests

**Verify Test Quality**:
- [ ] Tests use descriptive names (`test_user_can_rate_same_podcast_only_once`)
- [ ] Tests are independent (no test depends on another)
- [ ] Tests use fixtures (sample_user, sample_podcast)
- [ ] Tests check both positive and negative cases

**Output**: Confirm TDD workflow followed. If not, identify issues.

---

### Stage 3: Security Review

**Checklist**:

1. **SQL Injection Prevention**:
   - [ ] Migration uses parameterized queries (SQLAlchemy ORM)
   - [ ] No raw SQL string concatenation
   - [ ] Check constraints use safe syntax

2. **Data Privacy (GDPR)**:
   - [ ] Cascade delete on user deletion (ON DELETE CASCADE)
   - [ ] Cascade delete on podcast deletion (ON DELETE CASCADE)
   - [ ] No PII exposed in logs or error messages

3. **Input Validation**:
   - [ ] rating_value constrained to 1-5 (CHECK constraint)
   - [ ] review_text max length enforced (2000 chars)
   - [ ] Unique constraint prevents duplicate ratings

4. **Authorization** (future, not in Part 1):
   - Note: Authorization checks will be in Part 2 (API layer)

**Critical Issues** (must fix):
- Missing CASCADE deletes
- SQL injection vulnerabilities
- Missing CHECK constraints

**Output**: List security issues by severity (CRITICAL, HIGH, MEDIUM, LOW).

---

### Stage 4: Code Quality Review

**Python Code Standards**:
- [ ] Type hints on all functions/methods
- [ ] Docstrings on all models and public methods
- [ ] snake_case naming (not camelCase)
- [ ] No magic numbers (use constants)
- [ ] No TODO comments
- [ ] No stub functions (`raise NotImplementedError`)
- [ ] Proper imports (no unused imports)
- [ ] Line length ≤ 120 characters

**SQLAlchemy Best Practices**:
- [ ] Use `relationship()` for model relationships
- [ ] Use `back_populates` (not `backref`)
- [ ] Foreign keys have `ondelete` specified
- [ ] Use `server_default` for database defaults
- [ ] Constraints defined in `__table_args__`

**Migration Best Practices**:
- [ ] Migration has both `upgrade()` and `downgrade()`
- [ ] Migration is idempotent (can run twice safely)
- [ ] Migration revision ID follows naming convention
- [ ] Migration docstring describes changes

**Output**: List code quality issues with line numbers and suggested fixes.

---

### Stage 5: Performance Review

**Checklist**:
- [ ] Indexes on foreign keys (podcast_id, user_id)
- [ ] Unique index on (user_id, podcast_id) for fast duplicate check
- [ ] Index on created_at for sorting
- [ ] Index on avg_rating for podcast sorting
- [ ] No N+1 query patterns in relationships
- [ ] Denormalized aggregates (avg_rating, rating_count) for fast reads

**Query Performance Validation**:
```sql
-- Test queries that should use indexes
EXPLAIN SELECT * FROM podcast_ratings WHERE podcast_id = 1;
EXPLAIN SELECT * FROM podcast_ratings WHERE user_id = 1 AND podcast_id = 1;
EXPLAIN SELECT * FROM podcasts ORDER BY avg_rating DESC LIMIT 10;
```

**Expected**:
- Index Scan (not Seq Scan)
- Query time < 10ms for simple lookups

**Output**: Identify missing indexes or performance concerns.

---

### Stage 6: Testing Review

**Test Coverage**:
```bash
pytest --cov=backend/app/models/podcast_rating --cov-report=term-missing
```

**Required Coverage**: ≥ 85%

**Test Completeness**:
- [ ] Model creation tests (valid data, optional fields)
- [ ] Validation tests (invalid rating values, review length)
- [ ] Constraint tests (unique, check, foreign key)
- [ ] Relationship tests (user, podcast)
- [ ] Cascade delete tests (user deletion, podcast deletion)
- [ ] Timestamp tests (created_at, updated_at)
- [ ] Aggregate field tests (avg_rating, rating_count)
- [ ] Edge cases (NULL review_text, boundary values 1 and 5)

**Test Antipatterns to Flag**:
- ❌ Tests that don't assert anything
- ❌ Tests with hardcoded IDs (use fixtures)
- ❌ Tests that rely on test execution order
- ❌ Tests that share mutable state

**Output**: List uncovered code paths and missing test scenarios.

---

### Stage 7: Documentation Review

**Checklist**:
- [ ] `docs/db_datamodel.md` updated with podcast_ratings spec
- [ ] Table count updated in db_datamodel.md header (42 → 43)
- [ ] podcasts table section updated (avg_rating, rating_count)
- [ ] All field types match implementation
- [ ] All indexes documented
- [ ] All constraints documented
- [ ] Foreign key cascade rules documented
- [ ] Model docstrings accurate
- [ ] Implementation report created

**Documentation Completeness**:
- [ ] Field descriptions clear and accurate
- [ ] Constraint rationale explained
- [ ] Migration notes included
- [ ] Example data provided (if applicable)

**Output**: List documentation gaps or inaccuracies.

---

## Review Decision Matrix

After completing all 7 stages, make a decision:

### ✅ APPROVE (No blocking issues)

**Criteria**:
- Zero CRITICAL issues
- Zero HIGH security issues
- Test coverage ≥ 85%
- All design requirements met
- Documentation complete

**Action**: Approve for merge. Create approval report.

---

### 🔶 APPROVE WITH COMMENTS (Minor issues only)

**Criteria**:
- Zero CRITICAL issues
- Zero HIGH issues
- Some MEDIUM or LOW issues
- Test coverage ≥ 85%
- Core functionality complete

**Action**: Approve for merge with follow-up tasks for minor issues.

---

### ❌ REQUEST CHANGES (Blocking issues found)

**Criteria**:
- One or more CRITICAL issues
- One or more HIGH issues
- Test coverage < 85%
- Missing core functionality
- Security vulnerabilities

**Action**: Request changes. Implementation must address ALL blocking issues.

---

## Review Report Template

Create file: `docs/reports/F038-Part1-review-report.md`

```markdown
# Code Review Report: F038-Part1

**Reviewed by**: AI Code Reviewer Agent
**Date**: YYYY-MM-DD
**Decision**: [APPROVE | APPROVE WITH COMMENTS | REQUEST CHANGES]

## Summary

[Brief summary of implementation quality]

## Stage 1: Design Compliance
[✅ or issues found]

## Stage 2: TDD Compliance
[✅ or issues found]

## Stage 3: Security Review
**CRITICAL Issues**: [count]
**HIGH Issues**: [count]
**MEDIUM Issues**: [count]
**LOW Issues**: [count]

[Details]

## Stage 4: Code Quality
[✅ or issues found]

## Stage 5: Performance
[✅ or issues found]

## Stage 6: Testing
**Test Coverage**: X%
[✅ or missing tests]

## Stage 7: Documentation
[✅ or gaps found]

## Issues Found

### CRITICAL Issues
[List or "None"]

### HIGH Issues
[List or "None"]

### MEDIUM Issues
[List or "None"]

### LOW Issues
[List or "None"]

## Recommendations

[List recommendations for improvement]

## Approval Conditions

[List any conditions for approval, or "None - approved unconditionally"]

## Next Steps

[If approved: "Ready for Part 2 implementation"]
[If changes requested: "Address issues above before proceeding"]
```

---

## PodForger-Specific Quality Gates

### Quality Gate 1: Zero Database Schema Drift
**Verify**:
```bash
alembic upgrade head
python -c "from app.models.podcast_rating import PodcastRating; from app.core.database import Base; Base.metadata.create_all()"
# Compare actual DB schema with SQLAlchemy models (should match exactly)
```

### Quality Gate 2: Constraint Enforcement
**Verify**:
```sql
-- Test unique constraint
INSERT INTO podcast_ratings (user_id, podcast_id, rating_value) VALUES (1, 1, 5);
INSERT INTO podcast_ratings (user_id, podcast_id, rating_value) VALUES (1, 1, 3);
-- Should fail with unique violation

-- Test check constraint
INSERT INTO podcast_ratings (user_id, podcast_id, rating_value) VALUES (2, 1, 10);
-- Should fail with check constraint violation
```

### Quality Gate 3: Cascade Deletes
**Verify**:
```sql
-- Create rating
INSERT INTO podcast_ratings (user_id, podcast_id, rating_value) VALUES (1, 1, 5);

-- Delete user
DELETE FROM users WHERE user_id = 1;

-- Check rating deleted
SELECT COUNT(*) FROM podcast_ratings WHERE user_id = 1;
-- Should return 0
```

---

## Critical Reminders

**From CLAUDE.md Pain Points**:
1. ❌ NO partial implementations
2. ❌ NO TODO comments
3. ❌ NO stub functions
4. ✅ Database changes MUST update docs/db_datamodel.md
5. ✅ Tests MUST be written BEFORE implementation

**Severity Definitions**:
- **CRITICAL**: Security vulnerability, data loss risk, design violation
- **HIGH**: Missing core functionality, test coverage < 85%, major bug
- **MEDIUM**: Code quality issue, missing edge case test, minor bug
- **LOW**: Style issue, documentation gap, minor optimization

---

**END OF CODE REVIEW PROMPT**
