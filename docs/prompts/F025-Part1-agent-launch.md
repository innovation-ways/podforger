# Agent Launch Prompts: F025-Part1 - Episode Publishing Control (Database Schema & Models)

**Feature**: F025-Part1 - Database Schema & Models
**Purpose**: Copy-paste ready prompts to launch AI agents in sequence

---

## 1. Launch Developer Agent

**When**: After design document approved, ready to implement

**Copy-paste this prompt**:

```
You are an AI Developer Agent implementing feature F025-Part1 (Episode Publishing Control - Database Schema & Models).

**Design Document**: docs/design/F025-Part1-Database-Schema-Models.md
**Implementation Prompt**: docs/prompts/F025-Part1-implementation-prompt.md

Please read BOTH documents completely, then implement the feature following strict TDD (RED-GREEN-REFACTOR).

**What you're implementing**:
1. Alembic migration to add is_public to episodes table
2. Alembic migration to add subscription_tier to users table
3. Update Episode model with is_public field and helper properties
4. Update User model with subscription_tier field and helper properties
5. Write comprehensive unit tests (20+ tests, 85%+ coverage)
6. Update docs/db_datamodel.md

**Critical requirements**:
- ✅ Follow TDD: Write tests BEFORE implementation
- ✅ Migration must be reversible (downgrade function)
- ✅ Migration must be idempotent (can run multiple times)
- ✅ Set both Python defaults AND server defaults
- ✅ Create indexes for query performance
- ✅ Test coverage ≥ 85%
- ✅ All tests must pass (100% pass rate)
- ✅ Update db_datamodel.md

**Deliverables**:
1. Alembic migration file (upgrade + downgrade)
2. Updated Episode model (backend/app/models/episode.py)
3. Updated User model (backend/app/models/user.py)
4. Unit tests (backend/tests/unit/models/)
5. Migration tests (backend/tests/migrations/)
6. Updated db_datamodel.md
7. Implementation report (docs/reports/F025-Part1-implementation-report.md)

When complete, generate an implementation report in:
docs/reports/F025-Part1-implementation-report.md

**Start by reading the design and implementation prompt documents.**
```

---

## 2. Launch Code Reviewer Agent

**When**: After developer agent completes implementation

**Copy-paste this prompt**:

```
You are an AI Code Reviewer Agent reviewing feature F025-Part1 (Episode Publishing Control - Database Schema & Models).

**Design Document**: docs/design/F025-Part1-Database-Schema-Models.md
**Review Prompt**: docs/prompts/F025-Part1-review-prompt.md
**Implementation Report**: docs/reports/F025-Part1-implementation-report.md

Please review the implemented code against the design document, checking:
1. ⚠️ **Database Migration Checklist** (CRITICAL)
   - Migration exists and is well-formed
   - Migration tested (upgrade + downgrade)
   - Migration is idempotent
   - docs/db_datamodel.md updated
   - Indexes and constraints created

2. ⚠️ **TDD Compliance** (CRITICAL)
   - Tests written before implementation
   - Test coverage ≥ 85%
   - All tests passing
   - Tests follow AAA pattern

3. **Model Implementation**
   - Episode model has is_public field with server defaults
   - User model has subscription_tier field with CHECK constraint
   - Helper properties implemented
   - Type hints present

4. **Test Quality**
   - 20+ unit tests total
   - 5+ migration tests
   - Tests cover happy path, error cases, edge cases
   - Test names descriptive

5. **Documentation**
   - db_datamodel.md updated with new fields
   - Indexes documented
   - Constraints documented

6. **Security**
   - Privacy-first default (is_public = false)
   - Data integrity constraints
   - No SQL injection risks

7. **Performance**
   - Indexes created on is_public and subscription_tier
   - No N+1 query risks

**Review Criteria**:
- **PASS**: Zero CRITICAL issues, zero HIGH issues
- **FAIL**: Any CRITICAL or unresolved HIGH issues

Generate a comprehensive code review report with PASS/FAIL decision in:
docs/reports/F025-Part1-code-review-report.md

**Use severity levels**:
- 🔴 CRITICAL: Must fix (review fails)
- 🟠 HIGH: Should fix (review fails)
- 🟡 MEDIUM: Should fix (can defer)
- ⚪ LOW: Nice to have

**Start by reading all three required documents.**
```

---

## 3. Launch Fixer Agent (if review FAILED)

**When**: Code review returns FAIL status

**Copy-paste this prompt**:

```
You are an AI Fixer Agent resolving code review issues for feature F025-Part1 (Episode Publishing Control - Database Schema & Models).

**Design Document**: docs/design/F025-Part1-Database-Schema-Models.md
**Failed Code Review Report**: docs/reports/F025-Part1-code-review-report.md

The code review FAILED. Please:

1. **Read the failed code review report** to identify all CRITICAL and HIGH issues
2. **Fix each issue** while maintaining test coverage
3. **Re-run tests** to ensure all pass
4. **Document fixes made** in implementation report
5. **Request new code review** (return to Code Reviewer Agent)

**Common issues to fix**:

### Issue: Missing Server Defaults
**Fix**:
```python
# Wrong
is_public: Mapped[bool] = mapped_column(Boolean, default=False)

# Right
is_public: Mapped[bool] = mapped_column(
    Boolean,
    default=False,
    server_default=text("false")  # Add this
)
```

### Issue: Migration Not Idempotent
**Fix**:
```python
# Add checks before operations
conn = op.get_bind()
inspector = sa.inspect(conn)
columns = [col['name'] for col in inspector.get_columns('episodes')]

if 'is_public' not in columns:
    op.add_column(...)
```

### Issue: Missing Downgrade
**Fix**:
```python
def downgrade():
    # Drop everything added in upgrade
    op.drop_index('idx_episodes_is_public', table_name='episodes')
    op.drop_column('episodes', 'is_public')
    # ... etc
```

### Issue: Test Coverage < 85%
**Fix**:
- Add more edge case tests
- Test error conditions
- Test constraints
- Test helper properties

### Issue: db_datamodel.md Not Updated
**Fix**:
- Add is_public to episodes table section
- Add subscription_tier to users table section
- Document indexes
- Document constraints

**After fixing**, request a NEW code review by providing the updated code to the Code Reviewer Agent.

**Do NOT skip any CRITICAL or HIGH issues.**
```

---

## 4. Quick Reference: Full Workflow

### Complete Implementation Flow

```mermaid
graph TD
    A[Design Approved] --> B[Launch Developer Agent]
    B --> C[Implementation Complete]
    C --> D[Launch Code Reviewer Agent]
    D --> E{Review Status?}
    E -->|PASS| F[Merge to Main]
    E -->|FAIL| G[Launch Fixer Agent]
    G --> H[Fixes Applied]
    H --> D
```

### Execution Order

1. **Design Phase** (Human/AI Designer)
   - Create design document
   - Get approval from stakeholders

2. **Implementation Phase** (Developer Agent)
   - Read design + implementation prompt
   - Write tests first (TDD)
   - Implement migration + models
   - Update documentation
   - Generate implementation report

3. **Review Phase** (Code Reviewer Agent)
   - Read design + review prompt + implementation report
   - Systematic 7-stage review
   - Generate review report with PASS/FAIL

4. **Fix Phase** (Fixer Agent, if needed)
   - Read failed review report
   - Fix all CRITICAL and HIGH issues
   - Re-run tests
   - Loop back to Review Phase

5. **Merge Phase** (Human)
   - Review PASSED
   - Merge PR
   - Deploy to staging
   - Verify migration works

---

## 5. Agent Communication

### Developer Agent → Human

**Output**: Implementation report

**Expected contents**:
- What was implemented
- Test coverage achieved (must be ≥ 85%)
- Migration commands executed
- Any deviations from design
- Issues encountered
- Files changed

### Code Reviewer Agent → Human

**Output**: Code review report

**Expected contents**:
- PASS/FAIL decision
- Issue counts by severity
- Detailed findings for each stage
- Fix instructions for CRITICAL/HIGH issues
- Test coverage report
- Documentation review

### Fixer Agent → Human

**Output**: Updated implementation + fix summary

**Expected contents**:
- Issues fixed
- New test coverage
- Migration re-tested
- Documentation updated
- Ready for re-review

---

## 6. Verification Commands

### Before Launching Agents

```bash
# Ensure working directory is correct
cd /home/user/podforger

# Ensure on correct branch
git checkout claude/f025-episode-publishing-control-011CUxvgf1B84BDurz9iJcGA

# Ensure dependencies installed
cd backend
source venv/bin/activate  # or poetry shell
```

### After Developer Agent

```bash
# Test migration
alembic upgrade head
alembic downgrade -1
alembic upgrade head  # Test idempotency

# Run tests
pytest backend/tests/unit/models/ -v
pytest backend/tests/migrations/ -v

# Check coverage
pytest --cov=backend/app/models --cov-report=term-missing

# Lint
ruff check backend/app/models/

# Type check
mypy backend/app/models/
```

### After Code Reviewer Agent

```bash
# Read review report
cat docs/reports/F025-Part1-code-review-report.md

# Check for PASS/FAIL
grep "Review Status" docs/reports/F025-Part1-code-review-report.md
```

### After Fixer Agent

```bash
# Re-run all tests
pytest backend/tests/ -v

# Re-check coverage
pytest --cov=backend/app/models --cov-report=term-missing

# Verify fixes applied
git diff
```

---

## 7. Success Criteria

**F025-Part1 is DONE when**:

✅ Developer Agent completed implementation
✅ Implementation report generated
✅ Code Reviewer Agent reviewed code
✅ Review PASSED (zero CRITICAL, zero HIGH issues)
✅ Code review report generated
✅ Test coverage ≥ 85%
✅ All tests passing (100% pass rate)
✅ Migration tested (upgrade + downgrade + idempotent)
✅ db_datamodel.md updated
✅ No linting errors
✅ No type errors

**Only then proceed to F025-Part2** (Backend API & Business Logic).

---

## 8. Troubleshooting

### Developer Agent Stuck

**Symptom**: Agent not making progress

**Solutions**:
1. Verify design document is clear
2. Check implementation prompt is detailed
3. Provide more specific instructions
4. Break task into smaller sub-tasks

### Code Review Fails Repeatedly

**Symptom**: Fixer agent can't resolve issues

**Solutions**:
1. Review CRITICAL issues manually
2. Provide specific fix examples
3. Check if design document has errors
4. Consider simplifying requirements

### Migration Fails

**Symptom**: Alembic errors on upgrade/downgrade

**Solutions**:
1. Check existing database schema
2. Verify column doesn't already exist
3. Test on clean database
4. Review migration SQL syntax

### Tests Failing

**Symptom**: Tests don't pass after implementation

**Solutions**:
1. Check test database is clean
2. Verify migration ran on test DB
3. Check fixtures are correct
4. Review test assertions

---

**Ready to launch agents? Start with Developer Agent.** 🚀
