# DD-XX Implementation Prompt: [Feature Name]

**Workflow**: Workflow A - Phase 3 OR Workflow B - Phase 2

## AI Development Strategy Context

⚠️ **NOTE**: This template is **SUPERSEDED** by the new specialized agent prompts:
- **Backend Implementation Agent**: `docs/prompts/agents/04_BACKEND_IMPLEMENTATION_AGENT.md`
- **Frontend Implementation Agent**: `docs/prompts/agents/05_FRONTEND_IMPLEMENTATION_AGENT.md`

**For New Implementations**: Use the specialized prompts above which include:
- ✅ Contract-Driven TDD (Test strategy → Scaffolding → Implementation)
- ✅ Auto-generated types usage (TypeScript from OpenAPI, Pydantic models)
- ✅ Complete implementations only (no TODOs, stubs, placeholders)
- ✅ 80%+ code coverage enforcement
- ✅ Security best practices (OWASP Top 10)

---

## Legacy Context (For Reference Only)

You are an AI developer implementing the **[Feature Name]** for PodForger. [Brief description of what this feature does and why it's important for the system].

## Required Reading (READ THESE FIRST)

**CRITICAL**: Read these documents in order before starting implementation:

1. **Project Instructions**:
   - `CLAUDE.md` - TDD requirements, quality standards, AI-first development philosophy
   - `docs/AI_DEVELOPMENT_STRATEGY.md` - NEW: AI-driven workflow specifications

2. **Database Schema** (if applicable):
   - `docs/db_datamodel.md` - [Specific tables: table1, table2, table3]

3. **Design Document**:
   - `docs/design/DD-XX-[Feature-Name].md` - Complete specification ([line count] lines)

4. **Related Designs** (if applicable):
   - `docs/design/DD-YY-[Related-Feature].md` - [Brief description of dependency]
   - `docs/design/DD-ZZ-[Related-Feature].md` - [Brief description of dependency]

5. **Contract Validation** (if API changes):
   - Run `scripts/validate-and-generate-types.sh` to ensure types are synchronized

## Your Task

Implement [feature name] including:

1. **[Component 1 Name]** ([Brief description])
2. **[Component 2 Name]** ([Brief description])
3. **[Component 3 Name]** ([Brief description])
4. **[Component N Name]** ([Brief description])

**Time Estimate**: [X] hours

---

## Implementation Order

### Phase 1: Dependencies ([time estimate])

**Verify existing dependencies**:
```toml
[List any dependencies that should already be installed from previous DDs]
```

**Install required packages** (if any new ones):
```bash
poetry add [package-name] [package-name]
```

**Verify database schema** (if applicable):
```bash
# Check that required tables exist
psql -d podforger -c "\d [table_name]"
```

**Expected Output**: [What you should see]

**Migrations needed**: [Yes/No - if yes, specify what migrations are needed]

---

### Phase 2: TDD - Write Tests FIRST ([time estimate])

**CRITICAL**: Write ALL tests BEFORE implementing any services or endpoints.

#### Unit Tests: [ServiceName] ([N] tests)

**File**: `tests/unit/test_[service_name].py`

**Test List**:
1. `test_[feature]_[scenario]` - [Description]
2. `test_[feature]_[scenario]` - [Description]
3. `test_[feature]_[scenario]` - [Description]
[... list all tests]

**Test Example**:
```python
import pytest
from backend.services.[service_name] import [ServiceClass]

class Test[ServiceClass]:

    @pytest.mark.asyncio
    async def test_[feature]_[scenario](self, db_session, [fixtures]):
        """Test [specific behavior being tested]"""
        service = [ServiceClass](db_session)

        # Arrange
        [setup test data]

        # Act
        result = await service.[method_name]([params])

        # Assert
        assert [expected behavior]
```

**Run tests** (they should FAIL):
```bash
pytest tests/unit/test_[service_name].py -v
```

#### Integration Tests: [Feature Name] ([N] tests)

**File**: `tests/integration/test_[feature]_api.py`

**Test List**:
1. `test_[endpoint]_[scenario]` - [Description]
2. `test_[endpoint]_[scenario]` - [Description]
[... list all tests]

**Run tests** (they should FAIL):
```bash
pytest tests/integration/test_[feature]_api.py -v
```

#### Edge Case Tests ([N] tests)

List critical edge cases that must be tested:
- [Edge case 1]
- [Edge case 2]
- [Edge case 3]

### Expected Test Status After Phase 2

```
Total: [N] failed, 0 passed
```

**This is CORRECT**. You've written tests that describe the desired behavior.

---

### Phase 3: Implement [Component 1] ([time estimate])

**File**: `backend/services/[component_name].py`

#### Implementation Checklist

- [ ] Class: `[ClassName]`
- [ ] Method: `[method_name]()` - [Description]
- [ ] Method: `[method_name]()` - [Description]
- [ ] [Additional requirements]
- [ ] Logging: All operations with structlog
- [ ] Type hints: All functions have type annotations
- [ ] Docstrings: All public methods documented

#### Key Implementation Examples from Design Document

**[Feature 1 Implementation]**:
```python
async def [method_name](
    self,
    [param1]: [type],
    [param2]: Optional[type] = None
) -> [return_type]:
    """
    [Method description]

    Args:
        [param1]: [Description]
        [param2]: [Description]

    Returns:
        [Return value description]

    Raises:
        [ExceptionType]: [When this is raised]
    """
    # Implementation example from design doc
    [code example]
```

#### Run Unit Tests (should PASS now)

```bash
pytest tests/unit/test_[component].py -v
```

**Expected Output**:
```
Total: [N] passed, 0 failed
```

---

### Phase 4: Implement [Component 2] ([time estimate])

[Repeat Phase 3 structure for each component]

---

### Phase N: Implement Pydantic Models ([time estimate])

**File**: `backend/schemas/[feature].py`

#### Models to Implement

- [ ] `[ModelName]Request` - Request schema for [operation]
- [ ] `[ModelName]Response` - Response schema for [operation]
- [ ] `[ModelName]ListResponse` - Response schema for list operations
- [ ] Field validation with Pydantic

#### Example from Design Document

```python
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class [ModelName](BaseModel):
    [field_name]: [type]
    [field_name]: Optional[type]
    [field_name]: [type] = Field(..., description="[description]")
```

---

### Phase N+1: Implement API Endpoints ([time estimate])

**File**: `backend/api/routes/[feature].py`

#### Endpoints to Implement

- [ ] `GET /api/v1/[resource]` - [Description]
- [ ] `POST /api/v1/[resource]` - [Description]
- [ ] `GET /api/v1/[resource]/{id}` - [Description]
- [ ] `PUT /api/v1/[resource]/{id}` - [Description]
- [ ] `DELETE /api/v1/[resource]/{id}` - [Description]

#### Security Requirements

**All endpoints require**:
- JWT authentication
- [Specific authorization rules]

**Role Requirements**:
- [Operation]: [role requirement]
- [Operation]: [role requirement]

**Endpoint Example**:
```python
@router.get("/api/v1/[resource]")
async def [endpoint_name](
    [param]: [type],
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session)
):
    service = [ServiceClass](session)

    # Validate permissions
    [authorization logic]

    # Perform operation
    result = await service.[method]([params])

    return result
```

#### Run Integration Tests (should PASS now)

```bash
pytest tests/integration/test_[feature]_api.py -v
```

**Expected Output**:
```
Total: [N] passed, 0 failed
```

---

### Phase N+2: Security Implementation ([time estimate])

#### Security Checklist

- [ ] JWT authentication on all endpoints
- [ ] [Specific authorization validation]
- [ ] [Security requirement]
- [ ] Input validation with Pydantic
- [ ] SQL injection prevention (SQLAlchemy ORM only)
- [ ] No sensitive data in logs
- [ ] [Additional security measures]

#### Run Security Tests (should PASS now)

```bash
pytest tests/security/test_[feature]_security.py -v
```

**Expected Output**:
```
Total: [N] passed, 0 failed
```

---

### Phase N+3: Observability ([time estimate])

#### Metrics to Implement

**File**: `backend/metrics/[feature]_metrics.py`

```python
from prometheus_client import Counter, Gauge, Histogram

# [Feature] metrics
[metric_name] = Counter(
    "[metric_name]",
    "[Description]",
    ["label1", "label2"]
)

[metric_name] = Histogram(
    "[metric_name]",
    "[Description]",
    ["label1"]
)
```

#### Logging to Implement

```python
logger.info(
    "[event_name]",
    [field1]=[value1],
    [field2]=[value2],
    user_id=user_id
)

logger.error(
    "[error_event_name]",
    [field1]=[value1],
    error=str(e)
)
```

---

### Phase N+4: Testing & Validation ([time estimate])

#### Run Full Test Suite

```bash
# All tests
pytest tests/ -v --cov=backend --cov-report=term-missing

# Expected output:
# Total: [N] passed, 0 failed
# Coverage: 80%+ for backend/services/[feature].py
# Coverage: 80%+ for backend/api/routes/[feature].py
```

#### Verify Coverage

```bash
pytest tests/ --cov=backend --cov-report=html
# Open htmlcov/index.html
```

#### Manual Testing

```bash
# Start development server
uvicorn backend.main:app --reload

# [List manual test scenarios]
curl -X [METHOD] http://localhost:8000/api/v1/[endpoint] \
  -H "Authorization: Bearer <token>"

# Expected response: [describe expected response]
```

---

### Phase N+5: Code Review & Quality ([time estimate])

#### Self-Review Checklist

**Code Quality**:
- [ ] All functions have type hints
- [ ] All public methods have docstrings
- [ ] No TODO comments
- [ ] No placeholder implementations
- [ ] Consistent naming (snake_case for Python)

**Testing**:
- [ ] 80%+ test coverage verified
- [ ] All [N] tests passing
- [ ] No skipped tests
- [ ] Edge cases covered

**Security**:
- [ ] [Security requirement 1]
- [ ] [Security requirement 2]
- [ ] [Security requirement 3]

**Observability**:
- [ ] Prometheus metrics implemented
- [ ] Structured logging implemented
- [ ] All operations logged

#### Run Linting

```bash
ruff check backend/
black --check backend/
mypy backend/
```

**Fix all issues before proceeding.**

---

## Success Criteria

You are DONE when ALL of the following are true:

**Functional**:
- ✅ [N] API endpoints implemented and working
- ✅ [ServiceName] with [N] methods implemented
- ✅ [Feature 1] working
- ✅ [Feature 2] working
- ✅ [Feature N] working

**Testing**:
- ✅ [N] tests passing
- ✅ 80%+ test coverage verified
- ✅ No skipped tests
- ✅ Edge cases covered

**Security**:
- ✅ [Security requirement 1]
- ✅ [Security requirement 2]
- ✅ [Security requirement N]

**Quality**:
- ✅ Type hints on all functions
- ✅ Docstrings on all public methods
- ✅ No TODO comments
- ✅ Linting passes (ruff, black, mypy)
- ✅ Structured logging implemented
- ✅ Prometheus metrics implemented

**Documentation**:
- ✅ API endpoints documented (OpenAPI auto-generated)
- ✅ Service methods documented (docstrings)

---

## Common Pitfalls to Avoid

1. **Don't skip TDD**: Write tests FIRST, then implementation
2. **Don't [specific pitfall]**: [Why this is important]
3. **Don't [specific pitfall]**: [Why this is important]
4. **Don't [specific pitfall]**: [Why this is important]

---

## Time Breakdown

| Phase | Description | Time |
|-------|-------------|------|
| 1 | Dependencies | [X]h |
| 2 | TDD - Write Tests FIRST | [X]h |
| 3 | Implement [Component 1] | [X]h |
| 4 | Implement [Component 2] | [X]h |
| 5 | Implement [Component N] | [X]h |
| N | Pydantic Models | [X]h |
| N+1 | API Endpoints | [X]h |
| N+2 | Security Implementation | [X]h |
| N+3 | Observability | [X]h |
| N+4 | Testing & Validation | [X]h |
| N+5 | Code Review & Quality | [X]h |
| **Total** | | **[X]h** |

---

## References

- **Design Document**: `docs/design/DD-XX-[Feature-Name].md` (complete specification)
- **Database Schema**: `docs/db_datamodel.md` (lines [X]-[Y])
- **Related Features**: `docs/design/DD-YY-[Feature].md`, `docs/design/DD-ZZ-[Feature].md`
- **TDD Methodology**: `CLAUDE.md` + `docs/prompts/QUICK-START.md`

---

**Remember**: Quality over speed. A well-tested, properly implemented feature is worth more than a rushed, broken one.

Good luck! 🚀
