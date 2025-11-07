# DD-F005 Admin Code Review Report: DEV[XX] - [Module Name]

**Developer**: DEV[XX]
**Module**: [Module Name]
**Reviewer**: [AI Agent Name]
**Date**: [YYYY-MM-DD]
**Status**: [PASS/FAIL/NEEDS_REVISION]

---

## Executive Summary

**Overall Assessment**: [Brief 2-3 sentence summary]

**Key Findings**:
- [Major finding 1]
- [Major finding 2]
- [Major finding 3]

**Recommendation**: [APPROVE/REQUEST_CHANGES/REJECT]

---

## Test Results

### Coverage Report
```
Total Tests: XX
Passing: XX
Failing: XX
Coverage: XX%
```

### Test Execution
```bash
pytest tests/unit/api/admin/ -v --cov
# [Paste actual output]
```

**Analysis**: [Commentary on test quality and coverage]

---

## Security Review

| Requirement | Status | Notes |
|-------------|--------|-------|
| require_admin dependency | ✅/❌ | [Notes] |
| Input validation | ✅/❌ | [Notes] |
| SQL injection prevention | ✅/❌ | [Notes] |
| No sensitive data in logs | ✅/❌ | [Notes] |
| Audit logging complete | ✅/❌ | [Notes] |

**Issues Found**: [List any security issues]

---

## Code Quality Review

### Linting Results
```bash
ruff check backend/
# [Output]

black --check backend/
# [Output]

mypy backend/
# [Output]
```

### Quality Metrics
- Type hints coverage: XX%
- Docstring coverage: XX%
- Code complexity: [Low/Medium/High]

**Issues Found**: [List quality issues]

---

## Functionality Review

### Endpoints Tested
1. [Endpoint 1] - ✅/❌ - [Notes]
2. [Endpoint 2] - ✅/❌ - [Notes]
...

### Frontend Components Tested
1. [Component 1] - ✅/❌ - [Notes]
2. [Component 2] - ✅/❌ - [Notes]
...

**Issues Found**: [List functional issues]

---

## Observability Review

### Logging
- Structured logging: ✅/❌
- All operations logged: ✅/❌
- Error context included: ✅/❌

### Metrics
- Prometheus metrics: ✅/❌
- Relevant metrics tracked: ✅/❌

**Issues Found**: [List observability issues]

---

## Issues Summary

### Critical Issues (Must Fix)
1. [Issue 1 - Description]
   - **Location**: [File:Line]
   - **Impact**: [Description]
   - **Fix**: [Recommendation]

### Important Issues (Should Fix)
1. [Issue 1 - Description]
   - **Location**: [File:Line]
   - **Impact**: [Description]
   - **Fix**: [Recommendation]

### Minor Issues (Nice to Have)
1. [Issue 1 - Description]
   - **Fix**: [Recommendation]

---

## Recommendations

1. [Recommendation 1]
2. [Recommendation 2]
3. [Recommendation 3]

---

## Final Verdict

**Status**: [PASS/NEEDS_REVISION/FAIL]

**Justification**: [Explanation of verdict]

**Next Steps**:
- [Step 1]
- [Step 2]

---

**Reviewer Signature**: [AI Agent]
**Date**: [YYYY-MM-DD]
