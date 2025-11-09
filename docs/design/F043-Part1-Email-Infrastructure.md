# Design Document: F043-Part1 - Email Infrastructure (Database & Email Service)

**Feature ID**: F043-Part1
**Feature Name**: Email Infrastructure (Database Schema & Email Service)
**Parent Feature**: F043 - Email Newsletter System
**Priority**: HIGH
**Effort Estimate**: Medium (2-3 days)
**Dependencies**: None (foundational)
**Phase**: Phase 2 Completion
**Created**: 2025-11-09
**Status**: Planning

---

## 1. Overview

### 1.1 Purpose

Establish the foundational email infrastructure for PodForger, including database schema for tracking email notifications, SMTP email service, email template engine, and core email sending capabilities.

### 1.2 Problem Statement

**Current State**:
- PodForger has NO email sending capability
- `user_preferences` table has email toggle columns (`email_on_episode_complete`, `email_on_episode_error`, `email_weekly_digest`) but they do nothing
- Users cannot receive notifications about episode completion, errors, or weekly digests
- No audit trail for emails sent
- No email template system

**Consequences Without Email Infrastructure**:
1. **No User Engagement**: Users don't know when their episodes are ready
2. **No Re-engagement**: Weekly digest cannot be sent to drive listen rates
3. **Poor UX**: Users must manually check dashboard for episode status
4. **No Transactional Emails**: Password reset emails don't work (auth incomplete)
5. **Missed Opportunities**: Cannot market new features or premium plans

### 1.3 Goals

**Primary Goals**:
- Database schema for tracking sent emails (audit trail, retry logic)
- SMTP email service with connection pooling
- Email template engine (HTML + plaintext, with variable substitution)
- Core email sending function (transactional emails)
- Error handling and retry logic
- Email delivery logging and monitoring

**Secondary Goals**:
- Support multiple SMTP providers (Postmark, Mailgun, SendGrid, SMTP)
- Email preview functionality (for testing)
- Bounce and complaint handling (basic)
- Unsubscribe link generation

### 1.4 Non-Goals

- **Newsletter generation logic** (Part 2)
- **Scheduled email sending** (Part 2)
- **User preference UI** (Part 3)
- **Email analytics dashboard** (future feature)
- **A/B testing** (future feature)
- **Email campaigns** (future feature)

### 1.5 Success Criteria

✅ Database migration created with `email_logs` table
✅ SMTP email service configured and tested
✅ Email template engine with Jinja2 templates
✅ Can send transactional emails (welcome, password reset, episode complete)
✅ Email delivery tracked in database
✅ Failed emails logged with error details
✅ Retry logic implemented (3 attempts with exponential backoff)
✅ Email preview API endpoint for testing
✅ Unit tests ≥ 85% coverage
✅ Integration tests for email sending workflow
✅ No hardcoded secrets (SMTP credentials from environment)

---

## 2. Database Changes

### 2.1 New Tables

#### Table: `email_logs`

**Purpose**: Audit trail for all emails sent by PodForger system.

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| email_log_id | INTEGER (PK) | NO | auto | Primary key |
| user_id | INTEGER (FK) | YES | NULL | Recipient user (NULL for non-user emails) |
| recipient_email | VARCHAR(255) | NO | - | Recipient email address |
| email_type | VARCHAR(50) | NO | - | Email type (see enum below) |
| subject | VARCHAR(500) | NO | - | Email subject line |
| template_name | VARCHAR(100) | NO | - | Template used (e.g., "welcome_email") |
| template_variables | JSONB | YES | NULL | Variables passed to template |
| status | VARCHAR(20) | NO | 'pending' | Delivery status |
| smtp_message_id | VARCHAR(255) | YES | NULL | SMTP server message ID |
| error_message | TEXT | YES | NULL | Error message if failed |
| retry_count | INTEGER | NO | 0 | Number of retry attempts |
| max_retries | INTEGER | NO | 3 | Maximum retry attempts |
| sent_at | TIMESTAMP WITH TIME ZONE | YES | NULL | Successful delivery timestamp |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Record creation timestamp |
| updated_at | TIMESTAMP WITH TIME ZONE | NO | now() | Last update timestamp |

**Indexes**:
- PRIMARY KEY on (email_log_id)
- INDEX: `idx_email_logs_user_id` on (user_id)
- INDEX: `idx_email_logs_status` on (status)
- INDEX: `idx_email_logs_email_type` on (email_type)
- INDEX: `idx_email_logs_created_at` on (created_at DESC)
- INDEX: `idx_email_logs_pending` on (status, retry_count, created_at) WHERE status='pending'

**Constraints**:
- CHECK: `ck_email_logs_status` - status IN ('pending', 'sent', 'failed', 'bounced', 'complained')
- CHECK: `ck_email_logs_email_type` - email_type IN ('welcome', 'email_verification', 'password_reset', 'episode_complete', 'episode_failed', 'weekly_digest', 'marketing')
- CHECK: `ck_email_logs_retry_count` - retry_count >= 0 AND retry_count <= max_retries

**Foreign Keys**:
- user_id → users(user_id) ON DELETE SET NULL

**Triggers**:
- `update_email_logs_updated_at` - Auto-update updated_at timestamp on UPDATE

**Email Type Enum Values**:
- `welcome` - Welcome email after registration
- `email_verification` - Email address verification link
- `password_reset` - Password reset link
- `episode_complete` - Notification when episode generation complete
- `episode_failed` - Notification when episode generation failed
- `weekly_digest` - Weekly newsletter with new episodes
- `marketing` - Marketing/promotional emails

**Status Enum Values**:
- `pending` - Queued for sending
- `sent` - Successfully delivered to SMTP server
- `failed` - Delivery failed (after max retries)
- `bounced` - Email bounced (recipient doesn't exist)
- `complained` - Recipient marked as spam

---

### 2.2 Modified Tables

**No table modifications required.**

The existing `user_preferences` table already has email notification toggle columns:
- `email_on_episode_complete` (BOOLEAN, default: true)
- `email_on_episode_error` (BOOLEAN, default: true)
- `email_on_podcast_invite` (BOOLEAN, default: true)
- `email_weekly_digest` (BOOLEAN, default: false)
- `email_marketing` (BOOLEAN, default: false)

These will be respected by the email service when determining whether to send.

---

### 2.3 Seed Data

**No seed data required** (email service configured via environment variables).

---

### 2.4 Migration Required

**Yes - Alembic migration required.**

**Migration File**: `backend/alembic/versions/YYYY_MM_DD_HHMM_f043_part1_email_infrastructure.py`

**Migration Tasks**:
1. Create `email_logs` table with all fields, indexes, constraints
2. Create trigger for `updated_at` auto-update
3. Add CHECK constraints for status and email_type enums
4. Add index on pending emails for worker polling

**Downgrade**:
- Drop `email_logs` table
- Drop trigger

---

## 3. API Changes

### 3.1 New Endpoints

#### POST /api/v1/admin/emails/preview

**Purpose**: Preview email template rendering (admin/testing only).

**Authentication**: Admin only

**Request**:
```json
{
  "template_name": "weekly_digest",
  "variables": {
    "user_name": "John Doe",
    "episodes": [
      {
        "title": "Tech News - Nov 9",
        "podcast_title": "Tech Daily",
        "duration_minutes": 15,
        "audio_url": "https://cdn.podforger.com/episode123.mp3"
      }
    ]
  }
}
```

**Response** (200):
```json
{
  "html": "<html>...</html>",
  "plaintext": "Hello John Doe...",
  "subject": "Your Weekly Podcast Digest - 3 New Episodes"
}
```

**Error Responses**:
- 400: Invalid template name or variables
- 403: Not admin
- 500: Template rendering error

---

#### POST /api/v1/admin/emails/send-test

**Purpose**: Send test email to admin email address (admin/testing only).

**Authentication**: Admin only

**Request**:
```json
{
  "template_name": "weekly_digest",
  "recipient_email": "admin@example.com",
  "variables": {
    "user_name": "Test User",
    "episodes": [...]
  }
}
```

**Response** (202):
```json
{
  "email_log_id": 123,
  "status": "pending",
  "message": "Test email queued for delivery"
}
```

**Error Responses**:
- 400: Invalid request
- 403: Not admin
- 500: Email service error

---

#### GET /api/v1/admin/emails/logs

**Purpose**: List email logs with filtering (admin only).

**Authentication**: Admin only

**Query Parameters**:
- `user_id` (optional): Filter by recipient user
- `email_type` (optional): Filter by email type
- `status` (optional): Filter by status
- `date_from` (optional): Filter from date (YYYY-MM-DD)
- `date_to` (optional): Filter to date (YYYY-MM-DD)
- `limit` (optional, default: 50, max: 200): Results per page
- `offset` (optional, default: 0): Pagination offset

**Response** (200):
```json
{
  "items": [
    {
      "email_log_id": 123,
      "user_id": 1,
      "recipient_email": "user@example.com",
      "email_type": "episode_complete",
      "subject": "Your episode is ready!",
      "status": "sent",
      "sent_at": "2025-11-09T10:30:00Z",
      "created_at": "2025-11-09T10:29:55Z"
    }
  ],
  "total": 1500
}
```

---

### 3.2 Modified Endpoints

**No existing endpoints modified.**

---

## 4. Seed Data Requirements

**Not applicable** (email service configured via environment variables).

---

## 5. Test Requirements

### 5.1 Test Coverage Target

**Target**: 85%+ test coverage for email service and template engine.

---

### 5.2 Unit Tests

**File**: `backend/tests/unit/services/test_email_service.py`

**Test Cases** (30+ tests):

**1. Email Service Initialization**:
- `test_email_service_loads_smtp_config_from_environment`
- `test_email_service_validates_smtp_config`
- `test_email_service_fails_if_smtp_config_missing`
- `test_email_service_connection_pool_created`

**2. Email Sending**:
- `test_send_email_creates_email_log_record`
- `test_send_email_sets_status_to_sent_on_success`
- `test_send_email_sets_status_to_failed_on_error`
- `test_send_email_stores_smtp_message_id`
- `test_send_email_respects_user_preferences`
- `test_send_email_skips_if_user_disabled_email_type`

**3. Email Template Rendering**:
- `test_render_template_with_valid_template_name`
- `test_render_template_with_variables`
- `test_render_template_generates_html_and_plaintext`
- `test_render_template_fails_with_invalid_template_name`
- `test_render_template_fails_with_missing_variables`
- `test_render_template_handles_unicode_correctly`

**4. Retry Logic**:
- `test_failed_email_increments_retry_count`
- `test_failed_email_retried_up_to_max_retries`
- `test_failed_email_marked_failed_after_max_retries`
- `test_retry_uses_exponential_backoff`

**5. Error Handling**:
- `test_smtp_connection_error_handled_gracefully`
- `test_smtp_authentication_error_logged`
- `test_smtp_timeout_handled`
- `test_invalid_recipient_email_caught`
- `test_template_rendering_error_caught`

**6. User Preferences**:
- `test_checks_user_preferences_before_sending`
- `test_skips_email_if_user_disabled_email_type`
- `test_sends_email_if_user_enabled_email_type`
- `test_handles_missing_user_preferences_gracefully`

**7. Unsubscribe Links**:
- `test_unsubscribe_token_generated`
- `test_unsubscribe_link_included_in_email`
- `test_unsubscribe_token_is_unique_per_email`

---

### 5.3 Integration Tests

**File**: `backend/tests/integration/test_email_workflow.py`

**Test Cases** (15+ tests):

1. `test_send_welcome_email_full_workflow`
2. `test_send_password_reset_email_full_workflow`
3. `test_send_episode_complete_email_full_workflow`
4. `test_email_log_created_in_database`
5. `test_email_log_updated_on_delivery`
6. `test_failed_email_retry_workflow`
7. `test_email_preview_api_returns_rendered_html`
8. `test_send_test_email_api_queues_email`
9. `test_email_logs_api_returns_filtered_results`
10. `test_user_preference_respected_in_workflow`
11. `test_email_with_unicode_characters_sent_correctly`
12. `test_multiple_emails_sent_concurrently`
13. `test_smtp_connection_pool_handles_concurrent_requests`
14. `test_email_service_graceful_degradation_on_smtp_down`
15. `test_unsubscribe_link_in_email_valid`

---

### 5.4 Email Template Tests

**File**: `backend/tests/unit/templates/test_email_templates.py`

**Test Cases** (10+ tests):

1. `test_welcome_email_template_renders`
2. `test_password_reset_email_template_renders`
3. `test_episode_complete_email_template_renders`
4. `test_episode_failed_email_template_renders`
5. `test_weekly_digest_email_template_renders`
6. `test_templates_generate_plaintext_alternative`
7. `test_templates_include_unsubscribe_link`
8. `test_templates_handle_missing_variables_gracefully`
9. `test_templates_escape_html_in_user_input`
10. `test_templates_include_company_footer`

---

## 6. Security Considerations

### 6.1 Email Security Best Practices

✅ **SMTP Authentication**: Use authenticated SMTP connections (TLS/SSL)
✅ **Secrets Management**: SMTP credentials from environment variables (never hardcoded)
✅ **Input Sanitization**: Escape user-provided content in email templates (prevent injection)
✅ **Unsubscribe Links**: Include one-click unsubscribe (CAN-SPAM compliance)
✅ **Rate Limiting**: Limit emails sent per user per day (prevent abuse)
✅ **SPF/DKIM/DMARC**: Configure DNS records for email authentication
✅ **Bounce Handling**: Track bounces and disable emails to invalid addresses

### 6.2 Privacy Considerations

**GDPR Compliance**:
- Email logs contain personal data (email addresses)
- Retention policy: Delete email logs after 90 days (configurable)
- User can request data deletion (GDPR right to be forgotten)
- Privacy policy discloses email logging and usage

**CAN-SPAM Compliance**:
- Every email includes unsubscribe link
- Unsubscribe processed within 10 business days
- Physical mailing address in footer
- Accurate "From" and "Subject" lines
- Honor user email preferences

### 6.3 Security Threats & Mitigations

| Threat | Mitigation |
|--------|------------|
| **Email Spoofing** | SPF/DKIM/DMARC DNS records |
| **Email Injection** | Validate and sanitize all inputs |
| **Credential Theft** | Store SMTP credentials in environment, use TLS |
| **Spam Complaints** | Honor unsubscribe, respect user preferences |
| **Phishing** | Clear sender identity, no suspicious links |
| **Template Injection** | Escape user content, use safe template engine |

---

## 7. Performance Considerations

### 7.1 Performance Requirements

| Metric | Target | Measurement |
|--------|--------|-------------|
| **Email send latency** | < 2 seconds | P95 |
| **Template rendering** | < 100ms | P95 |
| **SMTP connection** | < 500ms | P95 |
| **Email throughput** | > 100 emails/minute | Load test |
| **Database write** | < 50ms | Email log insert |

### 7.2 Optimization Strategies

**1. SMTP Connection Pooling**:
```python
# Reuse SMTP connections instead of creating new connection per email
smtp_pool = SMTPConnectionPool(
    host=settings.SMTP_HOST,
    port=settings.SMTP_PORT,
    max_connections=10,
    timeout=30
)
```

**2. Async Email Sending**:
```python
# Send emails asynchronously (non-blocking)
async def send_email_async(recipient, template, variables):
    email_log = await create_email_log(recipient, template)
    await smtp_service.send_async(email_log)
    await update_email_log_status(email_log.id, 'sent')
```

**3. Template Caching**:
```python
# Cache compiled Jinja2 templates
template_cache = {}

def get_template(template_name):
    if template_name not in template_cache:
        template_cache[template_name] = jinja_env.get_template(template_name)
    return template_cache[template_name]
```

**4. Batch Email Sending** (Future):
```python
# Send multiple emails in single SMTP session
async def send_batch(email_logs: list):
    async with smtp_pool.connection() as smtp:
        for email_log in email_logs:
            await smtp.send(email_log)
```

---

## 8. Implementation Plan

### 8.1 Phase 1: Database Schema (Day 1, 3 hours)

**Tasks**:
1. Create Alembic migration for `email_logs` table
2. Add indexes and constraints
3. Test migration (upgrade/downgrade)
4. Update `docs/db_datamodel.md`

**Deliverables**:
- Alembic migration file
- Database schema updated
- Documentation updated

---

### 8.2 Phase 2: Email Service Core (Day 1-2, 8 hours)

**Tasks**:
1. Create `EmailService` class with SMTP configuration
2. Implement email sending function
3. Implement retry logic with exponential backoff
4. Add email logging (database writes)
5. Add user preference checking
6. Write unit tests (85%+ coverage)

**Deliverables**:
- `backend/app/services/email_service.py`
- `backend/app/core/config.py` updated (SMTP settings)
- Unit tests passing

---

### 8.3 Phase 3: Email Template Engine (Day 2, 6 hours)

**Tasks**:
1. Set up Jinja2 template engine
2. Create email template directory structure
3. Create base email template (header, footer, styles)
4. Create welcome email template
5. Create password reset email template
6. Create episode complete email template
7. Create episode failed email template
8. Write template tests

**Deliverables**:
- `backend/app/templates/emails/` directory with templates
- HTML and plaintext versions for each template
- Template rendering service
- Template tests passing

---

### 8.4 Phase 4: Admin API Endpoints (Day 3, 4 hours)

**Tasks**:
1. Implement email preview endpoint
2. Implement send test email endpoint
3. Implement email logs list endpoint
4. Add authentication/authorization checks (admin only)
5. Write integration tests

**Deliverables**:
- Admin email endpoints implemented
- Integration tests passing
- API documentation updated

---

### 8.5 Phase 5: Testing & Documentation (Day 3, 3 hours)

**Tasks**:
1. Integration testing (full email workflow)
2. Test SMTP connection with real provider (Postmark/Mailgun)
3. Test email templates in email clients (Gmail, Outlook)
4. Update documentation
5. Create implementation report

**Deliverables**:
- All tests passing
- Email templates tested in real email clients
- Documentation complete
- Implementation report

---

## 9. Dependencies

### 9.1 External Dependencies

**Required Python Packages**:
```bash
pip install jinja2  # Email template engine
pip install aiosmtplib  # Async SMTP client
pip install premailer  # Inline CSS for emails
pip install bleach  # HTML sanitization
```

**SMTP Provider** (choose one):
- **Postmark** (recommended for transactional emails)
- **Mailgun** (good for both transactional and bulk)
- **SendGrid** (popular, feature-rich)
- **AWS SES** (cost-effective for high volume)
- **SMTP Server** (self-hosted, for development)

---

### 9.2 Configuration Requirements

**Environment Variables** (add to `.env`):
```bash
# SMTP Configuration
SMTP_ENABLED=true
SMTP_HOST=smtp.postmarkapp.com
SMTP_PORT=587
SMTP_USERNAME=your-postmark-server-token
SMTP_PASSWORD=your-postmark-server-token
SMTP_USE_TLS=true
SMTP_FROM_EMAIL=noreply@podforger.com
SMTP_FROM_NAME=PodForger

# Email Settings
EMAIL_RETRY_MAX_ATTEMPTS=3
EMAIL_RETRY_DELAY_SECONDS=60  # Initial delay, doubles each retry
EMAIL_LOG_RETENTION_DAYS=90
EMAIL_RATE_LIMIT_PER_USER_PER_DAY=50

# Email Template Settings
EMAIL_TEMPLATE_DIR=backend/app/templates/emails
EMAIL_BASE_URL=https://podforger.com  # For links in emails
EMAIL_UNSUBSCRIBE_BASE_URL=https://podforger.com/unsubscribe

# Company Info (CAN-SPAM compliance)
COMPANY_NAME=PodForger
COMPANY_ADDRESS=123 Main St, San Francisco, CA 94101
```

---

### 9.3 Code Dependencies

**Depends On**:
- Database schema (`users`, `user_preferences` tables must exist)
- FastAPI application structure
- Authentication system (for admin endpoints)

**Blocks**:
- F043-Part2 (Newsletter generation requires email service)
- F043-Part3 (User preferences UI requires email service)

---

## 10. Rollback Plan

### 10.1 Rollback Triggers

**When to rollback**:
- SMTP service causes cascading failures
- Email sending blocks application startup
- Database migration fails
- Critical bug in email service

### 10.2 Rollback Procedure

**Quick Rollback** (Environment Variable):
```bash
# Disable email sending without code deployment
SMTP_ENABLED=false
```

**Database Rollback**:
```bash
# Rollback Alembic migration
alembic downgrade -1
```

**Full Rollback**:
1. Disable email service via environment variable
2. Rollback database migration
3. Remove email service code
4. Redeploy application

### 10.3 Rollback Testing

**Test Scenarios**:
1. Disable email service → verify app still starts
2. Rollback migration → verify database intact
3. SMTP down → verify graceful degradation

---

## 11. Acceptance Criteria

### 11.1 Functional Acceptance

- [ ] `email_logs` table created successfully
- [ ] Email service can send email via SMTP
- [ ] Email templates render correctly (HTML + plaintext)
- [ ] Welcome email can be sent
- [ ] Password reset email can be sent
- [ ] Episode complete email can be sent
- [ ] Episode failed email can be sent
- [ ] Email logs written to database
- [ ] Failed emails retry up to max attempts
- [ ] User preferences respected (don't send if disabled)
- [ ] Unsubscribe link included in all emails
- [ ] Admin can preview email templates
- [ ] Admin can send test emails
- [ ] Admin can view email logs

### 11.2 Technical Acceptance

- [ ] Test coverage ≥ 85%
- [ ] All tests passing (100% pass rate)
- [ ] No linting errors (ruff clean)
- [ ] No type errors (mypy clean)
- [ ] No security issues (bandit clean)
- [ ] SMTP credentials from environment (not hardcoded)
- [ ] Email sending async (non-blocking)
- [ ] SMTP connection pooling implemented
- [ ] Email templates cached
- [ ] `docs/db_datamodel.md` updated
- [ ] `docs/api-design.md` updated

### 11.3 Security Acceptance

- [ ] SMTP uses TLS/SSL
- [ ] SMTP credentials stored securely
- [ ] User input sanitized in templates
- [ ] Unsubscribe link in every email
- [ ] CAN-SPAM compliant footer
- [ ] Email injection attacks prevented
- [ ] No sensitive data in email logs (passwords, tokens)

### 11.4 Performance Acceptance

- [ ] Email send latency < 2 seconds (P95)
- [ ] Template rendering < 100ms (P95)
- [ ] Can send 100+ emails/minute
- [ ] SMTP connection pool efficient
- [ ] Database writes < 50ms

---

## 12. Definition of Done

**Feature F043-Part1 is considered DONE when**:

✅ **Implementation Complete**:
- Database migration applied successfully
- Email service implemented and tested
- Email templates created (welcome, password reset, episode complete, episode failed)
- Admin API endpoints implemented
- All code committed to git

✅ **Testing Complete**:
- Unit tests ≥ 85% coverage
- Integration tests passing
- Email templates tested in Gmail, Outlook, iOS Mail
- SMTP connection tested with real provider

✅ **Documentation Complete**:
- `docs/db_datamodel.md` updated (email_logs table)
- `docs/api-design.md` updated (admin email endpoints)
- Environment variable documentation complete
- Implementation report created

✅ **Quality Gates Passed**:
- All tests passing (pytest)
- No linting errors (ruff)
- No type errors (mypy)
- No security issues (bandit)
- Code review PASSED (if applicable)

✅ **Deployment Ready**:
- SMTP provider configured (Postmark/Mailgun/SendGrid)
- DNS records configured (SPF/DKIM/DMARC)
- Environment variables set
- Migration tested on staging environment

---

## 13. Email Templates

### 13.1 Template Structure

```
backend/app/templates/emails/
├── base.html                   # Base template with header, footer, styles
├── base.txt                    # Base plaintext template
├── welcome/
│   ├── welcome.html           # Welcome email HTML
│   └── welcome.txt            # Welcome email plaintext
├── password_reset/
│   ├── password_reset.html    # Password reset HTML
│   └── password_reset.txt     # Password reset plaintext
├── episode_complete/
│   ├── episode_complete.html  # Episode complete HTML
│   └── episode_complete.txt   # Episode complete plaintext
├── episode_failed/
│   ├── episode_failed.html    # Episode failed HTML
│   └── episode_failed.txt     # Episode failed plaintext
└── partials/
    ├── header.html            # Email header partial
    ├── footer.html            # Email footer partial (with unsubscribe)
    └── button.html            # CTA button partial
```

### 13.2 Template Variables

**All Templates**:
- `base_url` - Base URL for links (https://podforger.com)
- `unsubscribe_url` - Unsubscribe link
- `company_name` - Company name
- `company_address` - Physical address (CAN-SPAM)

**Welcome Email**:
- `user_name` - User's first name
- `verify_email_url` - Email verification link

**Password Reset Email**:
- `user_name` - User's first name
- `reset_password_url` - Password reset link
- `reset_expiry_hours` - Hours until link expires (24)

**Episode Complete Email**:
- `user_name` - User's first name
- `podcast_title` - Podcast title
- `episode_title` - Episode title
- `episode_duration_minutes` - Episode duration
- `episode_url` - Link to episode page
- `audio_url` - Direct audio file link

**Episode Failed Email**:
- `user_name` - User's first name
- `podcast_title` - Podcast title
- `error_message` - User-friendly error description
- `support_url` - Link to support/help

---

**Document End**
