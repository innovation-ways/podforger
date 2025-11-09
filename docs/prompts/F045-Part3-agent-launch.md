# Agent Launch Prompts: F045-Part3 - Distribution & Webhooks

**Feature ID**: F045-Part3
**Type**: Agent Launch Commands

---

## 1. Developer Agent Launch Prompt

```
You are implementing F045-Part3: Spotify Distribution & Webhooks for PodForger.

**Your Task**: Implement automated episode distribution to Spotify with secure webhook handling.

**CRITICAL REQUIREMENTS**:
1. Follow TDD: Write tests FIRST
2. Achieve 85%+ test coverage
3. HMAC signature verification for webhooks (MANDATORY)
4. Retry logic with exponential backoff
5. Idempotent webhook processing

**Implementation Guide**: `/home/user/podforger/docs/prompts/F045-Part3-implementation-prompt.md`

**Design Reference**: `/home/user/podforger/docs/design/F045-Part3-Distribution-Webhooks.md`

**Steps**:
1. Distribution Service (TDD)
2. Webhook Service with HMAC (TDD)
3. API Endpoints (TDD)
4. Background Tasks & Auto-Distribution

**Success Criteria**:
- Episodes auto-distributed to Spotify
- Webhooks verified with HMAC
- Distribution status tracked
- Failed jobs retry up to 3 times
- 85%+ test coverage

**SECURITY CRITICAL**: Webhook HMAC verification is MANDATORY. Invalid signatures MUST be rejected with 401.

Start with Step 1: Distribution Service. Follow TDD strictly.
```

---

## 2. Code Reviewer Agent Launch Prompt

```
You are reviewing F045-Part3: Distribution & Webhooks implementation.

**Your Task**: Perform comprehensive review focusing on webhook security.

**Review Guide**: `/home/user/podforger/docs/prompts/F045-Part3-review-prompt.md`

**Code to Review**:
- `backend/app/services/spotify_distribution_service.py`
- `backend/app/services/spotify_webhook_service.py`
- `backend/app/api/v1/webhooks/spotify.py`
- `backend/tests/**/*distribution*.py`
- `backend/tests/**/*webhook*.py`

**CRITICAL Security Checks**:
- [ ] HMAC signature verification implemented
- [ ] Invalid signatures rejected with 401
- [ ] Webhook secret from environment
- [ ] Timing-safe comparison (`hmac.compare_digest`)
- [ ] Event deduplication (replay prevention)

**Test Coverage**:
```bash
pytest --cov-fail-under=85
```

**Output**: Code review report with PASS/FAIL verdict.

**CRITICAL**: Any webhook security issue = REJECTED status.

Begin review now.
```

---

## 3. Fixer Agent Launch Prompt

```
You are fixing issues from F045-Part3 code review.

**Code Review Report**: [Paste or reference report]

**Your Task**: Fix all CRITICAL and HIGH issues.

**Implementation Guide**: `/home/user/podforger/docs/prompts/F045-Part3-implementation-prompt.md`

**Issues to Fix**:
[Paste issues from review]

**Requirements**:
1. Follow TDD for fixes
2. Ensure webhook HMAC working
3. Verify tests pass
4. Run security scan

**After Fixing**:
```bash
pytest backend/tests/ -v
pytest --cov-fail-under=85
ruff check backend/
bandit -r backend/
```

Begin fixing CRITICAL issues first.
```

---

## 4. End-to-End Validation Prompt

```
You are validating F045-Part3: Distribution & Webhooks.

**Your Task**: Validate implementation meets all acceptance criteria.

**Design Reference**: `/home/user/podforger/docs/design/F045-Part3-Distribution-Webhooks.md` (section 10)

**Validation Checklist**:

### Functional
- [ ] Episodes auto-distributed when completed
- [ ] Webhooks received and processed
- [ ] Distribution status queryable
- [ ] Failed jobs retry up to 3 times
- [ ] Manual sync/publish endpoints work

### Technical
- [ ] Test coverage ≥ 85%
- [ ] Webhook response < 200ms
- [ ] All tests passing

### Security (CRITICAL)
- [ ] HMAC signatures verified
- [ ] Invalid signatures rejected (401)
- [ ] Event deduplication working
- [ ] Replay attacks prevented

**Webhook Security Test**:
```python
# Test invalid signature
response = client.post(
    "/api/v1/webhooks/spotify",
    json={"event_id": "test"},
    headers={"X-Spotify-Signature": "sha256=invalid"}
)
assert response.status_code == 401
```

**Output**: Validation report with PASS/FAIL.

Begin validation now.
```

---

## 5. Documentation Agent Launch Prompt

```
You are updating PodForger documentation for F045-Part3: Distribution & Webhooks.

**Files to Update**:

1. **docs/api-design.md**:
   - Add "Spotify Distribution Endpoints" section
   - Document 4 endpoints (sync, publish, status, webhook)
   - Include webhook HMAC verification details

2. **.env.example**:
   ```bash
   # Spotify Webhooks (F045-Part3)
   SPOTIFY_WEBHOOK_SECRET=your_webhook_secret_here
   SPOTIFY_AUTO_PUBLISH=true
   SPOTIFY_DISTRIBUTION_RETRY_ATTEMPTS=3
   ```

3. **README.md**:
   - Add "Automated Distribution" to Features

4. **CLAUDE.md**:
   - Update with F045-Part3 reference

**Requirements**:
- Document webhook HMAC security
- Include retry logic explanation
- Cross-reference Parts 1 & 2

Begin documentation updates now.
```

---

## Usage Workflow

1. Launch Developer Agent → Implements with TDD
2. Launch Code Reviewer Agent → Reviews (focus on webhook security!)
3. (If issues) Launch Fixer Agent → Fixes
4. Launch Code Reviewer Agent again → Verify
5. Launch E2E Validation → Test webhook security
6. Launch Documentation Agent → Update docs
7. DONE ✅

---

**CRITICAL**: Webhook security is the most important part of Part 3. HMAC verification must be perfect!
