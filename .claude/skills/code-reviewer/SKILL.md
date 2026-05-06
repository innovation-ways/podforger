---
name: ai-code-review
description: Perform comprehensive AI-powered code analysis for security, performance, and reliability. Use when asked to review code, audit for vulnerabilities, check code quality, or analyze code changes (e.g., "review this code", "check for security issues", "analyze code quality", "audit this PR").
---

# AI-Powered Code Review

Perform systematic code analysis focusing on security vulnerabilities, performance issues, and production reliability.

## Review Framework

### Security Analysis
- Input validation and sanitization
- Authentication and authorization
- Data exposure and leakage
- Injection vulnerabilities (SQL, XSS, command)
- Cryptographic weaknesses

### Performance Analysis
- Algorithm complexity (Big O)
- Database query efficiency
- Memory usage patterns
- Caching opportunities
- Async/concurrent optimization

### Reliability Analysis
- Error handling completeness
- Edge case coverage
- Resource cleanup
- Transaction safety
- Failure recovery

## Security Checklist

### Input/Output
- [ ] All user inputs validated
- [ ] Outputs properly encoded/escaped
- [ ] File uploads restricted and scanned
- [ ] Path traversal prevented

### Authentication
- [ ] Passwords properly hashed (bcrypt/argon2)
- [ ] Tokens securely generated
- [ ] Session management secure
- [ ] MFA properly implemented

### Authorization
- [ ] Access controls at every endpoint
- [ ] IDOR vulnerabilities checked
- [ ] Privilege escalation prevented
- [ ] Resource ownership verified

### Data Protection
- [ ] Sensitive data encrypted at rest
- [ ] Secure transport (TLS) enforced
- [ ] Secrets not in code/logs
- [ ] PII properly handled

## Performance Patterns

### Red Flags
```
O(n²) or worse in loops
N+1 query patterns
Unbounded result sets
Missing indexes on filtered columns
Synchronous blocking calls
Large object serialization
```

### Optimization Opportunities
```
Batch database operations
Add caching layers
Use pagination
Lazy loading
Connection pooling
Async where possible
```

## Issue Severity Matrix

| Severity | Criteria | Action |
|----------|----------|--------|
| CRITICAL | Security vulnerability, data loss risk | Block merge |
| HIGH | Logic error, missing validation | Must fix |
| MEDIUM | Performance issue, poor pattern | Should fix |
| LOW | Style, minor improvement | Optional |

## Review Output Format

```markdown
## Code Review Summary

**Files Reviewed**: X files, Y lines
**Verdict**: ✅ Approved | ⚠️ Changes Required | ❌ Blocked

### Security Issues
| Severity | Location | Issue | Remediation |
|----------|----------|-------|-------------|
| CRITICAL | auth.py:45 | SQL injection | Use parameterized query |

### Performance Issues
| Severity | Location | Issue | Remediation |
|----------|----------|-------|-------------|
| MEDIUM | service.py:78 | N+1 query | Add selectinload |

### Code Quality
- Good: Proper error handling throughout
- Improve: Extract duplicate logic to helper

### Recommendations
1. Add input validation for email field
2. Consider caching user lookups
```

## Static Analysis Checks

### Python
- Type checking (mypy strict)
- Security scanning (bandit)
- Code style (ruff/flake8)
- Complexity (radon)

### TypeScript
- Type checking (tsc strict)
- Linting (ESLint)
- Security (npm audit)

## Output Requirements

1. **Prioritized issues**: Critical → High → Medium → Low
2. **Specific locations**: File path and line number
3. **Actionable fixes**: How to resolve, not just what's wrong
4. **Confidence level**: Only report high-confidence issues

## Anti-Patterns

- **Don't nitpick style**: Focus on substance
- **Don't report low-confidence issues**: Must be demonstrable
- **Don't ignore context**: Understand the code's purpose
- **Don't forget positives**: Acknowledge good patterns
