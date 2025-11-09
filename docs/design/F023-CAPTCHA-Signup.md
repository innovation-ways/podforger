# Design Document: F023 - CAPTCHA on Signup

**Feature ID**: F023
**Feature Name**: CAPTCHA on Signup
**Priority**: MEDIUM
**Effort Estimate**: Small (1-2 days)
**Dependencies**: F020 (Complete Phase 2 API Integration)
**Phase**: 2 Completion
**Created**: 2025-11-09
**Status**: Planning

---

## 1. Overview

### 1.1 Purpose

Add CAPTCHA verification to user registration form to prevent automated bot signups, reduce spam accounts, and protect the free tier from abuse.

### 1.2 Problem Statement

**Current State**:
- Registration endpoint has rate limiting (F022: 3/hour per IP)
- No CAPTCHA verification on signup form
- Vulnerable to automated bot account creation
- Bots can use rotating IPs to bypass rate limits
- Free tier could be abused by sophisticated attackers

**Consequences Without CAPTCHA**:
1. **Bot Signups**: Automated scripts create thousands of fake accounts
2. **Resource Abuse**: Free tier exploited for podcast generation
3. **Email Spam**: Invalid/disposable emails in database
4. **Platform Reputation**: High spam account ratio damages credibility
5. **Support Burden**: Dealing with spam accounts consumes resources

### 1.3 Goals

**Primary Goals**:
- Prevent automated bot signups
- Reduce spam account creation by 95%+
- Protect free tier from automated abuse
- Maintain good user experience (not overly difficult)
- GDPR compliant (privacy-focused CAPTCHA)

**Secondary Goals**:
- Accessibility compliant (audio alternative)
- Mobile-friendly CAPTCHA widget
- Graceful fallback if CAPTCHA service unavailable
- Analytics on CAPTCHA success/failure rates

### 1.4 Non-Goals

- **CAPTCHA on login** (not needed, rate limiting sufficient)
- **CAPTCHA on password reset** (rate limited, email verification sufficient)
- **Custom CAPTCHA implementation** (use trusted third-party provider)
- **Multi-step CAPTCHA** (single challenge sufficient for registration)

### 1.5 Success Criteria

✅ CAPTCHA displayed on registration page
✅ Registration fails if CAPTCHA not completed
✅ Registration fails if CAPTCHA token invalid
✅ CAPTCHA accessible (audio alternative available)
✅ CAPTCHA works on mobile devices
✅ CAPTCHA privacy compliant (GDPR, no Google tracking)
✅ Graceful fallback if CAPTCHA service down
✅ Bot signup rate reduced by 95%+ (measured over 30 days)
✅ Legitimate user signup completion rate > 90%
✅ CAPTCHA token verified server-side (not client-side only)

---

## 2. Database Changes

### 2.1 New Tables

**No new database tables required.**

CAPTCHA verification is stateless (token verified then discarded).

### 2.2 Modified Tables

**No database table modifications required.**

CAPTCHA token passed in registration request, verified server-side, then user created if valid.

### 2.3 Seed Data

**No seed data required** (CAPTCHA configured via environment variables).

### 2.4 Migration Required

**No Alembic migration required** (no database schema changes).

---

## 3. API Changes

### 3.1 Modified Endpoints

#### POST /api/v1/auth/register

**Existing Behavior**:
```json
{
  "email": "user@example.com",
  "password": "SecurePassword123!",
  "first_name": "John",
  "last_name": "Doe"
}
```

**New Behavior** (add CAPTCHA token):
```json
{
  "email": "user@example.com",
  "password": "SecurePassword123!",
  "first_name": "John",
  "last_name": "Doe",
  "captcha_token": "P1_eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

**Backend Validation**:
1. Validate CAPTCHA token with provider API
2. If CAPTCHA invalid: Return 400 error
3. If CAPTCHA valid: Proceed with user registration
4. If CAPTCHA service unavailable: Configurable (allow or deny)

**Error Responses**:

**400 Bad Request** (CAPTCHA missing):
```json
{
  "detail": "CAPTCHA verification required",
  "type": "captcha_required"
}
```

**400 Bad Request** (CAPTCHA invalid):
```json
{
  "detail": "CAPTCHA verification failed. Please try again.",
  "type": "captcha_invalid"
}
```

**503 Service Unavailable** (CAPTCHA service down, fallback disabled):
```json
{
  "detail": "CAPTCHA verification service temporarily unavailable. Please try again later.",
  "type": "captcha_service_unavailable"
}
```

### 3.2 New Endpoints

**No new endpoints required.**

CAPTCHA verification integrated into existing registration endpoint.

---

## 4. Seed Data Requirements

**Not applicable** (CAPTCHA configured via environment variables, not database).

---

## 5. Test Requirements

### 5.1 Test Coverage Target

**Target**: 85%+ test coverage for CAPTCHA verification logic.

### 5.2 Unit Tests

**File**: `backend/tests/unit/services/test_captcha_service.py`

**Test Cases** (15+ tests):

1. **CAPTCHA Verification**:
   - `test_verify_captcha_with_valid_token_returns_true`
   - `test_verify_captcha_with_invalid_token_returns_false`
   - `test_verify_captcha_with_empty_token_returns_false`
   - `test_verify_captcha_with_expired_token_returns_false`

2. **CAPTCHA Service Integration**:
   - `test_hcaptcha_api_called_with_correct_parameters`
   - `test_hcaptcha_api_returns_success_true`
   - `test_hcaptcha_api_returns_success_false`
   - `test_hcaptcha_api_timeout_handled_gracefully`

3. **Fallback Behavior**:
   - `test_captcha_service_down_allows_registration_if_fallback_enabled`
   - `test_captcha_service_down_blocks_registration_if_fallback_disabled`
   - `test_captcha_service_timeout_logged`

4. **Configuration**:
   - `test_captcha_disabled_allows_registration_without_token`
   - `test_captcha_enabled_requires_token`
   - `test_captcha_secret_loaded_from_environment`

5. **Error Cases**:
   - `test_network_error_handled_gracefully`
   - `test_invalid_response_format_handled`

### 5.3 Integration Tests

**File**: `backend/tests/integration/test_registration_with_captcha.py`

**Test Cases** (10+ tests):

1. `test_registration_succeeds_with_valid_captcha_token`
2. `test_registration_fails_with_invalid_captcha_token`
3. `test_registration_fails_with_missing_captcha_token`
4. `test_registration_error_message_clear_when_captcha_fails`
5. `test_registration_succeeds_when_captcha_disabled`
6. `test_registration_allowed_when_captcha_service_down_and_fallback_enabled`
7. `test_registration_blocked_when_captcha_service_down_and_fallback_disabled`
8. `test_captcha_verification_logged`
9. `test_failed_captcha_attempts_logged_for_monitoring`
10. `test_registration_rate_limit_still_applies_with_captcha`

### 5.4 Frontend Tests

**File**: `frontend/tests/e2e/registration-captcha.spec.ts`

**Test Cases** (5+ tests):

1. `test_captcha_widget_displayed_on_registration_page`
2. `test_registration_button_disabled_until_captcha_completed`
3. `test_registration_succeeds_after_completing_captcha`
4. `test_error_message_shown_if_captcha_verification_fails`
5. `test_captcha_refreshes_after_failed_attempt`

---

## 6. Security Considerations

### 6.1 Threat Mitigation

| Threat | Mitigation | How CAPTCHA Helps |
|--------|------------|-------------------|
| **Automated bot signups** | CAPTCHA challenge | Bots cannot solve hCaptcha challenges |
| **Disposable email abuse** | CAPTCHA + email verification | Raises cost of creating fake accounts |
| **Free tier exploitation** | CAPTCHA + rate limiting | Multi-layered protection |
| **Credential stuffing** | CAPTCHA on signup (not login) | Prevents bulk account creation |

### 6.2 Security Best Practices

✅ **Server-side verification**: CAPTCHA token verified on backend (not trusted client-side)
✅ **Secret key security**: CAPTCHA secret key in environment variables (never exposed to client)
✅ **Single-use tokens**: CAPTCHA tokens cannot be reused
✅ **IP validation**: CAPTCHA response includes user IP (verify matches)
✅ **No sensitive data in logs**: Log only success/failure, not CAPTCHA tokens
✅ **Rate limiting still applies**: CAPTCHA is additional layer, not replacement

### 6.3 Privacy Considerations

**Why hCaptcha over reCAPTCHA**:
- **No Google tracking**: hCaptcha doesn't share data with Google
- **GDPR compliant**: Privacy-focused design
- **Transparent data usage**: Clear privacy policy
- **EU-friendly**: No data transfer to US (if using EU endpoints)

**Privacy Policy Requirements**:
- Disclose CAPTCHA usage in privacy policy
- Link to hCaptcha's privacy policy
- Explain data collection (IP address, browser fingerprint)
- User consent via Terms of Service acceptance

---

## 7. Performance Considerations

### 7.1 Performance Requirements

| Metric | Target | Measurement |
|--------|--------|-------------|
| **CAPTCHA API response time** | < 500ms | P95 |
| **Registration latency overhead** | < 700ms | Added latency |
| **CAPTCHA load time** | < 2 seconds | Frontend widget |
| **Success rate** | > 95% | Legitimate users |

### 7.2 Optimization Strategies

**1. Async CAPTCHA Verification**:
```python
# Use async HTTP client for CAPTCHA verification
async def verify_captcha(token: str) -> bool:
    async with httpx.AsyncClient() as client:
        response = await client.post(
            HCAPTCHA_VERIFY_URL,
            data={"secret": secret, "response": token},
            timeout=5.0  # 5 second timeout
        )
        return response.json()["success"]
```

**2. Timeout Handling**:
- Set 5 second timeout for CAPTCHA API calls
- If timeout: Use fallback behavior (configurable)
- Log timeouts for monitoring

**3. Frontend Optimization**:
- Load CAPTCHA widget on user interaction (not page load)
- Use defer/async for CAPTCHA script
- Preconnect to CAPTCHA CDN

---

## 8. Implementation Plan

### 8.1 Phase 1: Backend Integration (Day 1, 4-5 hours)

**Tasks**:
1. Add hCaptcha configuration to settings
2. Create CAPTCHA verification service
3. Add CAPTCHA token to registration request schema
4. Implement server-side CAPTCHA verification
5. Add error handling and logging
6. Write unit tests (85%+ coverage)

**Deliverables**:
- `backend/app/services/captcha_service.py`
- `backend/app/schemas/auth.py` updated (add captcha_token field)
- `backend/app/api/v1/auth.py` updated (verify CAPTCHA before registration)
- Backend tests passing

### 8.2 Phase 2: Frontend Integration (Day 1, 3-4 hours)

**Tasks**:
1. Install hCaptcha React component
2. Add CAPTCHA widget to registration page
3. Capture CAPTCHA token and include in registration request
4. Handle CAPTCHA errors and display to user
5. Add loading states
6. Write E2E tests

**Deliverables**:
- CAPTCHA widget on registration page
- Registration form updated to include CAPTCHA token
- Error handling for CAPTCHA failures
- Frontend tests passing

### 8.3 Phase 3: Testing & Documentation (Day 2, 2-3 hours)

**Tasks**:
1. Integration testing (backend + frontend)
2. Test CAPTCHA service unavailable scenarios
3. Test accessibility (keyboard navigation, screen reader)
4. Update documentation
5. Create implementation report

**Deliverables**:
- All tests passing
- Documentation updated
- Implementation report

---

## 9. Dependencies

### 9.1 External Dependencies

**Required**:
- **hCaptcha Account**: Free tier (1M requests/month)
- **hCaptcha Site Key**: Public key for frontend widget
- **hCaptcha Secret Key**: Private key for backend verification
- **@hcaptcha/react-hcaptcha**: React component library

**Installation**:
```bash
# Frontend
npm install @hcaptcha/react-hcaptcha

# Backend (no additional dependencies needed, uses httpx)
```

### 9.2 Configuration Requirements

**Environment Variables** (add to `.env`):
```bash
# hCaptcha Configuration
HCAPTCHA_ENABLED=true
HCAPTCHA_SITE_KEY=10000000-ffff-ffff-ffff-000000000001  # Public key (safe to expose)
HCAPTCHA_SECRET_KEY=0x0000000000000000000000000000000000000000  # Private key (NEVER expose)
HCAPTCHA_VERIFY_URL=https://hcaptcha.com/siteverify
HCAPTCHA_FALLBACK_ALLOW=true  # Allow registration if hCaptcha service down

# Frontend .env.local
NEXT_PUBLIC_HCAPTCHA_SITE_KEY=10000000-ffff-ffff-ffff-000000000001
```

### 9.3 Code Dependencies

**Depends On**:
- F020 (API Integration) - must be complete first
- FastAPI application structure
- Registration endpoint (`POST /api/v1/auth/register`)

**Blocks**:
- None (CAPTCHA is optional security layer)

---

## 10. Rollback Plan

### 10.1 Rollback Triggers

**When to rollback**:
- CAPTCHA service unavailable > 24 hours (if fallback disabled)
- Legitimate user signup completion rate < 85%
- CAPTCHA accessibility issues reported
- Critical bug in CAPTCHA verification logic

### 10.2 Rollback Procedure

**Quick Rollback** (Environment Variable):
```bash
# Disable CAPTCHA without code deployment
HCAPTCHA_ENABLED=false
```

**Full Rollback** (Code):
1. Remove CAPTCHA verification from registration endpoint
2. Remove CAPTCHA widget from frontend
3. Redeploy application
4. Keep hCaptcha account (no cost, can re-enable later)

### 10.3 Rollback Testing

**Test Scenarios**:
1. Disable CAPTCHA → verify registration works without it
2. hCaptcha service down + fallback disabled → verify error handling
3. Revert to previous deployment → verify functionality

---

## 11. Acceptance Criteria

### 11.1 Functional Acceptance

- [ ] CAPTCHA widget displayed on registration page
- [ ] CAPTCHA token included in registration request
- [ ] Backend verifies CAPTCHA token with hCaptcha API
- [ ] Registration succeeds with valid CAPTCHA token
- [ ] Registration fails with invalid CAPTCHA token (clear error message)
- [ ] Registration fails with missing CAPTCHA token
- [ ] Graceful fallback if hCaptcha service unavailable (configurable)
- [ ] CAPTCHA can be disabled via environment variable
- [ ] Rate limiting still applies (CAPTCHA is additional layer)

### 11.2 Technical Acceptance

- [ ] Test coverage ≥ 85%
- [ ] All tests passing (100% pass rate)
- [ ] No linting errors (ruff, mypy clean)
- [ ] No security issues (bandit clean)
- [ ] CAPTCHA secret key from environment (not hardcoded)
- [ ] CAPTCHA verification async (non-blocking)
- [ ] CAPTCHA API timeout set (5 seconds)
- [ ] CAPTCHA failures logged for monitoring
- [ ] docs/api-design.md updated (registration schema)

### 11.3 Security Acceptance

- [ ] CAPTCHA token verified server-side (not client-side only)
- [ ] CAPTCHA secret key never exposed to client
- [ ] CAPTCHA tokens cannot be reused
- [ ] IP address validation (CAPTCHA response includes IP)
- [ ] No sensitive data in logs (tokens not logged)

### 11.4 User Experience Acceptance

- [ ] CAPTCHA widget loads in < 2 seconds
- [ ] CAPTCHA accessible (keyboard navigation works)
- [ ] Audio CAPTCHA alternative available (screen reader users)
- [ ] CAPTCHA works on mobile devices (tested iOS Safari, Chrome Android)
- [ ] Error messages clear and actionable
- [ ] CAPTCHA refreshes after failed attempt
- [ ] No false positives (legitimate users not blocked)

### 11.5 Accessibility Acceptance

- [ ] WCAG 2.1 AA compliant
- [ ] Keyboard navigation works (Tab, Enter)
- [ ] Screen reader announces CAPTCHA widget
- [ ] Audio CAPTCHA alternative available
- [ ] Visual CAPTCHA has sufficient contrast
- [ ] CAPTCHA widget has descriptive label

---

## 12. Definition of Done

**Feature F023 is considered DONE when**:

✅ **Implementation Complete**:
- hCaptcha integrated on backend
- CAPTCHA widget on registration page
- Server-side verification working
- Error handling implemented
- Fallback behavior configured

✅ **Tests Passing**:
- Unit tests written and passing (85%+ coverage)
- Integration tests written and passing
- Frontend E2E tests written and passing
- All linting clean (ruff, mypy)
- Security scan clean (bandit)

✅ **Accessibility Verified**:
- WCAG 2.1 AA compliant
- Keyboard navigation tested
- Screen reader tested
- Audio CAPTCHA tested
- Mobile devices tested (iOS, Android)

✅ **Documentation Updated**:
- docs/api-design.md includes CAPTCHA token in registration schema
- .env.example updated with hCaptcha configuration
- Privacy policy mentions CAPTCHA usage
- Implementation report written

✅ **Production Ready**:
- hCaptcha account created (free tier)
- Site key and secret key configured
- Environment variables set
- CAPTCHA failures monitored (logging)
- Rollback plan tested and verified

✅ **Code Review PASSED**:
- Code review report generated
- Zero CRITICAL issues
- Zero HIGH issues
- Accessibility validated
- Security validated

---

## 13. References

- **hCaptcha Documentation**: https://docs.hcaptcha.com/
- **hCaptcha React Component**: https://github.com/hCaptcha/react-hcaptcha
- **WCAG 2.1 Guidelines**: https://www.w3.org/WAI/WCAG21/quickref/
- **OWASP CAPTCHA**: https://cheatsheetseries.owasp.org/cheatsheets/Automated_Threats_to_Web_Applications_Cheat_Sheet.html
- **docs/api-design.md**: API endpoint specifications
- **F020 Design Document**: API Integration (dependency)
- **F021 Design Document**: Email Verification (combined with CAPTCHA)
- **F022 Design Document**: Rate Limiting (works with CAPTCHA)

---

## 14. Open Questions

**Questions to resolve before implementation**:

1. ❓ **CAPTCHA provider**: hCaptcha or Cloudflare Turnstile?
   - **Recommendation**: hCaptcha (better accessibility, privacy-focused, free tier generous)

2. ❓ **Fallback behavior**: Allow registration if hCaptcha service down?
   - **Recommendation**: Yes (HCAPTCHA_FALLBACK_ALLOW=true) to avoid service disruption

3. ❓ **CAPTCHA difficulty**: Easy, moderate, or difficult?
   - **Recommendation**: Moderate (balance security vs UX)

4. ❓ **CAPTCHA on other forms**: Password reset, contact form?
   - **Recommendation**: Not for MVP, registration only (rate limiting sufficient for others)

5. ❓ **Enterprise features**: Passive mode, low friction mode?
   - **Recommendation**: Standard mode for MVP, can upgrade later if needed

**Resolution Timeline**: Resolve before Phase 2 implementation starts.

---

## 15. Alternatives Considered

### 15.1 Alternative CAPTCHA Providers

| Provider | Pros | Cons | Recommendation |
|----------|------|------|----------------|
| **hCaptcha** | Privacy-focused, generous free tier, good accessibility | Requires user interaction | ✅ **Recommended** |
| **Cloudflare Turnstile** | Invisible (better UX), free unlimited | Requires Cloudflare account, less proven | Alternative |
| **reCAPTCHA v3** | Invisible, risk scoring | Google tracking, privacy concerns, false positives | ❌ Not recommended |
| **Custom CAPTCHA** | Full control | High development cost, maintenance burden, security risk | ❌ Not recommended |

### 15.2 Non-CAPTCHA Alternatives

| Alternative | Pros | Cons | Recommendation |
|-------------|------|------|----------------|
| **Email verification only** | Simple UX | Doesn't stop bots (can use disposable emails) | Not sufficient alone |
| **Phone verification** | Very effective | Expensive, poor UX, privacy concerns | ❌ Too invasive for MVP |
| **Honeypot fields** | Invisible to users | Sophisticated bots can detect | ✅ Use as supplement |
| **Time-based challenges** | No third-party dependency | Bots can learn timing patterns | Not reliable |

**Decision**: Use hCaptcha as primary bot prevention, combined with email verification (F021) and rate limiting (F022) for multi-layered security.

---

## 16. Success Metrics

### 16.1 Key Performance Indicators (KPIs)

**To measure after 30 days**:

| Metric | Baseline (Before) | Target (After) | Measurement |
|--------|-------------------|----------------|-------------|
| **Bot signup rate** | Unknown (~50%?) | < 5% | Manual review of accounts |
| **Spam account rate** | Unknown | < 10% | Accounts with no activity |
| **Signup completion rate** | 100% (no CAPTCHA) | > 90% | Completed/attempted signups |
| **CAPTCHA success rate** | N/A | > 95% | Successful verifications |
| **CAPTCHA service uptime** | N/A | > 99.9% | hCaptcha SLA |
| **Support tickets (fake accounts)** | Baseline | -80% | Support ticket volume |

### 16.2 Monitoring

**What to monitor**:
- CAPTCHA verification success rate (daily)
- CAPTCHA service failures (alert if > 1% of requests)
- Signup completion rate (alert if < 85%)
- Time to complete CAPTCHA (P50, P95)
- Accessibility complaints (screen reader users)

**Alerting**:
- Alert if CAPTCHA service unavailable > 1 hour
- Alert if signup completion rate drops below 85%
- Alert if CAPTCHA verification failures > 20% (possible attack)

---

**Document End**
