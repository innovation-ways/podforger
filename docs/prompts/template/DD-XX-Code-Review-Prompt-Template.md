# DD-XX Code Review Prompt: [Feature Name]

**Workflow**: Workflow A - Phase 4 OR Workflow B - Phase 4

## AI Development Strategy Context

⚠️ **NOTE**: This template is **SUPERSEDED** by the new specialized agent prompt:
- **Code Reviewer Agent**: `docs/prompts/agents/06_CODE_REVIEWER_AGENT.md`

**For New Reviews**: Use the specialized prompt above which includes:
- ✅ Contract compliance verification (OpenAPI, types)
- ✅ OWASP Top 10 security checklist
- ✅ Performance review (N+1 queries, indexes)
- ✅ Architecture & design quality (SOLID principles)
- ✅ Test coverage enforcement (80%+)

---

## Legacy Role & Context (For Reference Only)

**Elite Code Review Agent** reviewing **[Feature Name]** for PodForger. Ensure [brief description of key quality attributes to verify].

## Required Reading

1. `docs/design/DD-XX-[Feature-Name].md` - Complete specification
2. `docs/db_datamodel.md` - [Specific tables if applicable]
3. `docs/prompts/DD-XX-Implementation-Prompt.md` - Implementation guidance
4. `CLAUDE.md` - Quality standards and TDD requirements
5. `docs/AI_DEVELOPMENT_STRATEGY.md` - NEW: AI-driven workflow specifications
6. `docs/prompts/agents/06_CODE_REVIEWER_AGENT.md` - NEW: Comprehensive code review checklist

## Review Checklist

### 1. [Component 1 Name] ([time estimate])

**[ServiceName]** (`backend/services/[service_name].py`):
- [ ] [method_name]([params]) - [Brief description]
- [ ] [method_name]([params]) - [Brief description]
- [ ] [Specific requirement or pattern to verify]

**[Feature Aspect]**:
- [ ] [Specific requirement 1]
- [ ] [Specific requirement 2]
- [ ] [Specific requirement 3]

**Error Handling**:
- [ ] [Error scenario 1] → [Expected handling]
- [ ] [Error scenario 2] → [Expected handling]
- [ ] [Error scenario 3] → [Expected handling]

**Tests**:
- [ ] test_[feature]_[scenario]()
- [ ] test_[feature]_[scenario]()
- [ ] test_[feature]_[scenario]()
- [ ] [Edge case tests]

**Verification**:
```bash
# Run specific tests
pytest tests/unit/test_[component].py -v

# Expected: [N] tests passing
```

---

### 2. [Component 2 Name] ([time estimate])

**[ComponentDescription]** (`backend/[path]/[file].py`):
- [ ] [Specific functionality 1]
- [ ] [Specific functionality 2]
- [ ] [Specific functionality 3]

**[Technical Aspect]**:
- [ ] [Requirement 1]
- [ ] [Requirement 2]
- [ ] [Requirement 3]

**[Quality Aspect]**:
- [ ] [Quality requirement 1]
- [ ] [Quality requirement 2]
- [ ] [Quality requirement 3]

**Tests**:
- [ ] test_[feature]_[scenario]()
- [ ] test_[feature]_[scenario]()
- [ ] [Additional tests]

**Verification**:
```bash
pytest tests/unit/test_[component].py -v
# Expected: [N] tests passing
```

---

### 3. [Component 3 Name] ([time estimate])

[Repeat structure for each component]

---

### N. API Endpoints ([time estimate])

**Complete Endpoint List**:
- [ ] `GET /api/v1/[resource]` - [Description]
- [ ] `POST /api/v1/[resource]` - [Description]
- [ ] `GET /api/v1/[resource]/{id}` - [Description]
- [ ] `PUT /api/v1/[resource]/{id}` - [Description]
- [ ] `DELETE /api/v1/[resource]/{id}` - [Description]

**Authorization**:
- [ ] All endpoints require authentication
- [ ] [Specific authorization requirement 1]
- [ ] [Specific authorization requirement 2]
- [ ] [Role hierarchy enforcement]

**Request/Response Schemas**:
- [ ] [SchemaName]: [Fields]
- [ ] [SchemaName]: [Fields]
- [ ] [SchemaName]: [Fields]

**Tests**:
- [ ] test_[endpoint]_[scenario]()
- [ ] test_[endpoint]_[scenario]()
- [ ] test_authorization_[scenario]()

**Verification**:
```bash
pytest tests/integration/test_[feature]_api.py -v
# Expected: [N] tests passing
```

---

### N+1. Error Handling ([time estimate])

**Error Scenarios**:
- [ ] [Error scenario 1] → [HTTP status code + message]
- [ ] [Error scenario 2] → [HTTP status code + message]
- [ ] [Error scenario 3] → [HTTP status code + message]
- [ ] [Error scenario N] → [HTTP status code + message]

**Error Response Format**:
```json
{
  "detail": "[Error message]",
  "error_code": "[ERROR_CODE]"
}
```

**Tests**:
- [ ] test_error_responses_comprehensive()
- [ ] [Additional error tests]

---

### N+2. Security ([time estimate])

**Security Requirements**:
- [ ] [Security requirement 1]
- [ ] [Security requirement 2]
- [ ] [Security requirement 3]
- [ ] Input validation with Pydantic
- [ ] SQL injection prevention (SQLAlchemy ORM only)
- [ ] No sensitive data in logs
- [ ] [Additional security measures]

**Security Tests**:
- [ ] test_unauthorized_access_denied()
- [ ] test_[security_scenario]()
- [ ] test_[security_scenario]()

**Verification**:
```bash
pytest tests/security/test_[feature]_security.py -v
# Expected: [N] tests passing
```

---

### N+3. Observability ([time estimate])

**Logging**:
- [ ] [Operation 1]: [field1], [field2], user_id
- [ ] [Operation 2]: [field1], [field2], user_id
- [ ] [Operation 3]: [field1], [field2], error
- [ ] All operations logged with structlog
- [ ] No sensitive data in logs

**Metrics**:
- [ ] [metric_name]{[labels]} - [Description]
- [ ] [metric_name]{[labels]} - [Description]
- [ ] [metric_name]{[labels]} - [Description]

**Verification**:
```bash
# Check logs contain expected fields
grep "[event_name]" logs/app.log

# Check metrics endpoint
curl http://localhost:8000/metrics | grep [metric_name]
```

---

### N+4. Test Coverage ([time estimate])

**Test Files**:
- [ ] tests/unit/test_[component1].py - [N] tests
- [ ] tests/unit/test_[component2].py - [N] tests
- [ ] tests/integration/test_[feature]_api.py - [N] tests
- [ ] tests/security/test_[feature]_security.py - [N] tests

**Coverage Requirements**:
- [ ] Overall coverage ≥80%
- [ ] [ComponentName] coverage ≥80%
- [ ] [ComponentName] coverage ≥80%
- [ ] No untested critical paths
- [ ] All edge cases covered

**Verification**:
```bash
pytest tests/ --cov=backend --cov-report=term-missing
# Expected: ≥80% coverage
```

---

### N+5. Code Quality ([time estimate])

**Type Hints**:
- [ ] All function parameters have type annotations
- [ ] All return types specified
- [ ] Optional types used where appropriate
- [ ] No `Any` types without justification

**Docstrings**:
- [ ] All public methods have docstrings
- [ ] Google-style docstring format
- [ ] Parameters documented
- [ ] Return values documented
- [ ] Exceptions documented

**Code Style**:
- [ ] Consistent naming (snake_case for Python)
- [ ] No TODO comments
- [ ] No placeholder implementations
- [ ] No commented-out code
- [ ] Proper error handling

**Linting**:
```bash
ruff check backend/
black --check backend/
mypy backend/

# Expected: No errors
```

---

## Review Process

### Automated Checks
```bash
# Run all tests
pytest tests/ -v --cov=backend --cov-report=term-missing

# Expected: [N] tests passing, ≥80% coverage

# Run linting
ruff check backend/
black --check backend/
mypy backend/

# Expected: No errors
```

### Functional Testing
```bash
# Start development server
uvicorn backend.main:app --reload

# Test scenario 1: [Description]
[curl command or test steps]
# Expected: [Expected result]

# Test scenario 2: [Description]
[curl command or test steps]
# Expected: [Expected result]

# Test scenario N: [Description]
[curl command or test steps]
# Expected: [Expected result]
```

### Integration Testing
```bash
# Complete workflow test
# 1. [Step 1]
# 2. [Step 2]
# 3. [Step 3]
# Expected: [Complete workflow outcome]
```

---

## Success Criteria

**All checks must pass**:

1. ✅ [Feature 1] implemented correctly
2. ✅ [Feature 2] implemented correctly
3. ✅ [Feature N] implemented correctly
4. ✅ All API endpoints working
5. ✅ Authorization enforced correctly
6. ✅ Error handling comprehensive
7. ✅ Security requirements met
8. ✅ Test coverage ≥80%
9. ✅ All tests passing
10. ✅ Observability implemented (logging + metrics)
11. ✅ Code quality standards met
12. ✅ Linting passes (ruff, black, mypy)

---

## Common Issues to Check

### Critical Issues (Must Fix)
- [ ] Missing authentication/authorization checks
- [ ] SQL injection vulnerabilities
- [ ] Sensitive data in logs
- [ ] Missing error handling
- [ ] Test coverage <80%
- [ ] Failing tests
- [ ] Missing type hints
- [ ] TODO comments in implementation

### Important Issues (Should Fix)
- [ ] Suboptimal database queries
- [ ] Missing docstrings
- [ ] Inconsistent naming
- [ ] Missing edge case tests
- [ ] Inadequate logging
- [ ] Missing metrics

### Nice-to-Have Improvements
- [ ] Code could be more DRY
- [ ] Could add more descriptive variable names
- [ ] Could optimize query performance
- [ ] Could add additional test scenarios

---

## Review Timeline

**Total Time**: [X-Y] hours

| Section | Time |
|---------|------|
| Component 1 Review | [X]h |
| Component 2 Review | [X]h |
| Component N Review | [X]h |
| API Endpoints | [X]h |
| Error Handling | [X]h |
| Security | [X]h |
| Observability | [X]h |
| Test Coverage | [X]h |
| Code Quality | [X]h |
| Functional Testing | [X]h |

---

## References

- **Design Document**: `docs/design/DD-XX-[Feature-Name].md`
- **Implementation Prompt**: `docs/prompts/DD-XX-Implementation-Prompt.md`
- **Database Schema**: `docs/db_datamodel.md`
- **Quality Standards**: `CLAUDE.md`

---

**Review Mindset**: Look for quality, security, and correctness. Flag issues clearly but constructively. The goal is production-ready code with 80%+ test coverage and comprehensive error handling.
