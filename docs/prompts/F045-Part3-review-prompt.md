# Code Review Prompt: F045-Part3 - Distribution & Webhooks

**Feature ID**: F045-Part3
**Type**: Code Review

---

## Review Objective

Comprehensive review of Spotify distribution and webhook handling implementation.

**Critical Focus**: Webhook security (HMAC verification), distribution reliability, retry logic

---

## Review Checklist

### Stage 1: Webhook Security (CRITICAL)

**HMAC Signature Verification**:
- [ ] Webhook signature verified BEFORE processing
- [ ] HMAC uses `hashlib.sha256`
- [ ] Signature comparison uses `hmac.compare_digest()` (timing-safe)
- [ ] Webhook secret from environment variable
- [ ] Invalid signatures rejected with 401

**Test HMAC Implementation**:
```python
def test_webhook_signature_verification():
    service = SpotifyWebhookService()
    payload = b'{"event_id":"test"}'
    secret = "test_secret"

    # Valid signature
    valid_sig = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    assert service.verify_signature(payload, f"sha256={valid_sig}") == True

    # Invalid signature
    assert service.verify_signature(payload, "sha256=invalid") == False
```

**Replay Attack Prevention**:
- [ ] Event IDs stored in database
- [ ] Duplicate event IDs rejected
- [ ] Event processing idempotent

**CRITICAL**: If webhook security has ANY issues, mark as CRITICAL and block deployment.

---

### Stage 2: Distribution Reliability

**Distribution Job Lifecycle**:
- [ ] Jobs created with `status = pending`
- [ ] Jobs transition: pending → processing → published/failed
- [ ] Failed jobs retry up to 3 times
- [ ] Jobs marked failed after max attempts

**Retry Logic**:
- [ ] Exponential backoff implemented (2min, 10min)
- [ ] Retry count tracked (`attempt_count`)
- [ ] Max attempts enforced (`max_attempts`)

**Error Handling**:
- [ ] Spotify API timeouts handled
- [ ] Network errors retry
- [ ] Invalid responses logged
- [ ] Error messages stored in job

---

### Stage 3: Test Coverage (85%+)

```bash
pytest --cov=backend/app/services/spotify_distribution_service \
       --cov=backend/app/services/spotify_webhook_service \
       --cov=backend/app/api/v1/webhooks/spotify \
       --cov-fail-under=85
```

**Required Tests**:
- [ ] HMAC verification (valid/invalid signatures)
- [ ] Idempotency (duplicate events)
- [ ] Retry logic (exponential backoff)
- [ ] Distribution job transitions
- [ ] Webhook processing
- [ ] API endpoints

---

### Stage 4: Performance

**Targets**:
- Webhook endpoint response: < 200ms
- Distribution job creation: < 100ms
- Background publish task: < 5 seconds

**Optimization Checks**:
- [ ] Webhook processing async (background tasks)
- [ ] Webhook returns 200 immediately
- [ ] Database queries optimized
- [ ] Spotify API calls async

---

### Stage 5: Code Quality

**Linting**:
```bash
ruff check backend/
mypy backend/
bandit -r backend/
```

**Docstrings**:
- [ ] All public functions documented
- [ ] Security-critical functions well-documented (HMAC)

---

## Review Report Template

```markdown
# Code Review Report: F045-Part3 - Distribution & Webhooks

## Review Summary
- **Overall Status**: ✅ APPROVED / ⚠️ NEEDS CHANGES / ❌ REJECTED

## Webhook Security Audit
- [✅/❌] HMAC signature verification
- [✅/❌] Invalid signatures rejected
- [✅/❌] Replay attack prevention
- **Status**: ✅ PASS / ❌ FAIL

## Test Coverage
- **Overall**: [X]%
- **Status**: ✅ PASS / ❌ FAIL (≥ 85%)

## Issues Found
[List CRITICAL, HIGH, MEDIUM, LOW issues]

## Final Verdict
[Explanation]
```

---

**Focus on webhook security - this is the most critical part!**
