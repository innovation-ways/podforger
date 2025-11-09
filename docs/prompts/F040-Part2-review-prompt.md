# Code Review Prompt: F040-Part2 - Content Moderation API Endpoints

**Feature ID**: F040-Part2
**Design**: `docs/design/F040-Part2-Content-Moderation-API.md`
**Review Target**: 85%+ coverage | Zero CRITICAL/HIGH issues

---

## Review Process (6 Stages)

### Stage 1: Test Coverage ⚠️ CRITICAL

```bash
pytest --cov=app.api.v1.moderation --cov=app.services.episode_generation_service --cov-report=html
```

**Requirements**:
- [ ] Overall coverage ≥ 85%
- [ ] All 6 endpoints tested
- [ ] Workflow integration tested
- [ ] Error handling tested

---

### Stage 2: Test Execution ⚠️ CRITICAL

```bash
pytest tests/integration/test_moderation_api.py -v
pytest tests/integration/test_episode_moderation_workflow.py -v
```

**Requirements**:
- [ ] All 30+ tests pass (100%)
- [ ] No flaky tests

---

### Stage 3: Code Quality

```bash
ruff check app/api/v1/moderation.py
mypy app/api/v1/moderation.py --strict
bandit -r app/api/v1/moderation.py
```

**Requirements**:
- [ ] No linting errors
- [ ] No type errors
- [ ] No security issues

---

### Stage 4: API Contract Review

**Verify**:
- [ ] All 6 endpoints match design spec
- [ ] Request schemas validate correctly (Pydantic)
- [ ] Response schemas match spec
- [ ] Error responses use correct HTTP status codes
- [ ] OpenAPI spec auto-generated (/docs endpoint)

---

### Stage 5: Business Logic Review

**Verify**:
- [ ] Submit endpoint validates ownership (403 if not owner/admin)
- [ ] List endpoint admin-only (403 if not admin)
- [ ] Approve endpoint logs to audit_log
- [ ] Reject endpoint sends user notification
- [ ] Settings endpoint requires owner/admin
- [ ] Episode generation stops if moderation rejects

---

### Stage 6: Documentation Review

**Verify**:
- [ ] docs/api-design.md updated with all 6 endpoints
- [ ] Implementation report created

---

## Output: Code Review Report

Create: `docs/reviews/F040-Part2-code-review-report.md`

**Sections**:
1. Summary
2. Stage Results (PASS/FAIL per stage)
3. Critical Issues
4. High Issues
5. Medium/Low Issues
6. Approval Decision (APPROVED/CHANGES REQUIRED/REJECTED)

**Approval Criteria**:
- APPROVED: Zero CRITICAL/HIGH, coverage ≥ 85%, all tests pass
- CHANGES REQUIRED: 1-3 HIGH issues
- REJECTED: Any CRITICAL issues, coverage < 80%

---

**BEGIN REVIEW!**
