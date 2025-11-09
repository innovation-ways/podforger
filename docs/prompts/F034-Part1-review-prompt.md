# Code Review Prompt: F034-Part1 - Database Schema & Backend Search Service

**Feature ID**: F034-Part1
**Design Document**: `docs/design/F034-Part1-Database-Search-Service.md`
**Implementation Report**: `docs/reports/F034-Part1-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the implementation of:

**Feature**: F034-Part1 - Database Schema & Backend Search Service
**Design Document**: `docs/design/F034-Part1-Database-Search-Service.md`

Your mission is to thoroughly review the implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read these documents completely:

**Required Reading**:
- [ ] Design document: `docs/design/F034-Part1-Database-Search-Service.md`
- [ ] Implementation report: `docs/reports/F034-Part1-implementation-report.md`
- [ ] `docs/AI_DEVELOPMENT_GUIDELINE.md` (review standards)
- [ ] `CLAUDE.md` (PodForger coding guidelines)
- [ ] `docs/db_datamodel.md` (database schema)

**Understand**:
- What was supposed to be implemented? (Full-text search infrastructure + SearchService)
- What was actually implemented (per implementation report)?
- What are the critical verification points? (Migration, triggers, indexes, SearchService, tests)
- What are the acceptance criteria? (Design Doc Section 10)

---

### 2. Review Process

You will review the code in **6 stages**, each with specific checklists and verification steps:

```
Stage 1: Database Changes Verification ⚠️ CRITICAL
Stage 2: TDD Compliance ⚠️ CRITICAL
Stage 3: Security Review ⚠️ HIGH
Stage 4: Code Quality Review 📊 MEDIUM
Stage 5: Performance Review 📊 MEDIUM
Stage 6: Integration Testing 📊 MEDIUM
```

For each stage, you will:
1. Run verification commands
2. Check against checklists
3. Document findings with severity levels
4. Make PASS/FAIL determination

---

## Stage 1: Database Changes Verification ⚠️ CRITICAL

### 1.1 Alembic Migration Verification

**Commands to Run**:
```bash
# List recent migrations
ls -la backend/alembic/versions/ | grep f034_part1

# Check current migration status
cd backend
alembic current

# Verify migration file exists
cat backend/alembic/versions/*f034_part1_add_full_text_search.py | head -50
```

**Checklist**:
- [ ] Migration file exists: `*_f034_part1_add_full_text_search.py`
- [ ] Migration has descriptive name
- [ ] `upgrade()` function is complete and correct
- [ ] `downgrade()` function is complete (not just `pass`)
- [ ] Migration includes all required changes:
  - [ ] Add search_vector columns to podcasts, episodes, topics
  - [ ] Create GIN indexes
  - [ ] Create trigger functions
  - [ ] Create triggers
  - [ ] Populate existing rows

**Critical Issues** (FAIL if any found):
- ❌ **Migration file does not exist**
- ❌ **Migration `downgrade()` is empty or just `pass`**
- ❌ **Migration missing required components (columns, indexes, triggers)**

---

### 1.2 Migration Testing Verification

**Commands to Run**:
```bash
# Test upgrade
cd backend
alembic upgrade head

# Check current version
alembic current

# Verify columns added
psql -d podforger -c "\d podcasts" | grep search_vector
psql -d podforger -c "\d episodes" | grep search_vector
psql -d podforger -c "\d topics" | grep search_vector

# Verify indexes created
psql -d podforger -c "SELECT indexname FROM pg_indexes WHERE indexname LIKE '%search_vector%';"

# Verify triggers created
psql -d podforger -c "SELECT tgname FROM pg_trigger WHERE tgname LIKE '%search_vector%';"

# Test downgrade (rollback)
alembic downgrade -1

# Check reverted version
alembic current

# Verify columns removed
psql -d podforger -c "\d podcasts" | grep search_vector
# Should return nothing

# Upgrade again
alembic upgrade head
```

**Checklist**:
- [ ] `alembic upgrade head` executes without errors
- [ ] `search_vector` columns exist on podcasts, episodes, topics
- [ ] GIN indexes exist (idx_podcasts_search_vector, idx_episodes_search_vector, idx_topics_search_vector)
- [ ] Triggers exist (tsvector_update_podcasts, tsvector_update_episodes, tsvector_update_topics)
- [ ] `alembic downgrade -1` executes without errors (rollback works)
- [ ] Columns removed after rollback
- [ ] Indexes removed after rollback
- [ ] Triggers removed after rollback

**Critical Issues** (FAIL if any found):
- ❌ **Migration upgrade fails with error**
- ❌ **Migration downgrade fails (rollback broken)**
- ❌ **Columns not created**
- ❌ **Indexes not created**
- ❌ **Triggers not created**

---

### 1.3 Trigger Functionality Verification

**Commands to Run**:
```bash
# Test trigger on INSERT
psql -d podforger -c "INSERT INTO podcasts (title, description, user_id) VALUES ('Test Podcast', 'Test description', 1) RETURNING podcast_id, search_vector IS NOT NULL as has_search_vector;"

# Test trigger on UPDATE
psql -d podforger -c "UPDATE podcasts SET title='Updated Test Podcast' WHERE title='Test Podcast' RETURNING podcast_id, search_vector IS NOT NULL as has_search_vector;"

# Verify search vector contains expected terms
psql -d podforger -c "SELECT podcast_id, title, search_vector FROM podcasts WHERE title LIKE '%Test%';"

# Clean up test data
psql -d podforger -c "DELETE FROM podcasts WHERE title LIKE '%Test%';"
```

**Checklist**:
- [ ] Search vector auto-populated on INSERT
- [ ] Search vector auto-updated on UPDATE
- [ ] Search vector contains terms from title, description, topic_focus
- [ ] Search vector has correct weights (A for title, B for description, C for topic_focus)

**Critical Issues** (FAIL if any found):
- ❌ **Trigger does not fire on INSERT**
- ❌ **Trigger does not fire on UPDATE**
- ❌ **Search vector is NULL after trigger**

---

### 1.4 docs/db_datamodel.md Update Verification

**Commands to Run**:
```bash
# Check if db_datamodel.md was modified
git diff docs/db_datamodel.md

# Search for full-text search documentation
rg "search_vector|Full-Text Search" docs/db_datamodel.md
```

**Checklist**:
- [ ] `docs/db_datamodel.md` has been modified (in git diff)
- [ ] Podcasts table section updated with search_vector column
- [ ] Episodes table section updated with search_vector column
- [ ] Topics table section updated with search_vector column
- [ ] GIN indexes documented
- [ ] Triggers documented
- [ ] Full-text search overview section added
- [ ] Documentation includes usage examples

**Critical Issues** (FAIL if any found):
- ❌ **Migration exists but `docs/db_datamodel.md` NOT updated**
- ❌ **Table documentation missing search_vector columns**
- ❌ **Indexes not documented**
- ❌ **Triggers not documented**

---

### Stage 1 Summary

**Database Changes Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

---

## Stage 2: TDD Compliance Verification ⚠️ CRITICAL

### 2.1 Test Existence Verification

**Commands to Run**:
```bash
# Find test files
find backend/tests -name "*search*" -type f

# Count test cases
pytest --collect-only backend/tests/unit/services/test_search_service.py | grep "<Function" | wc -l
pytest --collect-only backend/tests/integration/test_search_integration.py | grep "<Function" | wc -l
```

**Checklist**:
- [ ] `backend/tests/unit/services/test_search_service.py` exists
- [ ] `backend/tests/integration/test_search_integration.py` exists
- [ ] At least 30 unit tests exist
- [ ] At least 10 integration tests exist
- [ ] Tests cover all SearchService methods:
  - [ ] search_podcasts
  - [ ] search_episodes
  - [ ] search_topics
  - [ ] search_all
  - [ ] _parse_query

**Critical Issues** (FAIL if any found):
- ❌ **Test files do not exist**
- ❌ **Fewer than 30 unit tests**
- ❌ **Tests do not cover core methods**

---

### 2.2 Test Execution Verification

**Commands to Run**:
```bash
# Run all tests
cd backend
pytest tests/unit/services/test_search_service.py -v
pytest tests/integration/test_search_integration.py -v

# Check for skipped tests
pytest tests/unit/services/test_search_service.py -v | grep "SKIPPED"

# Check for test failures
pytest tests/unit/services/test_search_service.py tests/integration/test_search_integration.py -v | grep "FAILED"
```

**Checklist**:
- [ ] All unit tests pass (100% pass rate)
- [ ] All integration tests pass (100% pass rate)
- [ ] No skipped tests (unless explicitly justified in report)
- [ ] No test failures
- [ ] Tests execute quickly (< 30 seconds total)

**Critical Issues** (FAIL if any found):
- ❌ **Any tests failing**
- ❌ **Tests skipped without justification**

---

### 2.3 Test Coverage Verification

**Commands to Run**:
```bash
# Run coverage analysis
cd backend
pytest tests/unit/services/test_search_service.py tests/integration/test_search_integration.py \
  --cov=app.services.search_service \
  --cov-report=term-missing \
  --cov-report=html

# Check overall coverage percentage
pytest --cov=app.services.search_service --cov-report=term | grep "TOTAL"
```

**Checklist**:
- [ ] SearchService coverage ≥ 85%
- [ ] Critical paths covered (no untested search methods)
- [ ] Error handling covered (exceptions tested)
- [ ] Edge cases covered (empty query, long query, special characters)
- [ ] Privacy filtering tested (public/private podcasts)

**Critical Issues** (FAIL if any found):
- ❌ **Test coverage < 85%**
- ❌ **Core methods not tested**

**Coverage Analysis**:
- SearchService Coverage: XX%
- Uncovered Lines: [List lines with missing coverage]

---

### 2.4 Test Quality Review

**Manual Review**: Read test code for quality

**Files to Review**:
```bash
cat backend/tests/unit/services/test_search_service.py
cat backend/tests/integration/test_search_integration.py
```

**Checklist**:
- [ ] Tests follow AAA pattern (Arrange, Act, Assert)
- [ ] Tests are isolated (don't depend on each other)
- [ ] Tests use descriptive names
- [ ] Tests cover happy path AND error cases
- [ ] Async tests use @pytest.mark.asyncio
- [ ] Database tests use test fixtures (test_db)
- [ ] No hardcoded values (use fixtures or constants)

**Medium Issues** (can defer):
- 🟡 **Tests don't follow AAA pattern**
- 🟡 **Test names not descriptive**

---

### Stage 2 Summary

**TDD Compliance Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**Test Coverage**: XX%

---

## Stage 3: Security Review ⚠️ HIGH

### 3.1 Security Scan

**Commands to Run**:
```bash
# Run Bandit security scanner
cd backend
bandit -r app/services/search_service.py -f json -o bandit_report.json

# Show high/critical issues only
bandit -r app/services/search_service.py -ll
```

**Checklist**:
- [ ] Bandit scan executed
- [ ] No CRITICAL severity issues
- [ ] No HIGH severity issues
- [ ] Medium/Low issues documented and justified (if any)

**Critical Issues** (FAIL if any found):
- ❌ **Bandit reports CRITICAL severity issues**

**High Issues** (should fix):
- 🟠 **Bandit reports HIGH severity issues**

---

### 3.2 SQL Injection Prevention

**Manual Review**: Check query construction

**Commands to Run**:
```bash
# Search for string interpolation in SQL
rg "f\".*SELECT|INSERT|UPDATE|DELETE" backend/app/services/search_service.py

# Search for direct SQL execution
rg "execute\(f\"" backend/app/services/search_service.py

# Review query construction
cat backend/app/services/search_service.py | grep -A 10 "to_tsquery"
```

**Checklist**:
- [ ] All queries use parameterized statements (SQLAlchemy)
- [ ] No string interpolation in SQL (no f-strings with SQL)
- [ ] User input sanitized in `_parse_query` method
- [ ] Dangerous characters removed (;, --, /*, DROP, DELETE, etc.)
- [ ] Query length limited (max 500 chars)

**Critical Issues** (FAIL if any found):
- ❌ **SQL injection vulnerability found**
- ❌ **String interpolation used in queries**
- ❌ **User input not sanitized**

---

### 3.3 Input Validation

**Manual Review**: Check parameter validation

**Commands to Run**:
```bash
# Review validation code
rg "ValidationError|validate|limit|offset" backend/app/services/search_service.py -A 3
```

**Checklist**:
- [ ] `query` parameter validated (length, sanitized)
- [ ] `limit` parameter validated (1-1000)
- [ ] `offset` parameter validated (≥ 0)
- [ ] `podcast_id` parameter validated (if provided)
- [ ] ValidationError raised for invalid input

**High Issues** (should fix):
- 🟠 **Input validation missing**
- 🟠 **Limit/offset not validated**

---

### 3.4 Privacy & Authorization

**Manual Review**: Check privacy filtering

**Commands to Run**:
```bash
# Review privacy filtering code
rg "is_public|user_id|privacy" backend/app/services/search_service.py -A 5
```

**Checklist**:
- [ ] Unauthenticated users see only public podcasts
- [ ] Authenticated users see public + own private podcasts
- [ ] Episodes from private podcasts filtered correctly
- [ ] Privacy filter applied in all search methods

**High Issues** (should fix):
- 🟠 **Privacy filtering missing**
- 🟠 **Private podcasts exposed to unauthenticated users**

---

### Stage 3 Summary

**Security Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

---

## Stage 4: Code Quality Review 📊 MEDIUM

### 4.1 Linting

**Commands to Run**:
```bash
# Run Ruff linter
cd backend
ruff check app/services/search_service.py

# Run MyPy type checker
mypy app/services/search_service.py
```

**Checklist**:
- [ ] Ruff check passes (no errors)
- [ ] MyPy check passes (no errors)
- [ ] Code follows PEP 8 style guidelines
- [ ] Type hints present on all functions
- [ ] Import statements organized

**Medium Issues** (can defer):
- 🟡 **Linting errors found**
- 🟡 **Type hints missing**

---

### 4.2 Code Structure

**Manual Review**: Examine code organization

**Commands to Run**:
```bash
cat backend/app/services/search_service.py
```

**Checklist**:
- [ ] Code organized into logical methods
- [ ] Functions are small and focused (< 100 lines)
- [ ] No code duplication
- [ ] Clear naming conventions followed
- [ ] Separation of concerns (parsing, querying, filtering)

**Medium Issues** (can defer):
- 🟡 **Code duplication found**
- 🟡 **Functions too long (> 100 lines)**

---

### 4.3 Documentation

**Manual Review**: Check docstrings and comments

**Commands to Run**:
```bash
# Check for docstrings
rg "\"\"\"" backend/app/services/search_service.py | wc -l

# Check for TODOs
rg "TODO|FIXME|HACK" backend/app/services/search_service.py
```

**Checklist**:
- [ ] All public methods have docstrings
- [ ] Docstrings follow Google style
- [ ] Complex logic has explanatory comments
- [ ] No commented-out code
- [ ] No TODO comments in production code

**Medium Issues** (can defer):
- 🟡 **Missing docstrings**
- 🟡 **TODO comments in code**

---

### Stage 4 Summary

**Code Quality Review Result**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Medium Issues Found**: [List any medium issues]

---

## Stage 5: Performance Review 📊 MEDIUM

### 5.1 Query Performance

**Manual Review**: Examine query construction

**Commands to Run**:
```bash
# Review query structure
rg "select|where|order_by" backend/app/services/search_service.py -A 2
```

**Checklist**:
- [ ] Uses GIN indexes (verified in migration)
- [ ] Uses ts_rank_cd for relevance ranking
- [ ] Pagination implemented (limit, offset)
- [ ] Only selects needed columns
- [ ] Appropriate WHERE filters (status, is_public)

**Medium Issues** (can defer):
- 🟡 **Query could be optimized**
- 🟡 **Selecting unnecessary columns**

---

### 5.2 Search Vector Performance

**Manual Review**: Check search vector usage

**Checklist**:
- [ ] Search vectors auto-maintained by triggers (no manual updates)
- [ ] Only first 5000 chars of script_content indexed (memory optimization)
- [ ] Weighted search (title > description > content)

**High Issues** (should fix):
- 🟠 **Entire script_content indexed (memory issue)**

---

### Stage 5 Summary

**Performance Review Result**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

**Performance Issues Found**: [List any performance issues]

---

## Stage 6: Integration Testing 📊 MEDIUM

### 6.1 End-to-End Search Test

**Manual Test**: Test search functionality end-to-end

**Commands to Run**:
```bash
# Insert test data
psql -d podforger -c "INSERT INTO podcasts (title, description, user_id, is_public) VALUES ('AI Technology Podcast', 'Discussions about artificial intelligence', 1, true);"

# Test search query
psql -d podforger -c "SELECT title, search_vector @@ to_tsquery('english', 'artificial & intelligence') as matches FROM podcasts WHERE title = 'AI Technology Podcast';"

# Verify search_vector populated
psql -d podforger -c "SELECT title, search_vector IS NOT NULL as has_vector FROM podcasts WHERE title = 'AI Technology Podcast';"

# Clean up
psql -d podforger -c "DELETE FROM podcasts WHERE title = 'AI Technology Podcast';"
```

**Checklist**:
- [ ] Search vectors populated correctly
- [ ] Full-text search queries work
- [ ] Triggers fire on INSERT/UPDATE
- [ ] SearchService returns expected results

**High Issues** (should fix):
- 🟠 **Search not working end-to-end**

---

### Stage 6 Summary

**Integration Testing Result**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS WORK

---

## Final Review Decision

### Review Summary

**Stage 1: Database Changes**: [ ] PASS  [ ] FAIL

**Stage 2: TDD Compliance**: [ ] PASS  [ ] FAIL

**Stage 3: Security**: [ ] PASS  [ ] FAIL

**Stage 4: Code Quality**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Stage 5: Performance**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

**Stage 6: Integration Testing**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS WORK

---

### Issues Found

**CRITICAL Issues** (must fix before merge):
1. [Issue description]
2. [Issue description]

**HIGH Issues** (should fix before merge):
1. [Issue description]
2. [Issue description]

**MEDIUM Issues** (can defer to follow-up):
1. [Issue description]
2. [Issue description]

**LOW Issues** (nice to have):
1. [Issue description]
2. [Issue description]

---

### PASS/FAIL Decision

**Decision Criteria**:
- **PASS**: Zero CRITICAL issues + Zero HIGH issues
- **FAIL**: Any CRITICAL or unresolved HIGH issues

**FINAL DECISION**: [ ] ✅ PASS  [ ] ❌ FAIL

**Justification**: [Explain why PASS or FAIL]

---

## Output: Code Review Report

Generate a comprehensive code review report:

**File**: `docs/reports/F034-Part1-code-review-report.md`
**Template**: Use `docs/reports/template/Code-Review-Report-Template.md`

**Report Must Include**:
- Review summary (all stages)
- Issues found (categorized by severity)
- PASS/FAIL decision
- Recommendations for next steps
- Verification commands used
- Test coverage results
- Security scan results
- Migration test results

---

## If Review FAILS

If the review results in **FAIL**, the next step is:

1. **Launch Fixer Agent** to resolve CRITICAL and HIGH issues
2. **Provide Code Review Report** to Fixer Agent
3. **Re-run Code Review** after fixes are applied

---

## If Review PASSES

If the review results in **PASS**:

1. **Generate Final Code Review Report** with PASS status
2. **Code is ready for Part 2** (F034-Part2: Backend API Endpoints & Middleware)
3. **Feature can proceed to next phase**

---

**Review Prompt End**
