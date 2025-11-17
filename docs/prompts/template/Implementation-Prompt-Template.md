# Implementation Prompt: [Feature ID] - [Feature Name]

**Feature ID**: F0XX
**Design Document**: `docs/design/F0XX-Feature-Name.md`
**Target Agent**: AI Developer Agent
**Created**: YYYY-MM-DD
**Workflow**: Workflow A - Phase 3 (Implementation) OR Workflow B - Phase 2 (Implementation)

---

## AI Development Strategy Context

This template is **SUPERSEDED** by the new specialized agent prompts:
- **Backend Implementation Agent**: `docs/prompts/agents/04_BACKEND_IMPLEMENTATION_AGENT.md`
- **Frontend Implementation Agent**: `docs/prompts/agents/05_FRONTEND_IMPLEMENTATION_AGENT.md`

The new prompts include:
- ✅ **Contract-Driven TDD** (Test strategy → Scaffolding → Implementation)
- ✅ **Auto-generated types usage** (TypeScript from OpenAPI, Pydantic models)
- ✅ **Type safety enforcement** (never manual type definitions)
- ✅ **Complete implementations only** (no TODOs, no stubs, no placeholders)
- ✅ **80%+ code coverage** requirement with enforcement
- ✅ **Security best practices** (OWASP Top 10, input validation)
- ✅ **Performance optimization** (N+1 query prevention, caching)

**For New Implementations**:
- Backend work: Use `docs/prompts/agents/04_BACKEND_IMPLEMENTATION_AGENT.md`
- Frontend work: Use `docs/prompts/agents/05_FRONTEND_IMPLEMENTATION_AGENT.md`

**Reference**:
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow A - Phase 3: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md#phase-3-implementation`
- Workflow B - Phase 2: `docs/workflows/WORKFLOW_B_FAST_TRACK.md#phase-2-implementation`
- Contract Validation: `scripts/validate-and-generate-types.sh`

---

## Legacy Mission (For Reference Only)

⚠️ **NOTE**: The prompt below is kept for reference but should be replaced with the new specialized agent prompts.

You are an **AI Developer Agent** tasked with implementing the following feature for PodForger:

**Feature**: [Feature Name]
**Design Document**: `docs/design/F0XX-Feature-Name.md`

Your mission is to implement this feature following **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F0XX-Feature-Name.md`

**Required Reading**:
- [ ] Design document (every section)
- [ ] `CLAUDE.md` (PodForger coding guidelines)
- [ ] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [ ] `docs/db_datamodel.md` (if database changes)
- [ ] `docs/api-design.md` (if API changes)

**Verify Understanding**:
- What is the feature trying to achieve?
- What modules are affected (Backend, Frontend, Database)?
- What are the acceptance criteria?
- What are the critical verification points?

---

### 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code:

#### 🔴 RED Phase: Write Failing Tests First
```python
# Example: Write test BEFORE implementation
def test_create_podcast_with_valid_data():
    """Test podcast creation with valid input"""
    data = {"title": "Test Podcast", "language": "en"}

    result = create_podcast(data)

    assert result.id is not None
    assert result.title == "Test Podcast"
    assert result.language == "en"
```

**Rules**:
- Write tests FIRST, implementation AFTER
- Test should FAIL initially (proves you're testing something)
- Run test: `pytest tests/test_feature.py -v`
- Verify test fails with expected error

---

#### 🟢 GREEN Phase: Write Minimal Code to Pass
```python
# Minimal implementation to make test pass
def create_podcast(data):
    podcast = Podcast(
        title=data["title"],
        language=data["language"]
    )
    db.add(podcast)
    db.commit()
    return podcast
```

**Rules**:
- Write ONLY enough code to make tests pass
- No extra features, no premature optimization
- Run test: `pytest tests/test_feature.py -v`
- Verify test passes

---

#### 🔵 REFACTOR Phase: Improve Code Quality
```python
# Refactored implementation with validation, error handling
async def create_podcast(data: PodcastCreateRequest) -> Podcast:
    """
    Create a new podcast

    Args:
        data: Podcast creation data

    Returns:
        Created podcast object

    Raises:
        ValidationError: If data is invalid
    """
    # Validate input
    if not data.title or len(data.title) > 255:
        raise ValidationError("Invalid title")

    # Create podcast
    podcast = Podcast(**data.dict())

    # Save to database
    async with get_db_session() as session:
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

    return podcast
```

**Rules**:
- Improve structure, naming, error handling
- Tests must STILL pass after refactoring
- Extract functions, reduce duplication
- Add documentation

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 Database Changes Checklist ⚠️

If feature modifies database schema:

**REQUIRED ACTIONS**:
- [ ] Create Alembic migration in `backend/alembic/versions/`
  - File name: `YYYY_MM_DD_HHMM_f0XX_description.py`
  - Complete `upgrade()` function
  - Complete `downgrade()` function (for rollback)
- [ ] Test migration: `alembic upgrade head`
- [ ] Test rollback: `alembic downgrade -1`
- [ ] Update `docs/db_datamodel.md`:
  - Update table count in header (if new table)
  - Document new/modified tables
  - Document indexes, foreign keys, constraints
- [ ] Update test database:
  - Modify `backend/tests/conftest.py` if needed
  - Verify tests run against new schema
- [ ] Create seed data (if applicable):
  - Create file: `database/seed/F0XX_seed.sql`
  - Make it idempotent (ON CONFLICT handling)
  - Test seed file manually

**VERIFICATION**:
```bash
# Test migration
alembic upgrade head
alembic current

# Test rollback
alembic downgrade -1
alembic current

# Verify docs updated
git diff docs/db_datamodel.md
```

---

#### 3.2 API Endpoint Alignment Checklist ⚠️

If feature adds/modifies API endpoints:

**REQUIRED ACTIONS**:
- [ ] Document endpoints in `docs/api-design.md` BEFORE coding
- [ ] Ensure Backend URL exactly matches Frontend URL
  - Backend: `/api/v1/podcasts/{id}`
  - Frontend: `/api/v1/podcasts/{id}` (MUST MATCH)
- [ ] Use consistent path parameters: `{id}` not `{podcast_id}` in URL
- [ ] Document request/response schemas
- [ ] Document authentication requirements
- [ ] Add examples of requests/responses

**VERIFICATION**:
```bash
# Search backend endpoints
rg "@router\.(get|post|put|patch|delete)" backend/

# Search frontend API calls
rg "(fetch|axios)\(" frontend/

# Compare URLs manually - ensure exact match
```

---

#### 3.3 Seed Data Checklist ⚠️

If feature requires configuration or reference data:

**REQUIRED ACTIONS**:
- [ ] Create seed SQL file: `database/seed/F0XX_seed.sql`
- [ ] Use idempotent SQL (ON CONFLICT DO UPDATE)
- [ ] Test seed file: `psql -d podforger < database/seed/F0XX_seed.sql`
- [ ] Run seed file twice to verify idempotency
- [ ] Commit seed file to git

**Example Idempotent Seed**:
```sql
INSERT INTO podforger_config (config_key, config_value, description)
VALUES ('feature_enabled', 'true', 'Enable feature F0XX')
ON CONFLICT (config_key) DO UPDATE
  SET config_value = EXCLUDED.config_value;
```

---

#### 3.4 Test Coverage Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Achieve ≥ 85% test coverage
- [ ] Test happy path (valid input, expected output)
- [ ] Test error cases (invalid input, exceptions)
- [ ] Test edge cases (boundary values, null, empty)
- [ ] Test authentication/authorization (if applicable)
- [ ] No skipped tests (unless explicitly justified)

**VERIFICATION**:
```bash
# Run tests with coverage
pytest --cov=backend --cov-report=term-missing --cov-report=html

# Check coverage percentage
# Must be ≥ 85%
```

---

#### 3.5 Security Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Use parameterized queries (prevent SQL injection)
- [ ] Sanitize user input (prevent XSS)
- [ ] Validate all input (type, length, format)
- [ ] Add authentication checks (if endpoint is protected)
- [ ] Add authorization checks (role/permission)
- [ ] No hardcoded secrets (use environment variables)
- [ ] Run security scan: `bandit -r backend/`

**Example Secure Code**:
```python
# GOOD: Parameterized query
result = await session.execute(
    select(Podcast).where(Podcast.id == podcast_id)
)

# BAD: String interpolation (SQL injection risk)
query = f"SELECT * FROM podcasts WHERE id = {podcast_id}"
```

---

### 4. Implementation Workflow

Follow this workflow step-by-step:

#### Step 1: Create Feature Branch
```bash
git checkout -b feature/F0XX-feature-name
```

#### Step 2: Write Tests (RED Phase)
- Create test file: `backend/tests/unit/test_feature.py`
- Write comprehensive test cases (see design doc Section 5)
- Run tests: `pytest -v`
- Verify tests FAIL

#### Step 3: Write Implementation (GREEN Phase)
- Create implementation files (see design doc Section 8)
- Write minimal code to pass tests
- Run tests: `pytest -v`
- Verify tests PASS

#### Step 4: Refactor (BLUE Phase)
- Improve code structure
- Add error handling
- Add documentation (docstrings)
- Run tests again: `pytest -v`
- Verify tests still PASS

#### Step 5: Verify Coverage
```bash
pytest --cov=backend --cov-report=term-missing
# Must show ≥ 85% coverage
```

#### Step 6: Run Linting & Type Checking
```bash
ruff check backend/
mypy backend/
```

#### Step 7: Run Security Scan
```bash
bandit -r backend/
# Must show no HIGH or CRITICAL issues
```

#### Step 8: Create Migration (if applicable)
```bash
# Generate migration
alembic revision -m "F0XX: Add feature_table"

# Edit migration file to add upgrade/downgrade logic
# Test migration
alembic upgrade head
alembic downgrade -1
```

#### Step 9: Update Documentation
- [ ] Update `docs/db_datamodel.md` (if DB changes)
- [ ] Update `docs/api-design.md` (if API changes)
- [ ] Update `CLAUDE.md` (if new patterns)
- [ ] Create seed file (if needed)

#### Step 10: Commit Code
```bash
git add .
git commit -m "Implement F0XX: [Feature Name]

- Add [feature component 1]
- Add [feature component 2]
- Add tests with 85%+ coverage
- Update database schema
- Update API documentation
- Create seed data"
```

---

### 5. Code Quality Standards

Follow PodForger coding guidelines from `CLAUDE.md`:

#### Python/Backend Standards
- **Type hints required**: All function parameters and return types
- **Async/await**: Use async functions for I/O operations
- **Error handling**: Use try/except, raise specific exceptions
- **Logging**: Use structlog for all logging
- **Naming**: snake_case for functions/variables, PascalCase for classes
- **Docstrings**: Google-style docstrings for all public functions

**Example**:
```python
async def create_podcast(
    data: PodcastCreateRequest,
    user: User,
    db: AsyncSession
) -> Podcast:
    """
    Create a new podcast for the given user.

    Args:
        data: Podcast creation data
        user: Authenticated user creating the podcast
        db: Database session

    Returns:
        Created podcast object

    Raises:
        ValidationError: If data is invalid
        PermissionError: If user not authorized
    """
    # Implementation
```

#### TypeScript/Frontend Standards
- **Type safety**: Define interfaces for all data structures
- **Async/await**: Use async functions for API calls
- **Error handling**: Use try/catch, show user-friendly errors
- **Component structure**: Functional components with hooks
- **Naming**: camelCase for functions/variables, PascalCase for components

**Example**:
```typescript
interface PodcastCreateRequest {
  title: string;
  description: string;
  language: string;
}

async function createPodcast(
  data: PodcastCreateRequest
): Promise<Podcast> {
  try {
    const response = await fetch('/api/v1/podcasts', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });

    if (!response.ok) {
      throw new Error('Failed to create podcast');
    }

    return await response.json();
  } catch (error) {
    console.error('Error creating podcast:', error);
    throw error;
  }
}
```

---

### 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests
- Write implementation before tests
- Commit broken code (tests failing)
- Leave TODO comments in production code
- Hardcode values that should be config
- Use string interpolation for SQL queries
- Commit secrets or API keys
- Skip database migrations for schema changes
- Create endpoints without documenting in `docs/api-design.md`
- Modify database without updating `docs/db_datamodel.md`

---

### 7. Implementation Report

When implementation is complete, create an implementation report:

**File**: `docs/reports/F0XX-implementation-report.md`
**Template**: Use `docs/reports/template/Implementation-Report-Template.md`

**Report Must Include**:
- What was implemented (summary)
- Files created/modified
- Database changes made
- API endpoints added
- Test coverage achieved
- Any decisions made during implementation
- Any blockers or challenges encountered
- Deviations from design document (if any)

---

### 8. Output Deliverables

When you complete implementation, you must deliver:

1. **Working Code**:
   - All implementation files
   - All test files
   - Database migration (if applicable)
   - Seed data file (if applicable)

2. **Documentation Updates**:
   - Updated `docs/db_datamodel.md` (if applicable)
   - Updated `docs/api-design.md` (if applicable)
   - Updated `CLAUDE.md` (if new patterns)

3. **Implementation Report**:
   - File: `docs/reports/F0XX-implementation-report.md`
   - Documents what was built and decisions made

4. **Verification Results**:
   - Test results: `pytest --cov` output
   - Linting results: `ruff check` output
   - Security scan: `bandit` output
   - Migration test results

---

### 9. Success Criteria

Your implementation is successful if:

✅ **All tests pass** (100% pass rate)
✅ **Test coverage ≥ 85%**
✅ **No linting errors** (ruff, mypy clean)
✅ **No security issues** (bandit clean)
✅ **Database migration works** (if applicable)
✅ **API endpoints documented** (if applicable)
✅ **Seed data created** (if applicable)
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

**Your Task**: Implement feature F0XX following TDD (RED-GREEN-REFACTOR)

**Critical Requirements**:
- ✅ Tests before code (TDD)
- ✅ 85%+ test coverage
- ✅ Database migration + docs (if DB changes)
- ✅ API documentation (if API changes)
- ✅ Seed data (if config needed)
- ✅ Security best practices
- ✅ Implementation report

**Success = All tests pass + All checklists complete**

Good luck! 🚀

---

**Prompt End**
