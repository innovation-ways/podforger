# TS-XXX: Test Strategy - Feature Name

**Version**: 1.0
**Created**: YYYY-MM-DD
**Related DD**: DD-XXX
**Author**: [Name]

---

## Overview

[Brief description of what this test strategy covers]

**Feature**: [Feature name from design document]
**Risk Level**: [Low | Medium | High]
**Workflow**: [A | B]

---

## Test Scope

### In Scope

- [ ] [Component/functionality to test]
- [ ] [Component/functionality to test]

### Out of Scope

- [ ] [What is NOT being tested and why]

### Dependencies

| Dependency | Mock/Real | Notes |
|------------|-----------|-------|
| Database | Testcontainers | Real PostgreSQL |
| External API | Mock | Mock responses |
| Auth | Mock | Test user fixtures |

---

## Test Pyramid

```
                    /\
                   /  \  E2E (10%)
                  /────\  Critical user journeys
                 /      \
                /────────\  Integration (20%)
               /          \  API + Database
              /────────────\
             /              \  Unit (70%)
            /                \  Services, schemas, utils
           ────────────────────
```

### Unit Tests

**Target Coverage**: 80%+

| Component | Test File | Priority |
|-----------|-----------|----------|
| Service | `tests/unit/services/test_{name}_service.py` | High |
| Schema | `tests/unit/schemas/test_{name}_schema.py` | High |
| Utils | `tests/unit/utils/test_{name}_utils.py` | Medium |

### Integration Tests

| Scenario | Test File | Priority |
|----------|-----------|----------|
| API endpoints | `tests/integration/api/test_{name}_api.py` | High |
| Service + DB | `tests/integration/services/test_{name}_service.py` | High |

### E2E Tests

| User Journey | Test File | Priority |
|--------------|-----------|----------|
| Happy path | `tests/e2e/specs/{name}.spec.ts` | High |
| Error handling | `tests/e2e/specs/{name}-errors.spec.ts` | Medium |

---

## Test Cases

### Unit Tests

#### Service Layer

**File**: `tests/unit/services/test_{name}_service.py`

| ID | Test Case | Priority | Status |
|----|-----------|----------|--------|
| U-001 | Create with valid data returns entity | High | TODO |
| U-002 | Create with invalid data raises ValidationError | High | TODO |
| U-003 | Create with duplicate raises ConflictError | High | TODO |
| U-004 | Get by ID returns entity | High | TODO |
| U-005 | Get by invalid ID returns None | Medium | TODO |
| U-006 | List returns paginated results | High | TODO |
| U-007 | List with filters returns filtered results | Medium | TODO |
| U-008 | Update with valid data returns updated entity | High | TODO |
| U-009 | Delete removes entity | High | TODO |
| U-010 | Delete non-existent raises NotFoundError | Medium | TODO |

```python
# Example test structure
class TestNameService:
    """Unit tests for NameService."""

    @pytest.fixture
    def service(self, mock_db):
        return NameService(db=mock_db)

    async def test_create_with_valid_data(self, service):
        """U-001: Create with valid data returns entity."""
        # Arrange
        data = NameCreate(name="test")

        # Act
        result = await service.create(data)

        # Assert
        assert result.id is not None
        assert result.name == "test"

    async def test_create_with_duplicate_raises_conflict(self, service):
        """U-003: Create with duplicate raises ConflictError."""
        # Arrange
        data = NameCreate(name="existing")
        service.db.query.return_value.first.return_value = Mock(name="existing")

        # Act & Assert
        with pytest.raises(ConflictError):
            await service.create(data)
```

#### Schema Validation

**File**: `tests/unit/schemas/test_{name}_schema.py`

| ID | Test Case | Priority | Status |
|----|-----------|----------|--------|
| U-020 | Valid data passes validation | High | TODO |
| U-021 | Missing required field raises error | High | TODO |
| U-022 | Invalid type raises error | High | TODO |
| U-023 | String too long raises error | Medium | TODO |
| U-024 | Enum value validation | Medium | TODO |

### Integration Tests

#### API Endpoints

**File**: `tests/integration/api/test_{name}_api.py`

| ID | Test Case | Priority | Status |
|----|-----------|----------|--------|
| I-001 | GET /resource returns 200 with list | High | TODO |
| I-002 | GET /resource with pagination works | Medium | TODO |
| I-003 | POST /resource creates entity | High | TODO |
| I-004 | POST /resource with invalid data returns 400 | High | TODO |
| I-005 | POST /resource without auth returns 401 | High | TODO |
| I-006 | GET /resource/{id} returns entity | High | TODO |
| I-007 | GET /resource/{id} not found returns 404 | Medium | TODO |
| I-008 | PUT /resource/{id} updates entity | High | TODO |
| I-009 | DELETE /resource/{id} removes entity | High | TODO |
| I-010 | User can only access own resources | High | TODO |

```python
# Example integration test
class TestResourceAPI:
    """Integration tests for resource API."""

    async def test_create_resource_success(
        self, client: AsyncClient, auth_headers: dict
    ):
        """I-003: POST /resource creates entity."""
        # Arrange
        payload = {"name": "Test Resource", "description": "A test"}

        # Act
        response = await client.post(
            "/api/v1/resources",
            json=payload,
            headers=auth_headers
        )

        # Assert
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test Resource"
        assert "id" in data
        assert "created_at" in data

    async def test_create_resource_unauthorized(self, client: AsyncClient):
        """I-005: POST /resource without auth returns 401."""
        # Act
        response = await client.post(
            "/api/v1/resources",
            json={"name": "Test"}
        )

        # Assert
        assert response.status_code == 401
```

### E2E Tests

**File**: `tests/e2e/specs/{name}.spec.ts`

| ID | Test Case | Priority | Status |
|----|-----------|----------|--------|
| E-001 | User can create resource via form | High | TODO |
| E-002 | User can view resource list | High | TODO |
| E-003 | User can edit existing resource | Medium | TODO |
| E-004 | User can delete resource | Medium | TODO |
| E-005 | Validation errors display correctly | Medium | TODO |
| E-006 | Loading states display | Low | TODO |

```typescript
// Example E2E test
test.describe('Resource Management', () => {
  test('E-001: User can create resource via form', async ({ page }) => {
    // Arrange
    await page.goto('/dashboard/resources');
    await page.click('[data-testid="create-resource-btn"]');

    // Act
    await page.fill('[data-testid="name-input"]', 'New Resource');
    await page.fill('[data-testid="description-input"]', 'Description');
    await page.click('[data-testid="submit-btn"]');

    // Assert
    await expect(page.locator('text=New Resource')).toBeVisible();
    await expect(page.locator('[data-testid="success-toast"]')).toBeVisible();
  });
});
```

---

## Edge Cases & Error Scenarios

### Input Validation

| Scenario | Expected Behavior | Test ID |
|----------|-------------------|---------|
| Empty required field | 400 with field error | U-021 |
| String exceeds max length | 400 with length error | U-023 |
| Invalid enum value | 400 with enum error | U-024 |
| XSS attempt in text | Sanitized/rejected | I-015 |
| SQL injection attempt | Parameterized/safe | I-016 |

### Concurrency

| Scenario | Expected Behavior | Test ID |
|----------|-------------------|---------|
| Duplicate create race | One succeeds, one 409 | I-020 |
| Update during update | Last write wins / optimistic lock | I-021 |

### Error Handling

| Scenario | Expected Behavior | Test ID |
|----------|-------------------|---------|
| Database connection lost | 500 with retry | I-025 |
| Timeout during operation | 504 with cleanup | I-026 |
| Invalid foreign key | 400 with reference error | I-027 |

---

## Test Data

### Fixtures

```python
# conftest.py fixtures needed

@pytest.fixture
def sample_resource():
    """Standard test resource."""
    return {
        "name": "Test Resource",
        "description": "A test resource"
    }

@pytest.fixture
def invalid_resource():
    """Resource with invalid data."""
    return {
        "name": "",  # Empty name should fail
        "description": "x" * 10001  # Too long
    }

@pytest.fixture
async def existing_resource(db_session, test_user):
    """Create an existing resource for tests."""
    resource = Resource(
        user_id=test_user.id,
        name="Existing Resource"
    )
    db_session.add(resource)
    await db_session.commit()
    return resource
```

### Test Users

| User | Role | Purpose |
|------|------|---------|
| test_user@example.com | User | Standard user tests |
| admin@example.com | Admin | Admin-specific tests |
| other_user@example.com | User | Authorization tests |

---

## Test Environment

### Requirements

- Python 3.12+
- Docker (for Testcontainers)
- Node.js 20+ (for E2E)
- Playwright browsers installed

### Commands

```bash
# Unit tests
make allure-unit FILTER="{name}"

# Integration tests
make allure-integration FILTER="{name}"

# E2E tests
make e2e-file FILE=tests/e2e/specs/{name}.spec.ts

# All tests
make allure-all

# View report
make allure-serve
```

---

## Coverage Requirements

| Component | Minimum | Target |
|-----------|---------|--------|
| Service | 80% | 90% |
| Schema | 90% | 100% |
| API | 80% | 85% |
| Overall | 80% | 85% |

---

## Risk Areas

### High Risk (Extra Testing)

| Area | Risk | Mitigation |
|------|------|------------|
| [Area] | [What could go wrong] | [Additional tests] |

### Medium Risk

| Area | Risk | Mitigation |
|------|------|------------|
| [Area] | [What could go wrong] | [Standard tests] |

---

## Dependencies on Other Tests

| Test Suite | Dependency Type | Notes |
|------------|-----------------|-------|
| Auth tests | Must pass first | Auth required for this feature |
| User tests | Fixtures | Uses user fixtures |

---

## Review Checklist

Before marking test strategy complete:

- [ ] All high priority tests identified
- [ ] Edge cases documented
- [ ] Error scenarios covered
- [ ] Test data defined
- [ ] Commands verified working
- [ ] Coverage targets set

---

**Document End**
