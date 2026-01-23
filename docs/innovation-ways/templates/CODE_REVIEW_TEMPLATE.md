# Code Review Report Template

**PR**: #XXX
**Title**: [PR Title]
**Author**: [Author Name]
**Reviewer**: [Reviewer Name]
**Date**: YYYY-MM-DD

---

## Summary

[Brief description of what this PR does and the reviewer's overall assessment]

**Verdict**: ✅ Approved | ⚠️ Request Changes | ❌ Blocked

---

## Review Checklist

### Automated Checks

| Check | Status | Notes |
|-------|--------|-------|
| CI Pipeline | ✅ / ❌ | |
| Unit Tests | ✅ / ❌ | |
| Integration Tests | ✅ / ❌ | |
| Coverage Threshold | ✅ / ❌ | Current: X% |
| Linting | ✅ / ❌ | |
| Type Checking | ✅ / ❌ | |
| Security Scan | ✅ / ❌ | |

### Code Quality

| Aspect | Rating | Notes |
|--------|--------|-------|
| Readability | ⭐⭐⭐⭐⭐ | |
| Complexity | ⭐⭐⭐⭐⭐ | |
| Maintainability | ⭐⭐⭐⭐⭐ | |
| Test Coverage | ⭐⭐⭐⭐⭐ | |
| Documentation | ⭐⭐⭐⭐⭐ | |

### Architecture & Design

- [ ] Follows established patterns
- [ ] Appropriate abstraction level
- [ ] No circular dependencies
- [ ] Changes in correct layer
- [ ] No tight coupling

### Security

- [ ] Input validation present
- [ ] No hardcoded secrets
- [ ] SQL injection prevented
- [ ] XSS prevented
- [ ] Auth/authorization checked
- [ ] Sensitive data handled properly

### Testing

- [ ] Happy path covered
- [ ] Error cases covered
- [ ] Edge cases covered
- [ ] Tests are readable
- [ ] Mocking appropriate

### Documentation

- [ ] Public APIs documented
- [ ] Complex logic explained
- [ ] README updated (if needed)
- [ ] API docs updated (if endpoints changed)
- [ ] db_datamodel.md updated (if DB changed)

---

## Issues Found

### 🚨 Critical (Must Fix)

| File:Line | Issue | Suggested Fix |
|-----------|-------|---------------|
| `path/file.py:123` | [Issue description] | [How to fix] |

### ⚠️ High Priority (Should Fix)

| File:Line | Issue | Suggested Fix |
|-----------|-------|---------------|
| `path/file.py:45` | [Issue description] | [How to fix] |

### 📝 Medium Priority (Request Changes)

| File:Line | Issue | Suggested Fix |
|-----------|-------|---------------|
| `path/file.ts:78` | [Issue description] | [How to fix] |

### 💡 Low Priority (Suggestions)

| File:Line | Suggestion |
|-----------|------------|
| `path/file.py:90` | [Optional improvement] |

---

## Positive Observations

What the author did well:

- [Good practice or pattern observed]
- [Particularly clean implementation]
- [Good test coverage in specific area]

---

## Questions for Author

1. [Question about design decision]
2. [Clarification needed on implementation]

---

## Follow-up Items

Items that can be addressed in a future PR:

- [ ] [Follow-up task 1]
- [ ] [Follow-up task 2]

---

## Detailed Comments

### `path/to/file.py`

**Line 45-50**:
```python
# Current code
def process_data(data):
    result = []
    for item in data:
        result.append(transform(item))
    return result
```

**Suggestion**:
```python
# Suggested improvement
def process_data(data):
    return [transform(item) for item in data]
```

**Reason**: List comprehension is more Pythonic and slightly more performant.

---

### `path/to/component.tsx`

**Line 23**:
```typescript
const data = props.data as unknown as DataType;
```

**Issue**: Unsafe type casting bypasses TypeScript's type checking.

**Suggested Fix**: Use proper type guards or fix the upstream type definition.

---

## Review Time Spent

| Activity | Time |
|----------|------|
| Initial read-through | X min |
| Detailed code review | X min |
| Testing locally | X min |
| Writing feedback | X min |
| **Total** | **X min** |

---

## Re-Review Notes

*(To be filled after author addresses feedback)*

### Changes Verified

- [ ] Critical issues resolved
- [ ] High priority issues resolved
- [ ] Tests still passing
- [ ] New issues not introduced

### Updated Verdict

**Final Verdict**: ✅ Approved | ⚠️ Still needs work

---

**Document End**
