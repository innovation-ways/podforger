---
name: security-vulnerability-assessment
description: Identify security vulnerabilities and ensure compliance with security standards. Use when asked to assess security, find vulnerabilities, review security posture, or implement security controls (e.g., "audit security of X", "find vulnerabilities", "is this secure?", "implement security for Y").
---

# Security Vulnerability Assessment

Systematically identify security vulnerabilities and ensure compliance with security best practices.

## Vulnerability Assessment Framework

### OWASP Top 10 Checklist

| # | Vulnerability | Check |
|---|---------------|-------|
| A01 | Broken Access Control | Authorization on every endpoint |
| A02 | Cryptographic Failures | Encryption at rest/transit |
| A03 | Injection | Input validation, parameterized queries |
| A04 | Insecure Design | Threat modeling, secure patterns |
| A05 | Security Misconfiguration | Hardened configs, no defaults |
| A06 | Vulnerable Components | Dependency scanning |
| A07 | Auth Failures | Strong auth, session management |
| A08 | Data Integrity Failures | Signed updates, CI/CD security |
| A09 | Logging Failures | Security event logging |
| A10 | SSRF | URL validation, allowlists |

## Vulnerability Patterns

### Injection Vulnerabilities

```python
# SQL Injection
# VULNERABLE
query = f"SELECT * FROM users WHERE id = {user_input}"

# SECURE
query = text("SELECT * FROM users WHERE id = :id")
result = session.execute(query, {"id": user_input})

# Command Injection
# VULNERABLE
os.system(f"convert {user_filename}")

# SECURE
subprocess.run(["convert", user_filename], check=True, shell=False)

# XSS (Cross-Site Scripting)
# VULNERABLE (in template)
<div>${user_input}</div>

# SECURE (auto-escaped)
<div>{user_input}</div>  # React auto-escapes
```

### Authentication Vulnerabilities

```python
# Timing Attack
# VULNERABLE
if password == stored_password:
    return True

# SECURE (constant-time comparison)
import hmac
if hmac.compare_digest(password.encode(), stored_password.encode()):
    return True

# Brute Force
# VULNERABLE (no rate limiting)
@app.post("/login")
async def login(credentials: LoginRequest):
    ...

# SECURE (rate limited)
@app.post("/login")
@limiter.limit("5/minute")
async def login(credentials: LoginRequest):
    ...
```

### Authorization Vulnerabilities

```python
# IDOR (Insecure Direct Object Reference)
# VULNERABLE
@app.get("/documents/{doc_id}")
async def get_document(doc_id: int):
    return await db.get_document(doc_id)

# SECURE
@app.get("/documents/{doc_id}")
async def get_document(doc_id: int, user: User = Depends(get_current_user)):
    doc = await db.get_document(doc_id)
    if doc.owner_id != user.id:
        raise HTTPException(403, "Access denied")
    return doc
```

## Security Audit Checklist

### Authentication
- [ ] Passwords hashed with bcrypt/argon2 (cost ≥ 12)
- [ ] No password in logs or error messages
- [ ] Account lockout after failed attempts
- [ ] Session tokens are cryptographically random
- [ ] Session expires after inactivity
- [ ] Secure cookie flags (HttpOnly, Secure, SameSite)

### Authorization
- [ ] Every endpoint checks permissions
- [ ] Role-based access control implemented
- [ ] Resource ownership verified
- [ ] Privilege escalation prevented
- [ ] Admin functions require re-authentication

### Data Protection
- [ ] TLS 1.2+ enforced
- [ ] Sensitive data encrypted at rest
- [ ] PII properly classified and handled
- [ ] Data retention policy implemented
- [ ] Secure deletion of sensitive data

### Input Validation
- [ ] All user input validated
- [ ] Parameterized queries used
- [ ] File upload restrictions
- [ ] Maximum length enforced
- [ ] Content-Type validation

### Configuration
- [ ] Debug mode disabled in production
- [ ] Default credentials changed
- [ ] Unnecessary features disabled
- [ ] Security headers configured
- [ ] CORS properly restricted

## Threat Modeling

### STRIDE Framework

| Threat | Description | Mitigation |
|--------|-------------|------------|
| **S**poofing | Pretending to be someone else | Strong authentication |
| **T**ampering | Modifying data/code | Integrity checks, signing |
| **R**epudiation | Denying actions | Logging, audit trails |
| **I**nformation Disclosure | Exposing data | Encryption, access control |
| **D**enial of Service | Making service unavailable | Rate limiting, scaling |
| **E**levation of Privilege | Gaining unauthorized access | Least privilege, validation |

## Security Headers

```python
# Required headers
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "X-XSS-Protection": "1; mode=block",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "Content-Security-Policy": "default-src 'self'",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "geolocation=(), microphone=()",
}
```

## Assessment Output Format

```markdown
## Security Assessment: [Application Name]

### Executive Summary
Overall Risk: HIGH | MEDIUM | LOW

### Critical Findings
| ID | Vulnerability | Location | Risk | Remediation |
|----|---------------|----------|------|-------------|
| V-001 | SQL Injection | api/users.py:45 | Critical | Use parameterized queries |

### High Findings
| ID | Vulnerability | Location | Risk | Remediation |
|----|---------------|----------|------|-------------|

### Recommendations
1. Implement rate limiting on authentication endpoints
2. Add security headers to all responses
3. Enable dependency vulnerability scanning

### Compliance Status
- [ ] OWASP Top 10 addressed
- [ ] Authentication secure
- [ ] Data encryption implemented
```

## Anti-Patterns

- **Don't assume input is safe**: Validate everything
- **Don't roll your own crypto**: Use established libraries
- **Don't store secrets in code**: Use environment/secrets manager
- **Don't trust client-side validation**: Validate server-side
