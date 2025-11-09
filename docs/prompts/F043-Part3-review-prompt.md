# Code Review Prompt: F043-Part3 - User Preferences UI & Unsubscribe Flow

**Feature**: F043-Part3 - User Preferences UI & Unsubscribe Flow
**Design Document**: `docs/design/F043-Part3-User-Preferences-UI.md`
**Reviewer Agent**: Code Review Expert + Frontend Security Expert
**Review Type**: Comprehensive 7-Stage Review

---

## Your Mission

You are reviewing the user preferences UI and unsubscribe flow implementation. This feature is **legally critical** (CAN-SPAM compliance) and requires thorough security review.

Follow the **7-stage review process** exactly.

---

## Critical Review Areas

### Stage 1: Design Compliance (30 min)

**Checklist**:
- [ ] `unsubscribe_tokens` table created with all fields
- [ ] Unique index on `token` field
- [ ] Token expires in 90 days
- [ ] `PreferenceService` implemented
- [ ] `UnsubscribeService` implemented
- [ ] API endpoints implemented:
  - [ ] GET `/api/v1/users/me/preferences`
  - [ ] PATCH `/api/v1/users/me/preferences`
  - [ ] GET `/api/v1/unsubscribe`
- [ ] Frontend pages created:
  - [ ] Settings → Notifications page
  - [ ] Unsubscribe confirmation page

---

### Stage 2: Test Coverage (45 min)

**Checklist**:
- [ ] Test coverage ≥ 85% for preference_service.py
- [ ] Test coverage ≥ 85% for unsubscribe_service.py
- [ ] Token generation tests (secure, unique, expires)
- [ ] Unsubscribe logic tests (valid/invalid/expired tokens)
- [ ] Preference update tests
- [ ] Frontend E2E tests (toggle switches, save)

**Verification**:
```bash
pytest --cov=backend/app/services/preference_service --cov=backend/app/services/unsubscribe_service --cov-report=html
pytest frontend/tests/e2e/preferences.spec.ts
```

---

### Stage 3: Security Audit (60 min) **CRITICAL**

**3.1 Token Security**:
- [ ] Token generated with `secrets.token_urlsafe(32)` (256 bits)
- [ ] Token is unique (database constraint)
- [ ] Token expires after 90 days
- [ ] Token is one-time use (marked as used after unsubscribe)
- [ ] Used tokens cannot be reused
- [ ] Expired tokens rejected

**3.2 Unsubscribe Security**:
- [ ] No authentication required (CAN-SPAM compliant)
- [ ] Token doesn't reveal user_id in URL
- [ ] Rate limiting on unsubscribe endpoint (prevent abuse)
- [ ] XSS prevention in unsubscribe confirmation page
- [ ] CSRF protection not needed (GET endpoint, idempotent)

**3.3 Preference Update Security**:
- [ ] Requires authentication (JWT)
- [ ] User can only update own preferences
- [ ] Input validation (boolean values only)
- [ ] SQL injection prevented (use ORM)

**3.4 CAN-SPAM Compliance**:
- [ ] One-click unsubscribe (no login required) ✅
- [ ] Unsubscribe processed immediately ✅
- [ ] Confirmation message displayed ✅
- [ ] User can re-subscribe from settings ✅

**Verification**:
```bash
# Security scan
bandit -r backend/app/services/unsubscribe_service.py

# Check token generation
grep -n "secrets.token_urlsafe" backend/app/services/unsubscribe_service.py

# Check one-time use
grep -n "used_at" backend/app/services/unsubscribe_service.py
```

---

### Stage 4: Code Quality (45 min)

**Checklist**:
- [ ] PEP 8 compliant
- [ ] Type hints on all methods
- [ ] Docstrings present
- [ ] Error handling (invalid tokens, missing users)
- [ ] Logging (info on unsubscribe, preference changes)
- [ ] No hardcoded values (use environment variables)

**Frontend Quality**:
- [ ] TypeScript types defined
- [ ] Loading states implemented
- [ ] Error handling (toast notifications)
- [ ] Accessibility (keyboard navigation, ARIA labels)

---

### Stage 5: Performance (30 min)

**Performance Checklist**:
- [ ] Preference update < 200ms (P95)
- [ ] Unsubscribe action < 300ms (P95)
- [ ] Token lookup uses unique index (fast)
- [ ] Frontend page loads < 1 second

---

### Stage 6: Integration & Edge Cases (45 min)

**Integration Tests**:
- [ ] Unsubscribe link from email works
- [ ] Preference changes reflected in email sending
- [ ] User can resubscribe from settings
- [ ] Expired tokens rejected
- [ ] Used tokens rejected

**Edge Cases**:
- [ ] Token with special characters (URL encoding)
- [ ] User with no preferences record (defaults used)
- [ ] Concurrent unsubscribe requests (same token)
- [ ] Unsubscribe from all email types (NULL email_type)
- [ ] Invalid email_type in token

---

### Stage 7: Documentation & Deployment (30 min)

**Documentation**:
- [ ] `docs/api-design.md` updated (preference endpoints)
- [ ] Environment variables documented
- [ ] Unsubscribe flow documented

**Deployment**:
- [ ] Migration tested (upgrade/downgrade)
- [ ] Unsubscribe tested in real email (Gmail, Outlook)
- [ ] Frontend tested on mobile (iPhone, Android)
- [ ] Accessibility tested (keyboard, screen reader)

---

## Review Summary Template

```markdown
# Code Review: F043-Part3

**Status**: [APPROVED / APPROVED WITH CHANGES / REJECTED]

## Stage Results

| Stage | Status | Issues | Severity |
|-------|--------|--------|----------|
| 1. Design | ✅ | 0 | - |
| 2. Tests | ✅ | 0 | - |
| 3. Security | ⚠️ | 1 | MEDIUM |
| 4. Quality | ✅ | 0 | - |
| 5. Performance | ✅ | 0 | - |
| 6. Integration | ✅ | 0 | - |
| 7. Documentation | ✅ | 0 | - |

## Critical Issues
[List blocking issues]

## CAN-SPAM Compliance Verification
- [ ] One-click unsubscribe works
- [ ] No login required
- [ ] Processed immediately
- [ ] Confirmation shown

## Decision
**Status**: [APPROVED / CHANGES NEEDED / REJECTED]
```

---

**This feature has LEGAL implications (CAN-SPAM). Be extra thorough on security and compliance.**
