# DD-F005 Code Review Prompt: DEV05 - Audit ${module} Security

## Role & Context
**Elite Code Review Agent** reviewing **Audit ${module} Security** for PodForger DD-F005.

## Required Reading
1. \`docs/design/DD-F005-Admin-AI-DEV-Guidelines.md\` - Quality standards
2. \`docs/design/DD-F005-Admin-Phase*-Step*.md\` - Feature specifications
3. \`CLAUDE.md\` - TDD requirements

## Review Checklist

### 1. Implementation Completeness (30 min)
- [ ] All 5 endpoints implemented
- [ ] All Pydantic schemas created
- [ ] All React-Admin components created
- [ ] No TODO comments in implementation
- [ ] No placeholder functions

### 2. Test Coverage (30 min)
```bash
pytest tests/unit/api/admin/ -v --cov --cov-report=term-missing
# Expected: 45 tests passing, 80%+ coverage
```
- [ ] All tests passing
- [ ] Coverage >= 80%
- [ ] Edge cases tested
- [ ] Error scenarios tested
- [ ] Authorization tests present

### 3. Security (20 min)
- [ ] All endpoints use \`require_admin\` dependency
- [ ] Input validation with Pydantic
- [ ] No SQL injection (SQLAlchemy ORM only)
- [ ] No sensitive data in logs
- [ ] Audit logging for all operations

### 4. Code Quality (20 min)
```bash
ruff check backend/
black --check backend/
mypy backend/
```
- [ ] Linting passes
- [ ] Type hints on all functions
- [ ] Docstrings on public methods
- [ ] Consistent naming conventions

### 5. Observability (15 min)
- [ ] Structured logging with structlog
- [ ] Prometheus metrics implemented
- [ ] All operations logged
- [ ] Error logs include context

### 6. Functional Testing (30 min)
```bash
# Start dev server
uvicorn backend.main:app --reload

# Test all endpoints manually
# Verify CRUD operations work
# Check frontend renders correctly
```

## Success Criteria
- ✅ All endpoints working
- ✅ Tests passing (80%+ coverage)
- ✅ Security requirements met
- ✅ Code quality standards met
- ✅ Observability implemented

## Report Generation
Create report: \`docs/reports/DD-F005-Admin-DEV05-Code-Review-Report.md\`

Use template from \`docs/reports/template/Code-Review-Report-Template.md\`
