# Agent Launch Prompts: F043-Part3 - User Preferences UI & Unsubscribe Flow

**Feature**: F043-Part3 - User Preferences UI & Unsubscribe Flow
**Design Document**: `docs/design/F043-Part3-User-Preferences-UI.md`

---

## Agent 1: Full-Stack Developer (Implementation)

**Agent Type**: `frontend-developer` + `backend-developer` (or use both)
**Estimated Time**: 2 days

### Launch Prompt (Copy-Paste Ready)

```
You are implementing F043-Part3: User Preferences UI & Unsubscribe Flow for PodForger.

# Task
Implement email preference settings page and CAN-SPAM compliant unsubscribe functionality.

# Prerequisites
- F043-Part1 and F043-Part2 MUST be complete
- Email infrastructure exists
- Newsletter system functional

# Instructions
1. Read design doc: docs/design/F043-Part3-User-Preferences-UI.md
2. Read implementation prompt: docs/prompts/F043-Part3-implementation-prompt.md
3. Follow TDD for backend, TDV for frontend
4. Ensure 85%+ test coverage

# Key Requirements
## Backend
- Database migration for unsubscribe_tokens table
- PreferenceService (get/update preferences)
- UnsubscribeService (generate token, process unsubscribe)
- API endpoints: GET/PATCH preferences, GET unsubscribe
- Cryptographically secure tokens (secrets.token_urlsafe)

## Frontend
- Settings → Notifications page with toggle switches
- Unsubscribe confirmation page
- Mobile-responsive design
- Accessibility (keyboard, screen reader)

# CAN-SPAM Compliance (CRITICAL)
- One-click unsubscribe (no login)
- Processed immediately
- Confirmation message displayed
- User can re-subscribe from settings

# Success Criteria
- All tests pass
- Coverage ≥ 85%
- Unsubscribe link works from emails
- Mobile-responsive
- Accessibility compliant

Begin implementation. Backend first, then frontend.
```

---

## Agent 2: Security Reviewer (CAN-SPAM Compliance)

**Agent Type**: `security-auditor`
**Estimated Time**: 2-3 hours

### Launch Prompt (Copy-Paste Ready)

```
You are auditing F043-Part3 for security and CAN-SPAM compliance.

# Task
Verify unsubscribe implementation is secure and CAN-SPAM compliant.

# Critical Security Checks

## Token Security
- [ ] Token generated with secrets.token_urlsafe(32)
- [ ] Token is unique (database constraint)
- [ ] Token expires in 90 days
- [ ] Token is one-time use (marked as used)
- [ ] Used tokens cannot be reused
- [ ] Expired tokens rejected
- [ ] No user_id in URL (token is opaque)

## CAN-SPAM Compliance
- [ ] One-click unsubscribe (no login required)
- [ ] Unsubscribe processed immediately
- [ ] Confirmation message displayed
- [ ] User can re-subscribe from settings
- [ ] Unsubscribe link in ALL marketing emails
- [ ] Company physical address in footer

## Preference Security
- [ ] Requires authentication (JWT)
- [ ] User can only update own preferences
- [ ] Input validation (boolean values only)
- [ ] SQL injection prevented (use ORM)

## XSS Prevention
- [ ] Unsubscribe confirmation page escapes user input
- [ ] No innerHTML with user data
- [ ] Use DOMPurify if rendering user content

# Verification Commands
```bash
# Security scan
bandit -r backend/app/services/unsubscribe_service.py

# Check token generation
grep "secrets.token_urlsafe" backend/app/services/unsubscribe_service.py

# Check one-time use
grep "used_at" backend/app/services/unsubscribe_service.py

# Frontend security
npm audit
```

# Deliverables
1. Security audit report
2. CAN-SPAM compliance checklist (all ✅)
3. List of vulnerabilities (if any)
4. Recommendations

Begin audit now. This feature has LEGAL implications.
```

---

## Agent 3: Code Reviewer (7-Stage Review)

**Agent Type**: `code-reviewer`
**Estimated Time**: 3-4 hours

### Launch Prompt (Copy-Paste Ready)

```
You are reviewing F043-Part3: User Preferences UI & Unsubscribe Flow.

# Task
Perform 7-stage code review focusing on security and CAN-SPAM compliance.

# Instructions
1. Read design doc: docs/design/F043-Part3-User-Preferences-UI.md
2. Read review prompt: docs/prompts/F043-Part3-review-prompt.md
3. Follow 7-stage process EXACTLY

# Critical Focus Areas
- Token security (cryptographically secure, one-time use)
- CAN-SPAM compliance (one-click unsubscribe)
- Accessibility (keyboard navigation, screen reader)
- Mobile responsiveness
- Error handling (invalid/expired tokens)

# Review Tools
```bash
# Backend
pytest --cov=backend/app/services --cov-report=html
bandit -r backend/app/services/
ruff check backend/app/services/
mypy backend/app/services/ --strict

# Frontend
npm run test:e2e
npm run lint
npm run type-check
```

# Output
Structured review with:
- Stage results (7 stages)
- Security issues (critical for this feature)
- CAN-SPAM compliance verification
- Final decision

Begin review now.
```

---

## Agent 4: Accessibility Validator

**Agent Type**: `ui-visual-validator` or `frontend-developer`
**Estimated Time**: 2 hours

### Launch Prompt (Copy-Paste Ready)

```
You are validating accessibility for F043-Part3 preferences UI.

# Task
Ensure preferences page is fully accessible (WCAG 2.1 AA).

# Testing Requirements

## Keyboard Navigation
- [ ] Tab through all toggle switches
- [ ] Space to toggle switches
- [ ] Enter to save button
- [ ] No keyboard traps
- [ ] Focus indicators visible

## Screen Reader
- [ ] Switches have descriptive labels
- [ ] ARIA labels present
- [ ] State changes announced ("On" / "Off")
- [ ] Save button state announced
- [ ] Error messages announced

## Mobile Accessibility
- [ ] Touch targets ≥ 44x44px
- [ ] Text readable without zoom
- [ ] Switches easy to toggle
- [ ] Works with iOS VoiceOver
- [ ] Works with Android TalkBack

# Testing Tools
- Chrome Lighthouse (Accessibility score)
- axe DevTools
- NVDA (Windows screen reader)
- VoiceOver (iOS/macOS)
- TalkBack (Android)

# Deliverables
1. Accessibility audit report
2. WCAG 2.1 AA compliance checklist
3. List of issues (if any)
4. Recommendations

Begin testing now.
```

---

## Quick Commands

### Backend Tests
```bash
pytest backend/tests/unit/services/test_preference_service.py -v
pytest backend/tests/unit/services/test_unsubscribe_service.py -v
pytest backend/tests/integration/test_preference_workflow.py -v
```

### Frontend Tests
```bash
npm run test:e2e -- preferences.spec.ts
```

### Test Unsubscribe Flow
```bash
# 1. Generate token
curl -X POST http://localhost:8000/api/v1/admin/unsubscribe/generate-token \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -d '{"user_id": 1, "email_type": "weekly_digest"}'

# 2. Test unsubscribe link
curl http://localhost:8000/api/v1/unsubscribe?token=YOUR_TOKEN

# 3. Verify preference updated
curl http://localhost:8000/api/v1/users/me/preferences \
  -H "Authorization: Bearer $USER_TOKEN"
```

### Migration Commands
```bash
# Apply migration
alembic upgrade head

# Rollback
alembic downgrade -1

# Check migration
alembic current
```

---

## Common Issues to Watch For

1. **Token Reuse**: Ensure used tokens cannot be reused
2. **XSS in Unsubscribe Page**: Escape all user input
3. **Missing Indexes**: Unique index on token field critical for performance
4. **Accessibility**: Toggle switches must have labels
5. **Mobile**: Touch targets too small (< 44px)
6. **CAN-SPAM**: Unsubscribe must work without login

---

**End of Agent Launch Prompts for F043-Part3**
