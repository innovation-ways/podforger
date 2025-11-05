# Quick Start: Using Implementation Prompts

## For AI Developers

If you're an AI developer being assigned to implement one of the design documents, follow this process:

### Step 1: Read Your Prompt File

```bash
# You'll be assigned one of these:
cat docs/prompts/DD-01-Implementation-Prompt.md  # Database Foundation
cat docs/prompts/DD-02-Implementation-Prompt.md  # Authentication
cat docs/prompts/DD-03-Implementation-Prompt.md  # Task Queue
cat docs/prompts/DD-04-Implementation-Prompt.md  # RSS Feeds
cat docs/prompts/DD-05-Implementation-Prompt.md  # Classification
cat docs/prompts/DD-06-Implementation-Prompt.md  # Episode State
```

### Step 2: Read Required Documentation (IN ORDER)

Each prompt specifies required reading. **Read them in the exact order listed**. Typical order:

1. `CLAUDE.md` - TDD methodology, quality standards
2. `docs/db_datamodel.md` - Database schema (SINGLE SOURCE OF TRUTH)
3. `docs/design/DD-XX-*.md` - Your specific design document
4. Related design documents (if applicable)

### Step 3: Follow Implementation Phases

Each prompt breaks down implementation into numbered phases:

- **Phase 1**: Dependencies/Setup (1-2 hours)
- **Phase 2**: TDD - Write Tests FIRST (4-5 hours) ← **CRITICAL**
- **Phase 3-7**: Implementation (varies by document)
- **Phase 8-9**: Testing & Observability (4-6 hours)

**IMPORTANT**: Phase 2 (TDD) is mandatory. Write ALL tests before implementation.

### Step 4: Validate Success Criteria

Before considering your task complete, check the success criteria checklist in your prompt. Every item must be ✅.

## Quick Reference by Document

| Document | Time Est. | Complexity | Key Challenge |
|----------|-----------|------------|---------------|
| DD-01 | 24-32h | Med-Large | 38 models, perfect schema match |
| DD-02 | 28h | Med-High | Security, JWT, RBAC |
| DD-03 | 30h | Med-High | Reliability, concurrency |
| DD-04 | 30h | Medium | Full content extraction (1500+ words) |
| DD-05 | 38h | Large | Multi-LLM, prompt injection security |
| DD-06 | 28h | Medium | State machine integrity |

## Common Commands

```bash
# Install dependencies
poetry install
# or
pip install -e .

# Run tests with coverage
pytest tests/ -v --cov=backend --cov-report=term-missing

# Check coverage percentage
pytest tests/ --cov=backend --cov-report=html
# Open htmlcov/index.html

# Run linting
ruff check backend/
black --check backend/

# Database migrations
alembic revision --autogenerate -m "description"
alembic upgrade head
alembic downgrade -1

# Start development environment
docker-compose up -d  # PostgreSQL
```

## TDD Workflow (MANDATORY)

1. **Write test** - Test should describe expected behavior
2. **Run test** - Should FAIL (red)
3. **Implement** - Write minimal code to pass test
4. **Run test** - Should PASS (green)
5. **Refactor** - Clean up code
6. **Repeat** - Next test

**Example**:
```python
# Step 1: Write test
def test_user_registration_with_valid_password():
    user = await user_manager.create(email="test@example.com", password="Secure123!")
    assert user.email == "test@example.com"
    assert user.hashed_password != "Secure123!"  # Should be hashed

# Step 2: Run test (FAILS - UserManager not implemented)
pytest tests/unit/test_authentication.py::test_user_registration_with_valid_password

# Step 3: Implement UserManager
class UserManager:
    async def create(self, email, password):
        # Implementation here
        pass

# Step 4: Run test (PASSES)
pytest tests/unit/test_authentication.py::test_user_registration_with_valid_password

# Step 5: Refactor if needed
# Step 6: Next test
```

## Quality Standards

### Required
- ✅ 80%+ test coverage
- ✅ All tests passing
- ✅ No TODO comments
- ✅ Type hints on all functions
- ✅ Docstrings on all public methods
- ✅ Structured logging (structlog)
- ✅ Async/await for all database operations

### Forbidden
- ❌ Partial implementations
- ❌ Skipped tests to make build pass
- ❌ Hardcoded values (use environment variables)
- ❌ Plain text passwords or secrets in code/logs
- ❌ Synchronous database operations

## Getting Help

If you're stuck:

1. **Schema Questions**: Check `docs/db_datamodel.md`
2. **Implementation Details**: Your design document has code examples
3. **Test Specifications**: Design document Section 4 has all test requirements
4. **TDD Process**: See `CLAUDE.md` for workflow
5. **Error Messages**: Read carefully - they usually point to the exact issue

## Dependency Order

If implementing multiple documents, follow this order:

```
DD-01 (Foundation)
  ↓
DD-02 (Auth) + DD-03 (Task Queue)
  ↓
DD-04 (RSS Feeds)
  ↓
DD-05 (Classification)
  ↓
DD-06 (Episode State)
  ↓
DD-07+ (Future documents)
```

## Final Checklist Before Submission

- [ ] Read all required documentation
- [ ] Followed TDD: tests written FIRST
- [ ] All tests passing
- [ ] 80%+ test coverage verified
- [ ] No TODO comments in code
- [ ] All type hints present
- [ ] Docstrings on public methods
- [ ] Structured logging implemented
- [ ] Metrics defined (Prometheus)
- [ ] Database migrations tested (up and down)
- [ ] Success criteria checklist complete
- [ ] No security vulnerabilities

## Time Management

- **Don't skip TDD**: Writing tests first actually saves time
- **Don't skip documentation reading**: It prevents costly mistakes
- **Do check success criteria frequently**: Avoid last-minute surprises
- **Do ask for clarification early**: Better than implementing wrong thing

---

**Remember**: Quality over speed. A well-tested, properly implemented feature is worth more than a rushed, broken one.

Good luck! 🚀
