# Security High Priority Issues Fix - Agent Prompts

**Reference**: `claudedocs/SECURITY_AUDIT_REPORT.md`
**Audit Date**: 2025-12-30
**Priority**: HIGH - Should fix before production launch

---

## Overview

This document contains copy-paste ready prompts for 4 AI agents to fix the HIGH priority security issues identified in the security audit. These can be run in parallel as they target separate files with no dependencies.

### Issues to Fix

| # | Issue | Severity | File(s) |
|---|-------|----------|---------|
| 1 | Brevo webhook lacks signature verification | HIGH | `backend/app/api/v1/webhooks.py` |
| 2 | No global security headers (CSP, X-Frame-Options) | HIGH | `frontend/middleware.ts` |
| 3 | FFmpeg input filenames not validated | HIGH | `backend/app/services/audio_concatenation_service.py` |
| 4 | Docker container runs as root | HIGH | `backend/Dockerfile` |

---

## Agent 1: Brevo Webhook Signature Verification

### Prompt (Copy-Paste Ready)

```
Fix HIGH security issue: Brevo webhook lacks signature verification.

**Problem**: The Brevo webhook endpoint accepts any incoming request without verifying it actually came from Brevo. An attacker could forge webhook calls to manipulate email tracking data.

**File to Modify**: `/backend/app/api/v1/webhooks.py`

**Current Code** (lines 56-68):
```python
@router.post("/brevo")
async def handle_brevo_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> Response:
    try:
        webhook_data = await request.json()  # Direct parsing without verification
        # ...
```

**Requirements**:

1. Add Brevo webhook signature verification using HMAC-SHA256:
   - Brevo sends signature in `X-Brevo-Signature` header
   - Signature is HMAC-SHA256 of raw request body using webhook secret
   - Compare signatures using constant-time comparison to prevent timing attacks

2. Add configuration for Brevo webhook secret:
   - Add `BREVO_WEBHOOK_SECRET` to `backend/app/core/config.py`
   - Make it optional (empty = skip verification for development)
   - In production, require the secret to be set

3. Return 401 Unauthorized for invalid signatures (not 400)

**Implementation Pattern**:

```python
# Add to backend/app/core/config.py
BREVO_WEBHOOK_SECRET: str = ""  # Required in production

# In webhooks.py
import hmac
import hashlib

def verify_brevo_signature(payload: bytes, signature: str, secret: str) -> bool:
    """Verify Brevo webhook signature using HMAC-SHA256."""
    if not secret:
        return True  # Skip verification in development

    expected = hmac.new(
        secret.encode('utf-8'),
        payload,
        hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(signature, expected)

@router.post("/brevo")
async def handle_brevo_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> Response:
    # Get raw body for signature verification
    body = await request.body()

    # Verify signature
    signature = request.headers.get("X-Brevo-Signature", "")
    if not verify_brevo_signature(body, signature, settings.BREVO_WEBHOOK_SECRET):
        logger.warning("brevo_webhook_signature_invalid", signature=signature[:10] + "...")
        raise HTTPException(status_code=401, detail="Invalid webhook signature")

    # Parse JSON after verification
    webhook_data = json.loads(body)
    # ... rest of handler
```

4. Add logging for security monitoring:
   ```python
   logger.info("brevo_webhook_received", event_type=webhook_data.get("event"))
   logger.warning("brevo_webhook_signature_invalid")  # On failure
   ```

**Testing Requirements**:
- Add unit tests in `backend/tests/unit/api/test_brevo_webhook_security.py`
- Test valid signature passes
- Test invalid signature returns 401
- Test missing signature behavior (401 in production, pass in dev)
- Test empty secret skips verification
- Add integration test with mocked Brevo payload

**Configuration Update**:
Add to `.env.example`:
```
# Brevo Webhook Security
BREVO_WEBHOOK_SECRET=  # Get from Brevo dashboard, required in production
```

**DO NOT**:
- Break existing webhook functionality
- Log the full signature (security risk)
- Use simple string comparison (timing attack vulnerability)
- Remove any existing webhook processing logic

**Reference**: Section 3.2 of `claudedocs/SECURITY_AUDIT_REPORT.md`
```

---

## Agent 2: Global Security Headers

### Prompt (Copy-Paste Ready)

```
Fix HIGH security issue: No global security headers (CSP, X-Frame-Options, etc.).

**Problem**: The frontend lacks essential security headers that protect against clickjacking, XSS, MIME sniffing, and other attacks. These headers should be set on every response.

**File to Modify**: `/frontend/middleware.ts`

**Requirements**:

1. Add security headers to ALL responses in the Next.js middleware:
   - `X-Content-Type-Options: nosniff` - Prevents MIME type sniffing
   - `X-Frame-Options: DENY` - Prevents clickjacking
   - `X-XSS-Protection: 1; mode=block` - Legacy XSS protection
   - `Referrer-Policy: strict-origin-when-cross-origin` - Controls referrer info
   - `Permissions-Policy` - Restricts browser features
   - `Content-Security-Policy` - Controls resource loading

2. CSP policy should allow:
   - Scripts: 'self', 'unsafe-inline' (needed for Next.js), 'unsafe-eval' (needed for dev)
   - Styles: 'self', 'unsafe-inline' (needed for Tailwind)
   - Images: 'self', data:, blob:, https: (for external images)
   - Fonts: 'self'
   - Connect: 'self', backend API URL, Stripe API
   - Frame-ancestors: 'none' (no embedding allowed)

3. Make CSP configurable via environment variables for different environments

**Implementation Pattern**:

```typescript
// In frontend/middleware.ts

import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';

// Security headers configuration
const securityHeaders = {
  'X-Content-Type-Options': 'nosniff',
  'X-Frame-Options': 'DENY',
  'X-XSS-Protection': '1; mode=block',
  'Referrer-Policy': 'strict-origin-when-cross-origin',
  'Permissions-Policy': 'camera=(), microphone=(), geolocation=(), interest-cohort=()',
};

// CSP directives - adjust based on your needs
const cspDirectives = {
  'default-src': ["'self'"],
  'script-src': ["'self'", "'unsafe-inline'", "'unsafe-eval'"],  // unsafe-eval needed for Next.js dev
  'style-src': ["'self'", "'unsafe-inline'"],  // unsafe-inline needed for Tailwind
  'img-src': ["'self'", 'data:', 'blob:', 'https:'],
  'font-src': ["'self'"],
  'connect-src': [
    "'self'",
    process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000',
    'https://api.stripe.com',
    'https://checkout.stripe.com',
  ],
  'frame-ancestors': ["'none'"],
  'base-uri': ["'self'"],
  'form-action': ["'self'"],
};

function buildCSP(): string {
  return Object.entries(cspDirectives)
    .map(([key, values]) => `${key} ${values.join(' ')}`)
    .join('; ');
}

export async function middleware(request: NextRequest) {
  // ... existing middleware logic ...

  const response = NextResponse.next();

  // Add security headers to all responses
  Object.entries(securityHeaders).forEach(([key, value]) => {
    response.headers.set(key, value);
  });

  // Add CSP header
  response.headers.set('Content-Security-Policy', buildCSP());

  return response;
}
```

4. For development, you may need a less strict CSP. Consider environment-based configuration:
   ```typescript
   const isDev = process.env.NODE_ENV === 'development';

   // In development, allow more permissive script-src for hot reload
   if (isDev) {
     cspDirectives['script-src'].push("'unsafe-eval'");
   }
   ```

**Testing Requirements**:
- Add E2E test in `frontend/tests/e2e/specs/security-headers.spec.ts`
- Verify all security headers are present on responses
- Test CSP doesn't break normal page functionality
- Test that frames are blocked (X-Frame-Options)
- Verify headers work on both authenticated and public routes

**Example Test**:
```typescript
import { test, expect } from '@playwright/test';

test('security headers are present', async ({ page }) => {
  const response = await page.goto('/');
  const headers = response?.headers() || {};

  expect(headers['x-content-type-options']).toBe('nosniff');
  expect(headers['x-frame-options']).toBe('DENY');
  expect(headers['content-security-policy']).toContain("default-src 'self'");
});
```

**DO NOT**:
- Break existing middleware functionality (auth checks, redirects)
- Use overly restrictive CSP that breaks the application
- Forget to include Stripe domains in connect-src
- Remove any existing header logic

**Reference**: Section 6.2 of `claudedocs/SECURITY_AUDIT_REPORT.md`
```

---

## Agent 3: FFmpeg Filename Validation

### Prompt (Copy-Paste Ready)

```
Fix HIGH security issue: FFmpeg input filenames are not validated for malicious characters.

**Problem**: While the current code uses safe list-based subprocess calls (not shell=True), filenames containing special characters could potentially cause issues. User-controlled or dynamically generated filenames should be validated.

**File to Modify**: `/backend/app/services/audio_concatenation_service.py`

**Current Pattern** (lines 343, 421, 523):
```python
# Uses list format which prevents shell injection, but filenames aren't validated
subprocess.run(cmd, capture_output=True, text=True, check=True)
```

**Requirements**:

1. Create a filename validation utility in `backend/app/core/security.py`:
   ```python
   def validate_audio_filename(filename: str) -> bool:
       """Validate filename contains only safe characters for audio processing."""
       pass

   def sanitize_audio_filename(filename: str) -> str:
       """Sanitize filename by removing/replacing unsafe characters."""
       pass
   ```

2. Validation rules:
   - Allow: alphanumeric, underscore, hyphen, period
   - Allow: Forward slashes for paths (but validate path traversal)
   - Reject: Null bytes, backticks, semicolons, pipes, redirects
   - Reject: Path traversal attempts (../)
   - Maximum filename length: 255 characters
   - Must end with valid audio extension (.mp3, .wav, .flac, .ogg, .m4a)

3. Apply validation before ANY subprocess call in audio_concatenation_service.py:
   - `concatenate_audio_files()`
   - `get_audio_duration()`
   - `convert_audio_format()`
   - Any other method that processes filenames

4. Add path traversal protection:
   ```python
   def is_safe_path(base_dir: str, filepath: str) -> bool:
       """Ensure filepath doesn't escape base_dir via traversal."""
       real_base = os.path.realpath(base_dir)
       real_path = os.path.realpath(os.path.join(base_dir, filepath))
       return real_path.startswith(real_base)
   ```

**Implementation Pattern**:

```python
# backend/app/core/security.py (add to existing file)
import os
import re
from pathlib import Path

# Valid audio extensions
VALID_AUDIO_EXTENSIONS = {'.mp3', '.wav', '.flac', '.ogg', '.m4a', '.aac', '.webm'}

# Pattern for safe filenames
SAFE_FILENAME_PATTERN = re.compile(r'^[a-zA-Z0-9_\-\.\/]+$')

# Dangerous patterns to reject
DANGEROUS_PATTERNS = [
    r'\.\.',           # Path traversal
    r'\x00',           # Null byte
    r'[`|;&$]',        # Shell metacharacters
    r'[<>]',           # Redirects
    r'\n|\r',          # Newlines
]

def validate_audio_filename(filename: str) -> tuple[bool, str]:
    """
    Validate filename for safe audio processing.
    Returns (is_valid, error_message).
    """
    if not filename:
        return False, "Filename cannot be empty"

    if len(filename) > 255:
        return False, "Filename exceeds maximum length"

    # Check for dangerous patterns
    for pattern in DANGEROUS_PATTERNS:
        if re.search(pattern, filename):
            return False, f"Filename contains forbidden characters"

    # Check extension
    ext = Path(filename).suffix.lower()
    if ext not in VALID_AUDIO_EXTENSIONS:
        return False, f"Invalid audio extension: {ext}"

    return True, ""

def sanitize_audio_filename(filename: str) -> str:
    """Remove unsafe characters from filename."""
    # Remove dangerous characters
    sanitized = re.sub(r'[^a-zA-Z0-9_\-\./]', '_', filename)
    # Collapse multiple underscores
    sanitized = re.sub(r'_+', '_', sanitized)
    # Remove path traversal attempts
    sanitized = sanitized.replace('..', '')
    return sanitized

def is_safe_audio_path(base_dir: str, filepath: str) -> bool:
    """Ensure filepath doesn't escape base_dir."""
    try:
        real_base = os.path.realpath(base_dir)
        real_path = os.path.realpath(os.path.join(base_dir, filepath))
        return real_path.startswith(real_base + os.sep) or real_path == real_base
    except (ValueError, OSError):
        return False
```

```python
# In audio_concatenation_service.py
from app.core.security import validate_audio_filename, is_safe_audio_path

async def concatenate_audio_files(self, input_files: list[str], output_file: str) -> str:
    # Validate all input files
    for filepath in input_files:
        is_valid, error = validate_audio_filename(filepath)
        if not is_valid:
            raise ValueError(f"Invalid input filename '{filepath}': {error}")
        if not is_safe_audio_path(self.audio_base_dir, filepath):
            raise ValueError(f"Path traversal detected in '{filepath}'")

    # Validate output file
    is_valid, error = validate_audio_filename(output_file)
    if not is_valid:
        raise ValueError(f"Invalid output filename: {error}")

    # ... rest of existing logic
```

**Testing Requirements**:
- Add unit tests in `backend/tests/unit/core/test_security_filename.py`
- Test valid filenames pass
- Test path traversal is blocked (`../etc/passwd`)
- Test shell metacharacters are blocked (`;rm -rf /`)
- Test null bytes are blocked
- Test invalid extensions are rejected
- Test maximum length enforcement
- Add integration test for audio concatenation with edge cases

**Example Tests**:
```python
def test_valid_filename():
    assert validate_audio_filename("episode_001.mp3")[0] is True

def test_path_traversal_blocked():
    assert validate_audio_filename("../../../etc/passwd.mp3")[0] is False

def test_shell_injection_blocked():
    assert validate_audio_filename("file;rm -rf /.mp3")[0] is False

def test_null_byte_blocked():
    assert validate_audio_filename("file\x00.mp3")[0] is False
```

**DO NOT**:
- Break existing audio processing functionality
- Be overly restrictive (allow valid filenames with underscores/hyphens)
- Modify the subprocess call pattern (it's already safe)
- Remove any existing audio processing logic

**Reference**: Section 7.2 of `claudedocs/SECURITY_AUDIT_REPORT.md`
```

---

## Agent 4: Docker Non-Root User

### Prompt (Copy-Paste Ready)

```
Fix HIGH security issue: Docker container runs as root user.

**Problem**: The backend container runs as root by default, which is a security risk. If an attacker gains code execution in the container, they have root privileges. Containers should run as non-root users.

**File to Modify**: `/backend/Dockerfile`

**Requirements**:

1. Create a non-root user `podforger` with minimal permissions
2. Ensure all application files are owned by this user
3. Switch to non-root user before running the application
4. Maintain ability to bind to port 8000 (ports > 1024 don't need root)

**Implementation Pattern**:

```dockerfile
# backend/Dockerfile

FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user and group
RUN groupadd --gid 1000 podforger \
    && useradd --uid 1000 --gid podforger --shell /bin/bash --create-home podforger

# Set working directory
WORKDIR /app

# Copy requirements first for caching
COPY --chown=podforger:podforger requirements.txt pyproject.toml ./

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY --chown=podforger:podforger . .

# Create necessary directories with correct ownership
RUN mkdir -p /app/logs /app/data /app/audio \
    && chown -R podforger:podforger /app

# Switch to non-root user
USER podforger

# Expose port (ports > 1024 don't require root)
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

# Run application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

2. If there are volume mounts, ensure they have correct permissions in docker-compose.yml:
   ```yaml
   # docker-compose.yml
   services:
     backend:
       # ... existing config ...
       user: "1000:1000"  # Match the podforger user UID:GID
       volumes:
         - ./backend:/app
         - audio_data:/app/audio

   volumes:
     audio_data:
       driver: local
   ```

3. For development with bind mounts, you may need to handle permission issues:
   ```yaml
   # docker-compose.override.yml (development)
   services:
     backend:
       # In development, you might need to run as current user
       user: "${UID:-1000}:${GID:-1000}"
   ```

4. Update any scripts that assume root access inside the container

**Multi-Stage Build (Optional Enhancement)**:
```dockerfile
# Build stage
FROM python:3.11-slim AS builder

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Production stage
FROM python:3.11-slim

# Create non-root user
RUN groupadd --gid 1000 podforger \
    && useradd --uid 1000 --gid podforger --shell /bin/bash --create-home podforger

# Install runtime dependencies only
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /root/.local /home/podforger/.local

# Copy application
COPY --chown=podforger:podforger . .

# Set PATH for user-installed packages
ENV PATH=/home/podforger/.local/bin:$PATH

USER podforger
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Testing Requirements**:
- Build the container: `docker build -t podforger-backend ./backend`
- Verify user: `docker run --rm podforger-backend whoami` should output `podforger`
- Verify application starts: `docker run --rm -p 8000:8000 podforger-backend`
- Test with docker-compose: `docker-compose up backend`
- Verify no permission errors in logs
- Test file write operations (logs, audio files) work correctly

**Verification Commands**:
```bash
# Check running user
docker run --rm podforger-backend id
# Expected: uid=1000(podforger) gid=1000(podforger) groups=1000(podforger)

# Check file ownership
docker run --rm podforger-backend ls -la /app
# All files should be owned by podforger:podforger

# Test application startup
docker run --rm -p 8000:8000 podforger-backend &
curl http://localhost:8000/health
```

**DO NOT**:
- Break existing docker-compose setup
- Remove necessary system dependencies (ffmpeg, libpq)
- Use UID/GID that might conflict with host users
- Forget to update volume permissions if using bind mounts
- Remove health checks or other important Dockerfile features

**Reference**: Section 7.1 of `claudedocs/SECURITY_AUDIT_REPORT.md`
```

---

## Execution Instructions

### Running Agents in Parallel

1. **Open 4 terminal windows** or use Claude Code's parallel task feature
2. **Copy each prompt** into a separate Claude Code session
3. **Each agent works independently** - no dependencies between them
4. **Verify after completion**:
   - Agent 1: Test webhook with invalid signature returns 401
   - Agent 2: Check security headers in browser DevTools
   - Agent 3: Run unit tests for filename validation
   - Agent 4: Verify container runs as non-root user

### Post-Fix Verification

```bash
# 1. Test Brevo webhook signature
curl -X POST http://localhost:8000/api/v1/webhooks/brevo \
  -H "Content-Type: application/json" \
  -H "X-Brevo-Signature: invalid" \
  -d '{"event": "test"}'
# Should return 401 Unauthorized

# 2. Test security headers
curl -I http://localhost:3000/
# Should include X-Frame-Options, X-Content-Type-Options, CSP

# 3. Test filename validation
python -c "
from app.core.security import validate_audio_filename
print(validate_audio_filename('../etc/passwd.mp3'))  # Should be (False, ...)
print(validate_audio_filename('episode_001.mp3'))     # Should be (True, '')
"

# 4. Test Docker non-root
docker run --rm podforger-backend whoami
# Should output: podforger
```

### Update Security Checklist

After fixes are verified, update `claudedocs/SECURITY_AUDIT_REPORT.md`:

```markdown
### HIGH Priority (Should Fix Before Launch)

- [x] Add Brevo webhook signature verification
- [x] Implement global security headers (CSP, X-Frame-Options, etc.)
- [x] Validate FFmpeg input filenames
- [x] Run container as non-root user
```

---

## Files Created/Modified Summary

| Agent | New Files | Modified Files |
|-------|-----------|----------------|
| 1 | `backend/tests/unit/api/test_brevo_webhook_security.py` | `backend/app/api/v1/webhooks.py`, `backend/app/core/config.py` |
| 2 | `frontend/tests/e2e/specs/security-headers.spec.ts` | `frontend/middleware.ts` |
| 3 | `backend/tests/unit/core/test_security_filename.py` | `backend/app/core/security.py`, `backend/app/services/audio_concatenation_service.py` |
| 4 | - | `backend/Dockerfile`, `docker-compose.yml` (optional) |

---

**Document Version**: 1.0
**Created**: 2025-12-30
**Author**: Claude Code
**Status**: Ready for agent execution
