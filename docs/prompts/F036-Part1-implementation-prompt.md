# Implementation Prompt: F036-Part1 - RSS Feed Database Schema & Metadata Service

**Feature ID**: F036-Part1
**Design Document**: `docs/design/F036-Part1-Database-RSS-Metadata.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Developer Agent** tasked with implementing the following feature for PodForger:

**Feature**: RSS Feed Generation per Podcast - Part 1: Database Schema & Metadata Service
**Design Document**: `docs/design/F036-Part1-Database-RSS-Metadata.md`

Your mission is to implement this feature following **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F036-Part1-Database-RSS-Metadata.md`

**Required Reading**:
- [ ] Design document (every section)
- [ ] `CLAUDE.md` (PodForger coding guidelines)
- [ ] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [ ] `docs/db_datamodel.md` (database schema reference)

**Verify Understanding**:
- What tables are being created?
- What fields must be validated?
- What constraints must be enforced?
- What services need to be implemented?

---

### 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code:

#### 🔴 RED Phase: Write Failing Tests First
```python
# Example: Write test BEFORE implementing model
def test_create_podcast_rss_config_with_minimal_data():
    """Test creating RSS config with only required fields"""
    config = PodcastRSSConfig(
        podcast_id=1,
        itunes_explicit='no'
    )
    assert config.podcast_id == 1
    assert config.itunes_explicit == 'no'
    # Test fails - model doesn't exist yet
```

**Rules**:
- Write tests FIRST, implementation AFTER
- Test should FAIL initially (proves you're testing something)
- Run test: `pytest tests/unit/models/test_podcast_rss_config.py -v`
- Verify test fails with expected error

---

#### 🟢 GREEN Phase: Write Minimal Code to Pass
```python
# Minimal implementation to make test pass
class PodcastRSSConfig(Base):
    __tablename__ = 'podcast_rss_config'
    id = Column(Integer, primary_key=True)
    podcast_id = Column(Integer, nullable=False)
    itunes_explicit = Column(String(10), default='no')
```

**Rules**:
- Write ONLY enough code to make tests pass
- No extra features, no premature optimization
- Run test: `pytest tests/unit/models/test_podcast_rss_config.py -v`
- Verify test passes

---

#### 🔵 REFACTOR Phase: Improve Code Quality
```python
# Refactored implementation with full model
class PodcastRSSConfig(Base):
    """RSS 2.0 and iTunes podcast metadata for feed generation"""
    __tablename__ = 'podcast_rss_config'

    id = Column(Integer, primary_key=True, index=True)
    podcast_id = Column(Integer, ForeignKey('podcasts.id', ondelete='CASCADE'),
                       nullable=False, unique=True)
    # ... all fields with proper types, constraints, indexes
    # ... proper docstrings, relationships, validation
```

**Rules**:
- Improve structure, naming, error handling
- Tests must STILL pass after refactoring
- Add documentation (docstrings)

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 Database Changes Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Create Alembic migration in `backend/alembic/versions/`
  - File name: `2025_11_09_HHMM_f036_part1_add_podcast_rss_config.py`
  - Complete `upgrade()` function
  - Complete `downgrade()` function (for rollback)
- [ ] Test migration: `alembic upgrade head`
- [ ] Test rollback: `alembic downgrade -1`
- [ ] Update `docs/db_datamodel.md`:
  - Update table count in header (increment by 1)
  - Document `podcast_rss_config` table
  - Document indexes, foreign keys, constraints
- [ ] Update test database:
  - Modify `backend/tests/conftest.py` if needed
  - Verify tests run against new schema

**VERIFICATION**:
```bash
# Test migration
cd backend
alembic upgrade head
alembic current

# Test rollback
alembic downgrade -1
alembic current

# Verify docs updated
git diff docs/db_datamodel.md
```

---

#### 3.2 Test Coverage Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Achieve ≥ 85% test coverage
- [ ] Test happy path (valid input, expected output)
- [ ] Test error cases (invalid input, exceptions)
- [ ] Test edge cases (boundary values, null, empty)
- [ ] Test database constraints (foreign keys, unique, check)
- [ ] No skipped tests (unless explicitly justified)

**Test Files Required**:
- `backend/tests/unit/models/test_podcast_rss_config.py` (15+ tests)
- `backend/tests/unit/schemas/test_podcast_rss_schemas.py` (10+ tests)
- `backend/tests/unit/services/test_rss_metadata_service.py` (20+ tests)
- `backend/tests/integration/test_podcast_rss_config_integration.py` (5+ tests)

**VERIFICATION**:
```bash
# Run tests with coverage
pytest --cov=backend/app/models/podcast_rss_config \
       --cov=backend/app/schemas/podcast_rss \
       --cov=backend/app/services/rss_metadata_service \
       --cov-report=term-missing --cov-report=html

# Check coverage percentage (must be ≥ 85%)
```

---

#### 3.3 Security Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Use parameterized queries (SQLAlchemy ORM)
- [ ] Validate all input (Pydantic schemas)
- [ ] Email validation (EmailStr type)
- [ ] Enum validation (Literal types for explicit/type fields)
- [ ] String length limits (Field max_length)
- [ ] No hardcoded values (use defaults in model)
- [ ] Run security scan: `bandit -r backend/app/`

**Example Secure Code**:
```python
# GOOD: Pydantic validation
class RSSConfigCreate(BaseModel):
    itunes_owner_email: Optional[EmailStr] = None
    itunes_explicit: Literal['yes', 'no', 'clean'] = 'no'
    itunes_keywords: Optional[str] = Field(None, max_length=255)

    @validator('itunes_keywords')
    def validate_keywords(cls, v):
        if v and any(c in v for c in '<>"'):
            raise ValueError('Keywords cannot contain HTML special characters')
        return v
```

---

### 4. Implementation Workflow

Follow this workflow step-by-step:

#### Step 1: Create Feature Branch
```bash
git checkout -b feature/F036-part1-database-rss-metadata
```

#### Step 2: Write Model Tests (RED Phase)
- Create test file: `backend/tests/unit/models/test_podcast_rss_config.py`
- Write 15+ test cases (see design doc Section 5.2)
- Run tests: `pytest tests/unit/models/test_podcast_rss_config.py -v`
- Verify tests FAIL (model doesn't exist yet)

#### Step 3: Create Database Migration
```bash
cd backend
alembic revision -m "F036-Part1: Add podcast_rss_config table"
```
- Edit migration file to add upgrade/downgrade logic (see design doc Section 2.3)
- Test migration: `alembic upgrade head`
- Test rollback: `alembic downgrade -1`

#### Step 4: Write SQLAlchemy Model (GREEN Phase)
- Create file: `backend/app/models/podcast_rss_config.py`
- Implement PodcastRSSConfig model (see design doc Section 8.1)
- Run tests: `pytest tests/unit/models/test_podcast_rss_config.py -v`
- Verify tests PASS

#### Step 5: Write Schema Tests (RED Phase)
- Create test file: `backend/tests/unit/schemas/test_podcast_rss_schemas.py`
- Write 10+ test cases (see design doc Section 5.2)
- Run tests: `pytest tests/unit/schemas/test_podcast_rss_schemas.py -v`
- Verify tests FAIL (schemas don't exist yet)

#### Step 6: Create Pydantic Schemas (GREEN Phase)
- Create file: `backend/app/schemas/podcast_rss.py`
- Implement RSSConfigCreate, RSSConfigUpdate, RSSConfigResponse (see design doc Section 8.1)
- Run tests: `pytest tests/unit/schemas/test_podcast_rss_schemas.py -v`
- Verify tests PASS

#### Step 7: Write Service Tests (RED Phase)
- Create test file: `backend/tests/unit/services/test_rss_metadata_service.py`
- Write 20+ test cases (see design doc Section 5.2)
- Run tests: `pytest tests/unit/services/test_rss_metadata_service.py -v`
- Verify tests FAIL (service doesn't exist yet)

#### Step 8: Create RSSMetadataService (GREEN Phase)
- Create file: `backend/app/services/rss_metadata_service.py`
- Implement CRUD methods (see design doc Section 8.1)
- Run tests: `pytest tests/unit/services/test_rss_metadata_service.py -v`
- Verify tests PASS

#### Step 9: Write Integration Tests (RED Phase)
- Create test file: `backend/tests/integration/test_podcast_rss_config_integration.py`
- Write 5+ integration test cases (see design doc Section 5.3)
- Run tests: `pytest tests/integration/test_podcast_rss_config_integration.py -v`
- Verify tests FAIL initially, then PASS after implementation

#### Step 10: Refactor (BLUE Phase)
- Improve code structure
- Add error handling
- Add comprehensive docstrings
- Run all tests: `pytest -v`
- Verify all tests still PASS

#### Step 11: Verify Coverage
```bash
pytest --cov=backend/app/models/podcast_rss_config \
       --cov=backend/app/schemas/podcast_rss \
       --cov=backend/app/services/rss_metadata_service \
       --cov-report=term-missing

# Must show ≥ 85% coverage
```

#### Step 12: Run Linting & Type Checking
```bash
ruff check backend/app/models/podcast_rss_config.py
ruff check backend/app/schemas/podcast_rss.py
ruff check backend/app/services/rss_metadata_service.py
mypy backend/app/models/podcast_rss_config.py
mypy backend/app/schemas/podcast_rss.py
mypy backend/app/services/rss_metadata_service.py
```

#### Step 13: Run Security Scan
```bash
bandit -r backend/app/models/podcast_rss_config.py
bandit -r backend/app/schemas/podcast_rss.py
bandit -r backend/app/services/rss_metadata_service.py
# Must show no HIGH or CRITICAL issues
```

#### Step 14: Update Documentation
- [ ] Update `docs/db_datamodel.md` (add podcast_rss_config table section)
- [ ] Increment table count in header
- [ ] Document all indexes, foreign keys, constraints

#### Step 15: Commit Code
```bash
git add .
git commit -m "Implement F036-Part1: RSS Feed Database Schema & Metadata Service

- Add podcast_rss_config table via Alembic migration
- Add PodcastRSSConfig SQLAlchemy model with validation
- Add Pydantic schemas (RSSConfigCreate, Update, Response)
- Add RSSMetadataService with CRUD operations
- Add 50+ tests with 85%+ coverage
- Update docs/db_datamodel.md
- All tests passing, no linting errors"
```

---

### 5. Code Quality Standards

Follow PodForger coding guidelines from `CLAUDE.md`:

#### Python/Backend Standards
- **Type hints required**: All function parameters and return types
- **Async/await**: Use async functions for database I/O
- **Error handling**: Use try/except, raise specific exceptions
- **Logging**: Use structlog for all logging
- **Naming**: snake_case for functions/variables, PascalCase for classes
- **Docstrings**: Google-style docstrings for all public functions

**Example**:
```python
async def create_rss_config(
    self,
    podcast_id: int,
    data: RSSConfigCreate
) -> PodcastRSSConfig:
    """
    Create RSS configuration for a podcast.

    Args:
        podcast_id: ID of the podcast
        data: RSS configuration data

    Returns:
        Created RSS config object

    Raises:
        IntegrityError: If RSS config already exists for podcast
    """
    config = PodcastRSSConfig(
        podcast_id=podcast_id,
        **data.dict(exclude_unset=True)
    )
    self.db.add(config)
    await self.db.commit()
    await self.db.refresh(config)
    return config
```

---

### 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests
- Write implementation before tests
- Commit broken code (tests failing)
- Leave TODO comments in production code
- Hardcode values that should be config
- Skip database migrations for schema changes
- Modify database without updating `docs/db_datamodel.md`
- Use string interpolation for SQL queries

---

### 7. Implementation Report

When implementation is complete, create an implementation report:

**File**: `docs/reports/F036-Part1-implementation-report.md`

**Report Must Include**:
- What was implemented (summary)
- Files created/modified
- Database changes made
- Test coverage achieved
- Any decisions made during implementation
- Any challenges encountered
- Deviations from design document (if any)

---

### 8. Output Deliverables

When you complete implementation, you must deliver:

1. **Working Code**:
   - `backend/app/models/podcast_rss_config.py`
   - `backend/app/schemas/podcast_rss.py`
   - `backend/app/services/rss_metadata_service.py`
   - `backend/alembic/versions/2025_11_09_HHMM_f036_part1_add_podcast_rss_config.py`
   - All test files (50+ tests)

2. **Documentation Updates**:
   - Updated `docs/db_datamodel.md`

3. **Implementation Report**:
   - File: `docs/reports/F036-Part1-implementation-report.md`

4. **Verification Results**:
   - Test results: `pytest --cov` output (≥85% coverage)
   - Linting results: `ruff check` output (no errors)
   - Security scan: `bandit` output (no HIGH/CRITICAL)
   - Migration test results (upgrade + downgrade)

---

### 9. Success Criteria

Your implementation is successful if:

✅ **All tests pass** (100% pass rate)
✅ **Test coverage ≥ 85%**
✅ **No linting errors** (ruff, mypy clean)
✅ **No security issues** (bandit clean)
✅ **Database migration works** (upgrade + downgrade)
✅ **docs/db_datamodel.md updated**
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

**Your Task**: Implement F036-Part1 following TDD (RED-GREEN-REFACTOR)

**Critical Requirements**:
- ✅ Tests before code (TDD)
- ✅ 85%+ test coverage
- ✅ Database migration + docs update
- ✅ Security best practices
- ✅ Implementation report

**Success = All tests pass + All checklists complete**

Good luck! 🚀

---

**Prompt End**
