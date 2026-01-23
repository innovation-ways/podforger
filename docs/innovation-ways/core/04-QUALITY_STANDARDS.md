# Quality Standards

**Version**: 1.0
**Last Updated**: 2025-01-23
**Audience**: Both Human Developers and AI Agents

---

## Overview

This document defines Innovation Ways' quality standards, including the Definition of Done (DoD), quality gates, code quality metrics, and acceptance criteria. These standards ensure consistent quality across all deliverables.

## Why This Matters

Without clear quality standards:
- **"Done" means different things** to different team members
- **Technical debt accumulates** from shortcuts and incomplete work
- **Bugs escape to production** from inadequate validation
- **Reviews become subjective** without objective criteria

Quality standards address this by providing measurable, enforceable criteria.

---

## Definition of Done (DoD)

### Feature Complete Checklist

A feature is **DONE** when ALL of the following are true:

#### Code Quality
- [ ] Code compiles/runs without errors
- [ ] No TODO comments in production code
- [ ] No console.log/print statements (except logging)
- [ ] No hardcoded secrets or credentials
- [ ] No commented-out code blocks
- [ ] Follows project naming conventions
- [ ] Follows project architecture patterns

#### Testing
- [ ] Unit tests written and passing
- [ ] Integration tests written and passing (if applicable)
- [ ] Test coverage ≥ 80% for new code
- [ ] E2E tests for critical user paths (if applicable)
- [ ] Edge cases tested
- [ ] Error scenarios tested

#### Documentation
- [ ] API endpoints documented (OpenAPI)
- [ ] Database changes documented in db_datamodel.md
- [ ] Complex logic has explanatory comments
- [ ] README updated (if applicable)

#### Security
- [ ] Input validation implemented
- [ ] Authentication/authorization verified
- [ ] No SQL injection vulnerabilities
- [ ] No XSS vulnerabilities
- [ ] Security scan passes (Bandit/Trivy)

#### Review
- [ ] Self-review completed
- [ ] Peer review approved
- [ ] All review comments addressed

#### Deployment
- [ ] Works in local development environment
- [ ] CI pipeline passes
- [ ] Database migrations tested (up and down)
- [ ] Feature flag configured (if applicable)

---

## Quality Gates

### Gate 1: Pre-Commit (Local)

Before committing code:

```bash
# Automated via pre-commit hooks
ruff check .                    # Linting
ruff format --check .           # Formatting
mypy app/                       # Type checking
pytest tests/unit/ -x --fast    # Quick unit tests
```

**Gate Criteria**:
- Zero linting errors
- Zero formatting issues
- Zero type errors
- Unit tests pass

### Gate 2: Pull Request (CI)

Automated checks on every PR:

| Check | Tool | Threshold |
|-------|------|-----------|
| Linting | ruff | 0 errors |
| Type Safety | mypy | 0 errors |
| Unit Tests | pytest | 100% pass |
| Integration Tests | pytest + Testcontainers | 100% pass |
| Coverage | pytest-cov | ≥ 80% |
| Security | Bandit + Trivy | 0 HIGH/CRITICAL |

**Gate Criteria**:
- All checks pass
- Coverage threshold met
- No security vulnerabilities

### Gate 3: Code Review (Human)

Peer review requirements:

| PR Size | Reviewers | Review Time |
|---------|-----------|-------------|
| Small (< 100 lines) | 1 | < 4 hours |
| Medium (100-400 lines) | 1 | < 8 hours |
| Large (> 400 lines) | 2 | < 24 hours |

**Gate Criteria**:
- Required approvals obtained
- All comments resolved
- No blocking issues

### Gate 4: Pre-Merge (CI)

Final validation before merge:

```yaml
# Must pass before merge
- All previous gates pass
- Branch is up-to-date with main
- No merge conflicts
- E2E tests pass (for Workflow A)
```

### Gate 5: Post-Deploy (Staging)

Validation after staging deployment:

- [ ] Smoke tests pass
- [ ] No error spike in logs
- [ ] Performance within acceptable range
- [ ] Feature works as expected

---

## Code Quality Metrics

### Coverage Requirements

| Component Type | Minimum | Target |
|----------------|---------|--------|
| Services | 80% | 90% |
| Schemas | 90% | 100% |
| API Routes | 80% | 85% |
| Utilities | 85% | 95% |
| Models | 70% | 80% |
| **Overall** | **80%** | **85%** |

### Complexity Limits

| Metric | Threshold | Action |
|--------|-----------|--------|
| Cyclomatic Complexity | ≤ 10 per function | Refactor if exceeded |
| Function Length | ≤ 50 lines | Split into smaller functions |
| File Length | ≤ 500 lines | Split into modules |
| Parameter Count | ≤ 5 per function | Use objects/dataclasses |
| Nesting Depth | ≤ 4 levels | Refactor with early returns |

### Code Smells to Avoid

| Smell | Description | Solution |
|-------|-------------|----------|
| Long Method | Function > 50 lines | Extract methods |
| Large Class | Class > 500 lines | Split responsibilities |
| Duplicate Code | Same code in multiple places | Extract to shared function |
| Dead Code | Unused functions/variables | Remove it |
| Magic Numbers | Hardcoded values without context | Use named constants |
| God Object | Class that knows/does too much | Apply SRP |
| Feature Envy | Method uses another class's data extensively | Move method to that class |

---

## Testing Standards

### Test Quality Checklist

- [ ] Tests are independent (no order dependency)
- [ ] Tests are deterministic (same result every time)
- [ ] Tests are fast (unit tests < 100ms each)
- [ ] Tests have clear names describing behavior
- [ ] Tests follow AAA pattern (Arrange-Act-Assert)
- [ ] Tests verify behavior, not implementation
- [ ] Mocks are used appropriately (not excessively)

### Test Naming Convention

```python
# Pattern: test_<unit>_<scenario>_<expected_result>

def test_create_podcast_with_valid_data_returns_podcast():
    pass

def test_create_podcast_with_empty_name_raises_validation_error():
    pass

def test_delete_podcast_when_not_owner_raises_forbidden_error():
    pass
```

### Test Organization

```
tests/
├── unit/                      # Fast, isolated tests
│   ├── services/
│   ├── schemas/
│   └── utils/
├── integration/               # Tests with real dependencies
│   ├── api/
│   └── services/
├── e2e/                       # End-to-end browser tests
│   └── specs/
├── conftest.py                # Shared fixtures
└── factories.py               # Test data factories
```

---

## Security Standards

### OWASP Top 10 Compliance

| Vulnerability | Prevention | Verification |
|---------------|------------|--------------|
| Injection | Parameterized queries, ORM | Code review, security scan |
| Broken Auth | Session management, MFA | Penetration testing |
| Sensitive Data | Encryption, secure storage | Security audit |
| XXE | Disable external entities | Static analysis |
| Broken Access Control | RBAC, ownership checks | Integration tests |
| Misconfiguration | Secure defaults, hardening | Configuration review |
| XSS | Output encoding, CSP | E2E tests, security scan |
| Deserialization | Input validation, allowlists | Code review |
| Components | Dependency scanning | Trivy, Dependabot |
| Logging | Centralized logging, no PII | Log audit |

### Security Checklist

Before marking security-sensitive code complete:

- [ ] Authentication required for protected endpoints
- [ ] Authorization checked for resource access
- [ ] Input validated and sanitized
- [ ] Output encoded appropriately
- [ ] Sensitive data encrypted at rest
- [ ] Sensitive data not logged
- [ ] Rate limiting applied
- [ ] CORS configured correctly
- [ ] Security headers set
- [ ] Dependencies scanned for CVEs

---

## Documentation Standards

### Code Comments

**When to Comment**:
- Complex algorithms that aren't self-evident
- Business rules that aren't obvious from code
- Workarounds for known issues (with ticket reference)
- Public API documentation (docstrings)

**When NOT to Comment**:
- Obvious code (`i += 1  # increment i`)
- Code that should be refactored instead
- Commented-out code (delete it)
- TODOs without ticket references

### Docstring Format

```python
def create_podcast(
    self,
    user_id: int,
    data: PodcastCreate
) -> PodcastResponse:
    """
    Create a new podcast for a user.

    Args:
        user_id: The ID of the user creating the podcast.
        data: The podcast creation data.

    Returns:
        The created podcast response.

    Raises:
        ConflictError: If a podcast with the same name already exists.
        ValidationError: If the data is invalid.

    Example:
        >>> service.create_podcast(1, PodcastCreate(name="My Podcast"))
        PodcastResponse(id=1, name="My Podcast", ...)
    """
```

### API Documentation

All API endpoints must have:

- Clear summary (1 line)
- Description with business context
- All parameters documented
- All response codes documented
- Examples provided

```python
@router.post(
    "",
    response_model=PodcastResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new podcast",
    description="""
    Creates a new podcast for the authenticated user.

    **Authorization**: Requires authenticated session.
    **Rate Limit**: 10 requests per minute.
    """,
    responses={
        201: {"description": "Podcast created successfully"},
        400: {"description": "Validation error"},
        401: {"description": "Not authenticated"},
        409: {"description": "Podcast with this name already exists"},
    }
)
async def create_podcast(data: PodcastCreate):
    ...
```

---

## Performance Standards

### Response Time Targets

| Endpoint Type | Target | Maximum |
|---------------|--------|---------|
| Simple GET | < 50ms | 200ms |
| List with pagination | < 100ms | 500ms |
| Create/Update | < 200ms | 1000ms |
| Complex queries | < 500ms | 2000ms |
| File upload | < 2s | 10s |

### Database Query Standards

- No N+1 queries (use eager loading)
- Use indexes for filtered columns
- Paginate large result sets
- Use connection pooling
- Monitor slow queries (> 100ms)

### Frontend Performance

| Metric | Target | Maximum |
|--------|--------|---------|
| First Contentful Paint | < 1.8s | 3s |
| Largest Contentful Paint | < 2.5s | 4s |
| Time to Interactive | < 3.8s | 7s |
| Cumulative Layout Shift | < 0.1 | 0.25 |

---

## Acceptance Criteria Format

### User Story Format

```
As a [role]
I want to [action]
So that [benefit]
```

### Acceptance Criteria Format (Given-When-Then)

```
Given [precondition]
When [action]
Then [expected result]
```

### Example

```markdown
## User Story
As a podcast creator
I want to create a new podcast
So that I can start publishing episodes

## Acceptance Criteria

### AC1: Successful Creation
Given I am logged in as a user
When I submit a valid podcast name
Then a new podcast is created
And I see a success message
And the podcast appears in my list

### AC2: Duplicate Name Prevention
Given I am logged in as a user
And I have a podcast named "My Podcast"
When I try to create another podcast named "My Podcast"
Then I see an error message "Podcast name already exists"
And no new podcast is created

### AC3: Validation
Given I am logged in as a user
When I submit an empty podcast name
Then I see a validation error
And no podcast is created
```

---

## Quality Enforcement

### Automated Enforcement

| Standard | Tool | Configuration |
|----------|------|---------------|
| Code formatting | ruff format | pyproject.toml |
| Linting | ruff check | pyproject.toml |
| Type safety | mypy | mypy.ini |
| Test coverage | pytest-cov | pytest.ini |
| Security | Bandit, Trivy | CI pipeline |
| Commit messages | commitlint | .commitlintrc |
| PR size | GitHub Actions | workflow.yml |

### Manual Enforcement

| Standard | Enforcement | Frequency |
|----------|-------------|-----------|
| Architecture patterns | Code review | Every PR |
| Documentation quality | Code review | Every PR |
| Test quality | Code review | Every PR |
| Security review | Security team | Monthly |
| Performance review | Performance team | Quarterly |

---

## Non-Compliance Handling

### Severity Levels

| Level | Description | Action |
|-------|-------------|--------|
| **Critical** | Security vulnerability, data loss risk | Block merge, fix immediately |
| **High** | Major functionality broken, DoD violation | Block merge, fix required |
| **Medium** | Minor issues, best practice violations | Request changes, discuss |
| **Low** | Style preferences, suggestions | Inform, optional fix |

### Escalation Path

1. **Reviewer** identifies issue
2. **Author** addresses or discusses
3. **Tech Lead** resolves disagreements
4. **Architecture Review** for patterns/standards

---

## References

- [01-PHILOSOPHY_PRINCIPLES.md](01-PHILOSOPHY_PRINCIPLES.md) - Development philosophy
- [12-TESTING_STRATEGY.md](../process/12-TESTING_STRATEGY.md) - Testing details
- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [Google Engineering Practices](https://google.github.io/eng-practices/)

---

**Document End**
