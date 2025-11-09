# Implementation Prompt: F034-Part1 - Database Schema & Backend Search Service

**Feature ID**: F034-Part1
**Design Document**: `docs/design/F034-Part1-Database-Search-Service.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Developer Agent** tasked with implementing the following feature for PodForger:

**Feature**: F034-Part1 - Database Schema & Backend Search Service
**Design Document**: `docs/design/F034-Part1-Database-Search-Service.md`

Your mission is to implement PostgreSQL full-text search infrastructure and core search service logic following **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F034-Part1-Database-Search-Service.md`

**Required Reading**:
- [ ] Design document (every section)
- [ ] `CLAUDE.md` (PodForger coding guidelines)
- [ ] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [ ] `docs/db_datamodel.md` (current database schema)
- [ ] `docs/architecture.md` (system architecture)

**Verify Understanding**:
- What is the feature trying to achieve? (Full-text search on podcasts, episodes, topics)
- What modules are affected? (Backend, Database)
- What are the acceptance criteria? (See Design Doc Section 10)
- What are the critical verification points? (Migration, triggers, indexes, SearchService)

---

### 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code:

#### 🔴 RED Phase: Write Failing Tests First
```python
# Example: Write test BEFORE implementation
@pytest.mark.asyncio
async def test_search_podcasts_by_title(test_db):
    """Test searching podcasts by title"""
    # Arrange
    podcast = await create_test_podcast(title="AI Technology News")
    service = SearchService(test_db)

    # Act
    results = await service.search_podcasts("AI Technology")

    # Assert
    assert len(results) == 1
    assert results[0].title == "AI Technology News"
```

**Rules**:
- Write tests FIRST, implementation AFTER
- Test should FAIL initially (proves you're testing something)
- Run test: `pytest tests/unit/services/test_search_service.py::test_search_podcasts_by_title -v`
- Verify test fails with expected error (SearchService not implemented yet)

---

#### 🟢 GREEN Phase: Write Minimal Code to Pass
```python
# Minimal implementation to make test pass
async def search_podcasts(self, query: str, **kwargs):
    stmt = select(Podcast).where(
        Podcast.search_vector.op('@@')(func.to_tsquery('english', query))
    )
    result = await self.db.execute(stmt)
    podcasts = result.scalars().all()

    return [
        SearchResult(
            id=p.podcast_id,
            type=SearchResultType.PODCAST,
            title=p.title,
            description=p.description,
            rank=0.0
        )
        for p in podcasts
    ]
```

**Rules**:
- Write ONLY enough code to make tests pass
- No extra features, no premature optimization
- Run test: `pytest tests/unit/services/test_search_service.py::test_search_podcasts_by_title -v`
- Verify test passes

---

#### 🔵 REFACTOR Phase: Improve Code Quality
```python
# Refactored implementation with ranking, validation, error handling
async def search_podcasts(
    self,
    query: str,
    user: Optional[User] = None,
    limit: int = 20,
    offset: int = 0
) -> List[SearchResult]:
    """
    Search podcasts by title, description, and topic_focus.

    Args:
        query: Search query string
        user: Optional authenticated user (for private podcast access)
        limit: Maximum results to return (1-1000)
        offset: Number of results to skip (pagination)

    Returns:
        List of search results with relevance ranking
    """
    # Validate and sanitize query
    parsed_query = self._parse_query(query)
    if not parsed_query:
        return []

    # Build search query with ranking
    ts_query = func.to_tsquery('english', parsed_query)

    stmt = (
        select(
            Podcast.podcast_id,
            Podcast.title,
            Podcast.description,
            Podcast.cover_image,
            Podcast.is_public,
            func.ts_rank_cd(Podcast.search_vector, ts_query).label('rank')
        )
        .where(Podcast.search_vector.op('@@')(ts_query))
    )

    # Apply privacy filter
    if user is None:
        stmt = stmt.where(Podcast.is_public == True)
    else:
        stmt = stmt.where(
            (Podcast.is_public == True) | (Podcast.user_id == user.user_id)
        )

    # Apply status filter
    stmt = stmt.where(Podcast.status == 'active')

    # Order by rank and apply pagination
    stmt = stmt.order_by(desc('rank')).limit(limit).offset(offset)

    # Execute query
    try:
        result = await self.db.execute(stmt)
        rows = result.all()
    except Exception as e:
        logger.error(f"Search query failed: {e}")
        raise SearchServiceError(f"Failed to execute search query: {e}")

    # Convert to SearchResult objects
    return [
        SearchResult(
            id=row.podcast_id,
            type=SearchResultType.PODCAST,
            title=row.title,
            description=row.description,
            rank=row.rank,
            cover_image=row.cover_image,
            is_public=row.is_public
        )
        for row in rows
    ]
```

**Rules**:
- Improve structure, naming, error handling
- Tests must STILL pass after refactoring
- Extract functions, reduce duplication
- Add documentation

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 Database Changes Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Create Alembic migration: `backend/alembic/versions/2025_11_09_1400_f034_part1_add_full_text_search.py`
  - Complete `upgrade()` function with:
    - Add `search_vector` columns to podcasts, episodes, topics
    - Create GIN indexes
    - Create trigger functions
    - Create triggers
    - Populate existing rows
  - Complete `downgrade()` function (for rollback):
    - Drop triggers
    - Drop trigger functions
    - Drop indexes
    - Drop columns
- [ ] Test migration: `alembic upgrade head`
- [ ] Test rollback: `alembic downgrade -1`
- [ ] Update `docs/db_datamodel.md`:
  - Update table sections for podcasts, episodes, topics
  - Document new search_vector columns
  - Document GIN indexes
  - Document triggers
  - Add full-text search documentation section

**VERIFICATION**:
```bash
# Test migration
cd backend
alembic upgrade head
alembic current

# Verify columns added
psql -d podforger -c "\d podcasts" | grep search_vector
psql -d podforger -c "\d episodes" | grep search_vector
psql -d podforger -c "\d topics" | grep search_vector

# Verify indexes created
psql -d podforger -c "\di" | grep search_vector

# Verify triggers created
psql -d podforger -c "SELECT tgname FROM pg_trigger WHERE tgname LIKE '%search_vector%';"

# Test rollback
alembic downgrade -1
alembic current

# Verify columns removed
psql -d podforger -c "\d podcasts" | grep search_vector
# Should return nothing

# Upgrade again for testing
alembic upgrade head
```

---

#### 3.2 Test Coverage Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Achieve ≥ 85% test coverage for `SearchService`
- [ ] Write 30+ unit tests (see Design Doc Section 5.1 for test cases)
- [ ] Write 10+ integration tests (see Design Doc Section 5.2)
- [ ] Test happy path (valid input, expected output)
- [ ] Test error cases (invalid input, exceptions, database errors)
- [ ] Test edge cases (empty query, long query, special characters)
- [ ] Test authentication/authorization (public vs private podcasts)
- [ ] No skipped tests

**Test File Structure**:
```
backend/tests/
├── unit/
│   └── services/
│       └── test_search_service.py (30+ tests)
├── integration/
│   └── test_search_integration.py (10+ tests)
└── conftest.py (update with search test fixtures)
```

**VERIFICATION**:
```bash
# Run tests with coverage
cd backend
pytest tests/unit/services/test_search_service.py -v
pytest tests/integration/test_search_integration.py -v

# Check coverage
pytest --cov=app.services.search_service --cov-report=term-missing --cov-report=html

# Coverage must be ≥ 85%
```

---

#### 3.3 Security Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Use parameterized queries (prevent SQL injection)
- [ ] Sanitize search query input (remove dangerous characters)
- [ ] Validate limit parameter (1-1000)
- [ ] Validate offset parameter (≥ 0)
- [ ] Implement public/private filtering (privacy protection)
- [ ] No hardcoded values
- [ ] Run security scan: `bandit -r backend/app/`

**Example Secure Query Construction**:
```python
# GOOD: Parameterized query with SQLAlchemy
stmt = select(Podcast).where(
    Podcast.search_vector.op('@@')(func.to_tsquery('english', sanitized_query))
)

# BAD: String interpolation (SQL injection risk)
query_str = f"SELECT * FROM podcasts WHERE search_vector @@ to_tsquery('english', '{user_query}')"
```

---

### 4. Implementation Workflow

Follow this workflow step-by-step:

#### Step 1: Create Feature Branch
```bash
git checkout main
git pull origin main
git checkout -b feature/F034-part1-database-search-service
```

#### Step 2: Create Database Migration (RED Phase)
```bash
cd backend

# Generate migration file
alembic revision -m "F034-Part1: Add full-text search infrastructure"

# Edit migration file: backend/alembic/versions/2025_11_09_HHMM_f034_part1_add_full_text_search.py
# Add upgrade() and downgrade() SQL from Design Doc Section 2.1
```

#### Step 3: Write Tests (RED Phase)
```bash
# Create test file
touch backend/tests/unit/services/test_search_service.py

# Write test cases (see Design Doc Section 5.1)
# Start with simplest tests:
# - test_parse_query_simple_keyword
# - test_search_podcasts_by_title
# - test_search_episodes_by_title
# - test_search_topics_by_title

# Run tests - they should FAIL (SearchService not implemented yet)
pytest backend/tests/unit/services/test_search_service.py -v
```

#### Step 4: Write Implementation (GREEN Phase)
```bash
# Create service file
touch backend/app/services/search_service.py

# Write minimal implementation to pass tests
# Implement:
# - SearchService class
# - __init__ method
# - _parse_query method (basic version)
# - search_podcasts method (basic version)
# - search_episodes method (basic version)
# - search_topics method (basic version)

# Run tests - they should now PASS
pytest backend/tests/unit/services/test_search_service.py -v
```

#### Step 5: Refactor (BLUE Phase)
```bash
# Improve implementation:
# - Add error handling
# - Add input validation
# - Add ranking
# - Add privacy filtering
# - Add pagination
# - Add docstrings
# - Optimize queries

# Run tests again - they should still PASS
pytest backend/tests/unit/services/test_search_service.py -v
```

#### Step 6: Add Remaining Tests
```bash
# Add more test cases from Design Doc Section 5.1:
# - Query parsing tests (8 tests)
# - Podcast search tests (7 tests)
# - Episode search tests (5 tests)
# - Topic search tests (3 tests)
# - Multi-table search tests (4 tests)
# - Error handling tests (3 tests)

# Total: 30+ tests

# Run all tests
pytest backend/tests/unit/services/test_search_service.py -v

# All tests should PASS
```

#### Step 7: Add Integration Tests
```bash
# Create integration test file
touch backend/tests/integration/test_search_integration.py

# Write integration tests (see Design Doc Section 5.2)
# - Test trigger auto-updates
# - Test search vector population
# - Test query performance

# Run integration tests
pytest backend/tests/integration/test_search_integration.py -v
```

#### Step 8: Verify Coverage
```bash
pytest --cov=app.services.search_service --cov-report=term-missing --cov-report=html

# Coverage report must show ≥ 85%
# If < 85%, add more tests for uncovered lines
```

#### Step 9: Run Linting & Type Checking
```bash
ruff check backend/app/services/search_service.py
mypy backend/app/services/search_service.py

# Fix any linting or type errors
```

#### Step 10: Run Security Scan
```bash
bandit -r backend/app/services/search_service.py

# Must show no HIGH or CRITICAL issues
```

#### Step 11: Test Migration
```bash
# Test upgrade
alembic upgrade head

# Verify migration applied
alembic current
psql -d podforger -c "\d podcasts" | grep search_vector

# Test rollback
alembic downgrade -1
psql -d podforger -c "\d podcasts" | grep search_vector
# Should show nothing (column removed)

# Upgrade again
alembic upgrade head
```

#### Step 12: Update Documentation
```bash
# Update docs/db_datamodel.md
# Add sections for:
# - search_vector columns on podcasts, episodes, topics
# - GIN indexes
# - Triggers
# - Full-text search overview

# Verify docs updated
git diff docs/db_datamodel.md
```

#### Step 13: Commit Code
```bash
git add .
git commit -m "Implement F034-Part1: Database Schema & Backend Search Service

- Add search_vector columns to podcasts, episodes, topics tables
- Create GIN indexes for fast full-text search
- Implement trigger functions for auto-updating search vectors
- Implement SearchService with search_podcasts, search_episodes, search_topics methods
- Add query parsing and sanitization (SQL injection prevention)
- Add privacy filtering (public/private podcasts)
- Add relevance ranking using ts_rank_cd
- Add 30+ unit tests with 85%+ coverage
- Add 10+ integration tests
- Update docs/db_datamodel.md with full-text search documentation

Tests: 40+ tests, 100% pass rate, 87% coverage
Migration: Tested (upgrade + downgrade)
Security: bandit scan clean
"
```

---

### 5. Code Quality Standards

Follow PodForger coding guidelines from `CLAUDE.md`:

#### Python/Backend Standards
- **Type hints required**: All function parameters and return types
- **Async/await**: Use async functions for database operations
- **Error handling**: Use try/except, raise specific exceptions
- **Logging**: Use structlog for all logging
- **Naming**: snake_case for functions/variables, PascalCase for classes
- **Docstrings**: Google-style docstrings for all public functions

**Example**:
```python
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

logger = structlog.get_logger(__name__)

class SearchService:
    """Service for full-text search across podcasts, episodes, and topics"""

    def __init__(self, db: AsyncSession):
        """
        Initialize search service.

        Args:
            db: Async database session
        """
        self.db = db

    async def search_podcasts(
        self,
        query: str,
        user: Optional[User] = None,
        limit: int = 20,
        offset: int = 0
    ) -> List[SearchResult]:
        """
        Search podcasts by title, description, and topic_focus.

        Args:
            query: Search query string
            user: Optional authenticated user (for private podcast access)
            limit: Maximum results to return (1-1000)
            offset: Number of results to skip (pagination)

        Returns:
            List of search results with relevance ranking

        Raises:
            ValidationError: If query or parameters invalid
            SearchServiceError: If database error occurs

        Example:
            >>> service = SearchService(db_session)
            >>> results = await service.search_podcasts("AI technology", limit=10)
            >>> for result in results:
            ...     print(f"{result.title} (rank: {result.rank})")
        """
        logger.info("search_podcasts_called", query=query, user_id=user.user_id if user else None, limit=limit)

        # Validate parameters
        if limit < 1 or limit > 1000:
            raise ValidationError("Limit must be between 1 and 1000")
        if offset < 0:
            raise ValidationError("Offset must be >= 0")

        # Implementation...
```

---

### 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests
- Write implementation before tests
- Commit broken code (tests failing)
- Leave TODO comments in production code
- Hardcode values that should be config
- Use string interpolation for SQL queries (f"SELECT * FROM {table}")
- Skip database migration for schema changes
- Modify database without updating `docs/db_datamodel.md`

---

### 7. Implementation Report

When implementation is complete, create an implementation report:

**File**: `docs/reports/F034-Part1-implementation-report.md`
**Template**: Use `docs/reports/template/Implementation-Report-Template.md`

**Report Must Include**:
- What was implemented (summary)
- Files created/modified
- Database changes made (migration details)
- Test coverage achieved (percentage, number of tests)
- Any decisions made during implementation
- Any blockers or challenges encountered
- Deviations from design document (if any)

---

### 8. Output Deliverables

When you complete implementation, you must deliver:

1. **Working Code**:
   - `backend/app/services/search_service.py` - SearchService implementation
   - `backend/app/schemas/search.py` - SearchResult, SearchResultType schemas
   - `backend/tests/unit/services/test_search_service.py` - 30+ unit tests
   - `backend/tests/integration/test_search_integration.py` - 10+ integration tests
   - `backend/alembic/versions/2025_11_09_HHMM_f034_part1_add_full_text_search.py` - Migration

2. **Documentation Updates**:
   - Updated `docs/db_datamodel.md` (search_vector columns, indexes, triggers)

3. **Implementation Report**:
   - File: `docs/reports/F034-Part1-implementation-report.md`
   - Documents what was built and decisions made

4. **Verification Results**:
   - Test results: `pytest --cov` output showing 85%+ coverage
   - Linting results: `ruff check` output (clean)
   - Type checking: `mypy` output (clean)
   - Security scan: `bandit` output (no HIGH/CRITICAL)
   - Migration test results (upgrade + downgrade successful)

---

### 9. Success Criteria

Your implementation is successful if:

✅ **All tests pass** (100% pass rate, 40+ tests)
✅ **Test coverage ≥ 85%** (for SearchService)
✅ **No linting errors** (ruff, mypy clean)
✅ **No security issues** (bandit clean)
✅ **Database migration works** (upgrade + downgrade)
✅ **Triggers fire correctly** (search vectors auto-update)
✅ **GIN indexes created** (verified in database)
✅ **Documentation updated** (docs/db_datamodel.md)
✅ **Implementation report complete**

---

### 10. If You Get Stuck

If you encounter blockers:

1. **Document the blocker** in implementation report
2. **Describe what you tried** to resolve it
3. **Ask specific questions** about the blocker
4. **Do not leave broken code** - ensure tests pass for what IS implemented
5. **Mark incomplete parts clearly** in the report

---

## Summary

**Your Task**: Implement F034-Part1 (Database Schema & Backend Search Service) following TDD

**Critical Requirements**:
- ✅ Tests before code (TDD)
- ✅ 85%+ test coverage (40+ tests)
- ✅ Database migration + docs
- ✅ SearchService with all methods
- ✅ SQL injection prevention
- ✅ Privacy filtering
- ✅ Implementation report

**Success = All tests pass + Migration works + All checklists complete**

Good luck! 🚀

---

**Prompt End**
