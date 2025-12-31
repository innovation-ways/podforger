# PodForger Security Audit Report

**Audit Date:** 2025-12-30
**Auditor:** Claude Code (Security Auditor)
**Application Version:** Pre-Launch (~65% complete)
**Scope:** Full security audit covering authentication, API security, payments, data protection, LLM security, frontend, and infrastructure

---

## Executive Summary

The PodForger application demonstrates a **generally solid security foundation** with proper implementations of modern authentication (NextAuth.js with httpOnly cookies), secure password handling (Argon2), and Stripe webhook signature verification. However, several **CRITICAL and HIGH severity issues** require attention before production launch.

### Risk Summary

| Severity | Count | Status |
|----------|-------|--------|
| CRITICAL | 3 | Requires immediate fix |
| HIGH | 5 | Requires fix before launch |
| MEDIUM | 7 | Should be addressed |
| LOW | 4 | Nice to have |

### Key Findings

1. **CRITICAL:** Default secrets in configuration with weak validation
2. **CRITICAL:** Missing API-wide rate limiting
3. **HIGH:** Potential command injection via FFmpeg parameters
4. **HIGH:** Brevo webhook lacks signature verification
5. **MEDIUM:** Email addresses logged in plaintext

---

## 1. Authentication & Authorization

### 1.1 NextAuth.js Configuration

**File:** `/frontend/app/api/auth/[...nextauth]/route.ts`

**Strengths:**
- JWT strategy with httpOnly cookies (line 112-115)
- 30-day session expiration
- Proper session callback with fresh backend data fetch (lines 172-229)
- Google OAuth with backend sync (lines 241-279)

**Issues:**

| Severity | Issue | Location | Recommendation |
|----------|-------|----------|----------------|
| **MEDIUM** | Session callback makes backend request on every session check | Line 177-229 | Consider caching session data for short periods to reduce load |
| **LOW** | Debug mode hardcoded to false | Line 286 | Add environment-based debug toggle |

### 1.2 JWT Token Handling

**Files:**
- `/backend/app/auth/jwt_manager.py`
- `/backend/app/core/nextauth.py`

**Strengths:**
- HS256 algorithm with proper secret key usage
- Token expiration validation (lines 41-43 in jwt_manager.py)
- Proper claims verification in nextauth.py (lines 42-46)

**Issues:**

| Severity | Issue | Location | Recommendation |
|----------|-------|----------|----------------|
| **CRITICAL** | Default SECRET_KEY in config | `/backend/app/core/config.py:55` | Add production validation to reject default values |
| **CRITICAL** | Default NEXTAUTH_SECRET in config | `/backend/app/core/config.py:123` | Add production validation to reject default values |

**Code Evidence:**
```python
# /backend/app/core/config.py:55
SECRET_KEY: str = "your-secret-key-here-change-in-production"

# /backend/app/core/config.py:123
NEXTAUTH_SECRET: str = "your-nextauth-secret-change-in-production-32chars"
```

**Recommended Fix:**
```python
@field_validator("SECRET_KEY")
@classmethod
def validate_secret_key(cls, v: str | None, info: ValidationInfo) -> str:
    """Ensure SECRET_KEY is properly set in production."""
    environment = info.data.get("ENVIRONMENT", "development")
    if environment == "production":
        if not v or v == "your-secret-key-here-change-in-production":
            raise ValueError(
                "SECRET_KEY must be changed from default in production. "
                "Generate with: openssl rand -hex 32"
            )
        if len(v) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters")
    return v
```

### 1.3 Password Security

**Files:**
- `/backend/app/auth/password.py`
- `/backend/app/auth/password_validator.py`

**Strengths:**
- Argon2 as primary hash algorithm (line 20-25)
- Bcrypt fallback for backward compatibility
- Strong password requirements: 12+ chars, upper, lower, digit, special (lines 13-18)

**Status:** SECURE - No issues found

### 1.4 Password Reset Flow

**File:** `/backend/app/services/password_reset_service.py`

**Strengths:**
- Cryptographically secure tokens (32 bytes via secrets.token_urlsafe)
- Single-use enforcement (lines 119-121)
- 1-hour token expiration (line 71)
- Same error message for not found/used/expired (security through obscurity)

**Status:** SECURE - Well implemented

### 1.5 RBAC Implementation

**File:** `/backend/app/api/dependencies.py`

**Strengths:**
- Role-based access control with hierarchy (lines 241-243)
- Podcast/episode/caster/segment access checks
- Superuser bypass for admin functions

**Issues:**

| Severity | Issue | Location | Recommendation |
|----------|-------|----------|----------------|
| **LOW** | User ID parsing from token not type-safe | Line 89 | Add try/except for int() conversion |

---

## 2. API Security

### 2.1 SQL Injection

**Analysis:** Searched for raw SQL and string interpolation patterns

**Strengths:**
- SQLAlchemy ORM used throughout with parameterized queries
- No raw SQL with f-strings found in main application code

**Files Reviewed:**
- `/backend/app/services/vibevoice_client.py` - Uses `text()` but with proper parameters
- All service files use SQLAlchemy `select()` statements

**Status:** SECURE - Proper ORM usage

### 2.2 Input Validation

**Strengths:**
- Pydantic V2 schemas for all API inputs
- Automatic validation via FastAPI dependency injection

**Issues:**

| Severity | Issue | Location | Recommendation |
|----------|-------|----------|----------------|
| **MEDIUM** | Some endpoints lack explicit field length validation | Various schemas | Add max_length to string fields in Pydantic schemas |

### 2.3 Rate Limiting

**CRITICAL FINDING**

**Analysis:** Searched for rate limiting patterns

**Current Implementation:**
- Feedback endpoints: 5 submissions/hour per user/IP (`/backend/app/services/feedback_rate_limiter.py`)
- Email verification: Has rate limiting
- Episode publishing: Has rate limiting

**Issues:**

| Severity | Issue | Location | Recommendation |
|----------|-------|----------|----------------|
| **CRITICAL** | No API-wide rate limiting | `/backend/app/main.py` | Implement slowapi or similar for all endpoints |
| **HIGH** | Login endpoint lacks brute force protection | `/backend/app/api/routes/auth.py` | Add account lockout after N failed attempts |

**Recommended Fix:**
```python
# Install slowapi
# pip install slowapi

from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Apply to sensitive endpoints
@router.post("/auth/jwt/login")
@limiter.limit("5/minute")
async def login(request: Request, ...):
    ...
```

### 2.4 CORS Configuration

**File:** `/backend/app/middleware/cors_middleware.py`

**Strengths:**
- Custom middleware with origin validation (lines 52-53)
- Only authorized origins receive CORS headers
- Credentials support enabled appropriately

**Issues:**

| Severity | Issue | Location | Recommendation |
|----------|-------|----------|----------------|
| **MEDIUM** | `Access-Control-Expose-Headers: *` is overly permissive | Line 92 | Specify only required headers |

**Code Evidence:**
```python
# Line 92
response.headers["Access-Control-Expose-Headers"] = "*"
```

---

## 3. Payment Security

### 3.1 Stripe Webhook Verification

**File:** `/backend/app/api/v1/webhooks.py`

**Strengths:**
- Signature verification using `stripe.Webhook.construct_event()` (line 471)
- Idempotency check to prevent duplicate processing (lines 146-151)
- Event logging for audit trail (lines 154-161)
- Missing signature returns 400 (lines 111-116)

**Status:** SECURE - Properly implemented

### 3.2 Brevo Webhook

**File:** `/backend/app/api/v1/webhooks.py`

**Issues:**

| Severity | Issue | Location | Recommendation |
|----------|-------|----------|----------------|
| **HIGH** | Brevo webhook lacks signature verification | Lines 35-79 | Implement Brevo webhook signature validation |

**Code Evidence:**
```python
# Lines 56-68 - No signature verification
@router.post("/brevo")
async def handle_brevo_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> Response:
    try:
        webhook_data = await request.json()  # Direct parsing without verification
        # ...
```

**Recommended Fix:**
```python
# Add Brevo signature verification
BREVO_WEBHOOK_SECRET = settings.BREVO_WEBHOOK_SECRET

def verify_brevo_signature(payload: bytes, signature: str) -> bool:
    expected = hmac.new(
        BREVO_WEBHOOK_SECRET.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(signature, expected)
```

### 3.3 Payment Manipulation

**File:** `/backend/app/api/v1/billing.py`

**Strengths:**
- Plan validation before checkout (line 239-251)
- User ownership checks on payment methods (line 726-731)
- Proper tier validation before subscription operations

**Status:** SECURE - Proper authorization checks

---

## 4. Data Protection

### 4.1 Sensitive Data in Logs

**Analysis:** Searched for logging of PII

**Issues:**

| Severity | Issue | Location | Recommendation |
|----------|-------|----------|----------------|
| **MEDIUM** | Email addresses logged in authentication events | `/backend/app/auth/user_manager.py:74,92,105,120,132` | Remove or mask email addresses in logs |
| **MEDIUM** | Admin email logged in dashboard requests | `/backend/app/api/v1/admin/dashboard.py:71` | Remove email from log output |

**Code Evidence:**
```python
# /backend/app/auth/user_manager.py:74
logger.info("user_registered", user_id=user.user_id, email=user.email)

# /backend/app/auth/user_manager.py:92
logger.info("user_login_success", user_id=user.user_id, email=user.email)
```

**Recommended Fix:**
```python
# Mask or remove email from logs
logger.info("user_registered", user_id=user.user_id)
# Or mask it
masked_email = f"{email[:2]}***@***"
logger.info("user_registered", user_id=user.user_id, email_masked=masked_email)
```

### 4.2 Environment Variables

**Files Reviewed:**
- `/backend/.env.example`
- `/frontend/.env.example`
- `/.gitignore`

**Strengths:**
- `.env` files properly gitignored (line 106-109 in .gitignore)
- Example files don't contain real credentials
- Sensitive keys have clear documentation

**Issues:**

| Severity | Issue | Location | Recommendation |
|----------|-------|----------|----------------|
| **LOW** | Langfuse development keys in .env.example | `/backend/.env.example:38-40` | Use placeholder values instead of generated keys |

### 4.3 Test Credentials

**Issues:**

| Severity | Issue | Location | Recommendation |
|----------|-------|----------|----------------|
| **LOW** | Test password visible in test files | `.claude/skills/webapp-testing/verify_advanced_settings_fix.py:13` | Use environment variables for test credentials |
| **LOW** | Default admin password in script | `/backend/scripts/create_admin_user.py:37` | Remove default, require environment variable |

---

## 5. Prompt Injection & LLM Security

### 5.1 Prompt Injection Validator

**File:** `/backend/app/services/prompt_injection_validator.py`

**Strengths:**
- Pattern-based detection for common injection attempts (lines 18-30)
- Content sanitization with HTML/XML tag removal (lines 101-108)
- Logging of detected attempts (lines 52-55)

**Patterns Detected:**
- "ignore previous instructions"
- "disregard previous instructions"
- "you are now a"
- "act as"
- System/prompt tag injection

**Issues:**

| Severity | Issue | Location | Recommendation |
|----------|-------|----------|----------------|
| **MEDIUM** | Pattern list could be bypassed with Unicode or encoding tricks | Lines 18-30 | Add Unicode normalization before pattern matching |
| **MEDIUM** | Missing patterns for newer injection techniques | Lines 18-30 | Add patterns for "DAN", "jailbreak", role-playing escapes |

**Recommended Additional Patterns:**
```python
INJECTION_PATTERNS = [
    # ... existing patterns ...
    r"DAN\s+mode",
    r"jailbreak",
    r"bypass\s+restrictions",
    r"developer\s+mode",
    r"\[system\]",
    r"\[assistant\]",
    r"\[user\]",
    r"{{.*}}",  # Template injection
]
```

### 5.2 Prompt Template Security

**File:** `/backend/app/services/prompt_template_service.py`

**Strengths:**
- Database-driven prompts prevent hardcoded injection points
- Variable validation before substitution (lines 131-138)
- Template caching with active status check (lines 125-128)

**Status:** SECURE - Good separation of prompts from code

---

## 6. Frontend Security

### 6.1 XSS Prevention

**Analysis:** Searched for dangerouslySetInnerHTML and innerHTML usage

**Results:**
- Only found in Playwright report HTML (auto-generated)
- One test file uses innerHTML for assertion only
- No application code uses dangerous HTML rendering

**Status:** SECURE - No XSS vulnerabilities found

### 6.2 Content Security Policy

**File:** `/frontend/next.config.ts`

**Strengths:**
- CSP configured for images (line 48)
- SVG sandbox enabled

**Issues:**

| Severity | Issue | Location | Recommendation |
|----------|-------|----------|----------------|
| **HIGH** | No global CSP headers configured | Missing | Add security headers middleware |

**Recommended Fix:**
Create `/frontend/middleware.ts` with security headers:
```typescript
// Add to existing middleware
const response = NextResponse.next();

// Security headers
response.headers.set('X-Content-Type-Options', 'nosniff');
response.headers.set('X-Frame-Options', 'DENY');
response.headers.set('X-XSS-Protection', '1; mode=block');
response.headers.set('Referrer-Policy', 'strict-origin-when-cross-origin');
response.headers.set(
  'Content-Security-Policy',
  "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob: https:; font-src 'self'; connect-src 'self' http://localhost:8000 https://api.stripe.com;"
);

return response;
```

### 6.3 Client-Side Secrets

**Files Reviewed:**
- `/frontend/.env.example`
- All frontend API files

**Strengths:**
- Only `NEXT_PUBLIC_` prefixed variables exposed to client
- Stripe publishable key (safe for client) used correctly
- No secret keys in client-side code

**Status:** SECURE - Proper secret handling

### 6.4 Admin Route Protection

**File:** `/frontend/middleware.ts`

**Strengths:**
- Admin routes require admin/superadmin role (lines 97-101)
- Session validation via NextAuth (lines 80-84)
- Redirect to dashboard for unauthorized users

**Status:** SECURE - Proper admin protection

---

## 7. Infrastructure Security

### 7.1 Docker Security

**File:** `/backend/Dockerfile`

**Issues:**

| Severity | Issue | Location | Recommendation |
|----------|-------|----------|----------------|
| **MEDIUM** | Container runs as root by default | Dockerfile | Add non-root user |
| **LOW** | Test dependencies installed in production image | Line 40-41 | Use multi-stage build |

**Recommended Fix:**
```dockerfile
# Create non-root user
RUN groupadd -r podforger && useradd -r -g podforger podforger

# ... copy and build steps ...

# Switch to non-root user
USER podforger

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 7.2 Command Injection Risk

**File:** `/backend/app/services/audio_concatenation_service.py`

**Analysis:** subprocess usage for FFmpeg

**Issues:**

| Severity | Issue | Location | Recommendation |
|----------|-------|----------|----------------|
| **HIGH** | FFmpeg commands built from data without shell=False verification | Lines 343, 421, 523 | Ensure shell=False (currently using list format which is safer) |

**Current Code (Safe Pattern):**
```python
# Line 343 - Uses list format which is safe
subprocess.run(cmd, capture_output=True, text=True, check=True)
```

**Assessment:** The code uses list format for commands which prevents shell injection. However, any user-controlled data in filenames should be validated.

**Recommendation:** Add filename validation:
```python
import re

def validate_filename(filename: str) -> bool:
    """Validate filename contains only safe characters."""
    return bool(re.match(r'^[a-zA-Z0-9_\-\.]+$', filename))
```

### 7.3 ast.literal_eval Usage

**File:** `/backend/app/models/caster.py`

**Issues:**

| Severity | Issue | Location | Recommendation |
|----------|-------|----------|----------------|
| **MEDIUM** | ast.literal_eval on database content | Line 121 | Consider using JSON storage instead |

**Code Evidence:**
```python
# Line 121
return cast(dict[str, Any], ast.literal_eval(self.personality_traits))
```

**Assessment:** `ast.literal_eval` is safer than `eval()` but still has edge cases. The code has try/except handling which mitigates risk.

### 7.4 Database Security

**Analysis:** Connection string handling

**Strengths:**
- Connection strings loaded from environment variables
- No hardcoded database credentials in code

**Issues:**

| Severity | Issue | Location | Recommendation |
|----------|-------|----------|----------------|
| **MEDIUM** | No SSL enforcement for database connections | `/backend/app/core/config.py` | Add SSL mode parameter for production |

---

## 8. Security Checklist for Pre-Launch

### CRITICAL (Must Fix Before Launch)

- [ ] Add production validation for SECRET_KEY and NEXTAUTH_SECRET to reject defaults
- [ ] Implement API-wide rate limiting using slowapi
- [ ] Add brute force protection for login endpoint (account lockout)

### HIGH Priority (Should Fix Before Launch)

- [ ] Add Brevo webhook signature verification
- [ ] Implement global security headers (CSP, X-Frame-Options, etc.)
- [ ] Validate FFmpeg input filenames
- [ ] Add login attempt tracking and lockout
- [ ] Run container as non-root user

### MEDIUM Priority (Address Soon After Launch)

- [ ] Remove or mask email addresses from logs
- [ ] Add Unicode normalization to prompt injection detection
- [ ] Expand prompt injection patterns for newer techniques
- [ ] Limit CORS exposed headers
- [ ] Add SSL mode for production database connections
- [ ] Add explicit max_length to Pydantic string fields
- [ ] Consider JSON storage for caster personality_traits

### LOW Priority (Nice to Have)

- [ ] Environment-based debug toggle in NextAuth
- [ ] Use environment variables for test credentials
- [ ] Remove test dependencies from production Docker image
- [ ] Type-safe user ID parsing from tokens

---

## 9. Compliance Considerations

### GDPR Readiness

- [x] Password hashing (Argon2) - COMPLIANT
- [x] Session management with expiration - COMPLIANT
- [ ] Data export functionality - NOT VERIFIED
- [ ] Right to deletion - NOT VERIFIED
- [ ] Consent management - NOT VERIFIED

### PCI DSS (Payment Card Industry)

- [x] No card data stored (Stripe handles) - COMPLIANT
- [x] Webhook signature verification - COMPLIANT
- [ ] Access logging - PARTIAL (needs enhancement)
- [ ] Security testing documentation - NEEDED

### SOC 2 Type II Readiness

- [ ] Access control documentation
- [ ] Incident response plan
- [ ] Business continuity plan
- [ ] Vendor management policy
- [ ] Change management process

---

## 10. Recommendations Summary

### Immediate Actions (Pre-Launch)

1. **Add production secret validation:**
   ```python
   # In /backend/app/core/config.py
   @field_validator("SECRET_KEY", "NEXTAUTH_SECRET")
   @classmethod
   def validate_secrets(cls, v, info):
       if info.data.get("ENVIRONMENT") == "production":
           if "change-in-production" in v or len(v) < 32:
               raise ValueError("Production secrets must be properly configured")
       return v
   ```

2. **Install and configure slowapi:**
   ```bash
   pip install slowapi
   ```

3. **Add security headers middleware to Next.js**

### Post-Launch Security Tasks

1. Set up security monitoring and alerting
2. Implement regular security scanning (SAST/DAST)
3. Create incident response procedures
4. Schedule penetration testing
5. Establish security review process for new features

---

## Appendix A: Files Reviewed

| Category | Files |
|----------|-------|
| Authentication | `frontend/app/api/auth/[...nextauth]/route.ts`, `backend/app/auth/*.py`, `backend/app/api/dependencies.py`, `backend/app/core/nextauth.py` |
| API Security | `backend/app/api/v1/*.py`, `backend/app/middleware/cors_middleware.py`, `backend/app/main.py` |
| Payments | `backend/app/api/v1/billing.py`, `backend/app/api/v1/webhooks.py`, `backend/app/services/stripe_service.py` |
| Data Protection | `backend/app/core/config.py`, `backend/app/core/logging.py`, `.env.example` files |
| LLM Security | `backend/app/services/prompt_injection_validator.py`, `backend/app/services/prompt_template_service.py`, `backend/app/services/script_generation_service.py` |
| Frontend | `frontend/middleware.ts`, `frontend/next.config.ts`, `frontend/app/api/**/*.ts` |
| Infrastructure | `backend/Dockerfile`, `docker-compose.yml`, `.gitignore` |

---

## Appendix B: Tools and Methodology

### Analysis Methods
- Static code analysis via pattern matching
- Configuration review
- Authentication flow analysis
- Data flow tracing
- Dependency analysis

### Security Frameworks Referenced
- OWASP Top 10 (2021)
- OWASP ASVS 4.0
- CWE/SANS Top 25
- NIST Cybersecurity Framework

---

**Report Generated:** 2025-12-30
**Classification:** Internal - Security Sensitive
**Distribution:** Development Team, Security Team
