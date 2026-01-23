---
name: feature-code-review
description: Review code for bugs, security issues, and quality problems using confidence-based filtering. Use when asked to review code changes, find bugs in implementation, check for security vulnerabilities, or validate code quality (e.g., "review this PR", "find bugs in X", "check this code for issues", "validate implementation quality").
---

# Feature Code Review

Review code systematically for bugs, security issues, and quality problems with confidence-based reporting.

## Review Process

### 1. Structural Review
- File organization
- Naming conventions
- Import structure
- Code organization

### 2. Logic Review
- Algorithm correctness
- Edge case handling
- Error handling
- State management

### 3. Security Review
- Input validation
- Authentication/authorization
- Data exposure
- Injection vulnerabilities

### 4. Quality Review
- Code clarity
- DRY compliance
- SOLID principles
- Test coverage

## Confidence-Based Filtering

Only report issues with HIGH confidence:

| Confidence | Report? | Criteria |
|------------|---------|----------|
| HIGH (90%+) | YES | Clear violation, demonstrable issue |
| MEDIUM (70-89%) | MAYBE | Likely issue, context-dependent |
| LOW (<70%) | NO | Uncertain, style preference |

**HIGH Confidence Examples:**
- SQL injection with unescaped user input
- Missing null check before dereference
- Hardcoded credentials
- Infinite loop condition

**MEDIUM Confidence (include with caveat):**
- Potential race condition
- Possible performance issue
- Unclear edge case handling

**LOW Confidence (omit or mention as suggestion):**
- Style preferences
- Alternative approaches
- Minor optimizations

## Issue Classification

### Severity Levels

```markdown
🚨 CRITICAL (Must Fix)
- Security vulnerabilities
- Data corruption risks
- System crashes
- Breaking changes

⚠️ HIGH (Should Fix)
- Logic errors
- Missing validation
- Poor error handling
- Performance problems

📝 MEDIUM (Consider)
- Code clarity issues
- Minor edge cases
- Suboptimal patterns

💡 LOW (Suggestion)
- Style improvements
- Alternative approaches
- Future considerations
```

## Review Output Format

```markdown
## Code Review: [File/PR Name]

### Summary
[1-2 sentence overall assessment]

**Verdict**: ✅ Approve | ⚠️ Request Changes | ❌ Block

### Critical Issues
| Location | Issue | Fix |
|----------|-------|-----|
| `file.py:45` | SQL injection via f-string | Use parameterized query |

### High Priority Issues
| Location | Issue | Fix |
|----------|-------|-----|
| `file.py:78` | Missing null check | Add `if user is None` guard |

### Medium Priority
- `file.py:92`: Consider extracting to helper function
- `file.py:105`: Add logging for debugging

### Positive Observations
- Good error handling in `process_data()`
- Clean separation of concerns
- Comprehensive validation

### Questions
- Line 67: Why is this timeout 30s instead of default?
```

## Security Checklist

For every review, check:

- [ ] Input validation on all user data
- [ ] Parameterized queries (no string formatting)
- [ ] No hardcoded secrets
- [ ] Proper authentication checks
- [ ] Authorization for sensitive operations
- [ ] Sensitive data not logged
- [ ] Safe file operations (no path traversal)
- [ ] CSRF protection on state-changing endpoints

## Common Bug Patterns

| Pattern | Detection | Example |
|---------|-----------|---------|
| Null dereference | Access before check | `user.name` without null check |
| Off-by-one | Loop boundaries | `range(len(arr))` vs `range(len(arr)-1)` |
| Resource leak | Open without close | File/connection not closed |
| Race condition | Shared state mutation | Check-then-act without lock |
| Type coercion | Implicit conversion | `"5" + 5` behavior |

## Output Requirements

1. **Prioritized issues**: Critical first, then high, medium, low
2. **Specific locations**: Exact file and line numbers
3. **Actionable fixes**: How to resolve, not just what's wrong
4. **Confidence indication**: Only report high-confidence issues

## Anti-Patterns

- **Don't nitpick**: Focus on real issues, not style preferences
- **Don't guess**: Only report issues you're confident about
- **Don't block unnecessarily**: Distinguish critical from nice-to-have
- **Don't ignore positives**: Acknowledge good code too
