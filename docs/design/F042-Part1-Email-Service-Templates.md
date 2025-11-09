# Design Document: F042-Part1 - Email Notification Service & Templates

**Feature ID**: F042-Part1
**Feature Name**: Email Notification Service & Templates
**Priority**: HIGH
**Effort Estimate**: Medium (2-3 days)
**Dependencies**: None (foundational)
**Phase**: 2 Completion
**Created**: 2025-11-09
**Status**: Planning

---

## 1. Overview

### 1.1 Purpose

Build the foundation for user-facing email notifications by creating an email service that sends notifications when podcast episodes complete generation or encounter errors, with beautiful HTML templates and user preference checking.

### 1.2 Problem Statement

**Current State**:
- `EmailAlertingService` exists but is admin-facing only (system alerts)
- No service for sending emails to podcast creators
- User preferences table has `email_on_episode_complete` and `email_on_episode_error` flags but they're not used
- No email templates for user notifications
- Users have no way to know when their episodes are ready

**Consequences Without User Email Notifications**:
1. **Poor UX**: Users must manually check dashboard to see if episode generation completed
2. **Unused Preferences**: Email preference flags exist but don't do anything
3. **Missed Engagement**: Users may forget about pending episodes
4. **Support Burden**: Users submit support requests asking "is my episode done?"
5. **Low Retention**: Users don't return to platform after requesting episode generation

### 1.3 Goals

**Primary Goals**:
- Create user-facing email notification service (separate from admin alerts)
- Build HTML email templates for success and error notifications
- Check user preferences before sending (respect `email_on_episode_complete` flag)
- Include direct links to listen to completed episodes
- Provide clear error messages and support links for failed episodes

**Secondary Goals**:
- Reuse SMTP configuration from existing `EmailAlertingService`
- Support both HTML and plain text email formats
- Track email sending success/failure for debugging
- Make templates easily customizable
- Ensure emails are mobile-friendly

### 1.4 Non-Goals (Part 2)

- **Worker integration** (Part 2 - trigger emails on episode completion)
- **Task queue integration** (Part 2 - enqueue email tasks)
- **E2E testing** (Part 2 - full episode generation → email flow)
- **Email verification/bounces** (future enhancement)
- **Email analytics** (future enhancement)

### 1.5 Success Criteria

✅ `EmailNotificationService` created with user-specific email methods
✅ HTML templates created for episode_complete and episode_error
✅ Templates include episode metadata, links, and branding
✅ Service checks user preferences before sending
✅ Service handles SMTP failures gracefully
✅ 50+ unit tests with 85%+ coverage
✅ Templates are mobile-responsive
✅ Email sending logged with structlog
✅ SMTP configuration reused from existing service
✅ Service can be easily mocked for testing

---

## 2. Database Changes

### 2.1 New Tables

**No new database tables required.**

**Rationale**: Use existing `user_preferences` table which already has:
- `email_on_episode_complete` (BOOLEAN, default: true)
- `email_on_episode_error` (BOOLEAN, default: true)

### 2.2 Modified Tables

**No database table modifications required.**

### 2.3 Seed Data

**No seed data required** (SMTP configured via environment variables, templates in code).

### 2.4 Migration Required

**No Alembic migration required** (no database schema changes).

---

## 3. API Changes

### 3.1 New Endpoints

**No new API endpoints in Part 1.**

**Rationale**: Email service is internal - called by worker, not exposed via API.

### 3.2 Modified Endpoints

**No API endpoint modifications in Part 1.**

---

## 4. Seed Data Requirements

**Not applicable** (email service uses environment variables for configuration, not database config).

---

## 5. Test Requirements

### 5.1 Test Coverage Target

**Target**: 85%+ test coverage for email notification service and template rendering.

### 5.2 Unit Tests

**File**: `backend/tests/unit/services/test_email_notification_service.py`

**Test Cases** (50+ tests):

#### Email Service Initialization (5 tests)
1. `test_service_initializes_with_default_smtp_config`
2. `test_service_initializes_with_custom_smtp_config`
3. `test_service_logs_initialization_details`
4. `test_service_initializes_with_disabled_emails`
5. `test_service_reuses_smtp_config_from_environment`

#### Episode Complete Email - Preference Checking (10 tests)
6. `test_send_episode_complete_email_checks_user_preferences`
7. `test_send_episode_complete_email_skips_if_preference_disabled`
8. `test_send_episode_complete_email_sends_if_preference_enabled`
9. `test_send_episode_complete_email_handles_missing_preferences`
10. `test_send_episode_complete_email_creates_default_preferences_if_missing`
11. `test_send_episode_complete_email_logs_preference_check`
12. `test_send_episode_complete_email_logs_skipped_if_disabled`
13. `test_send_episode_complete_email_fetches_user_by_id`
14. `test_send_episode_complete_email_handles_nonexistent_user`
15. `test_send_episode_complete_email_handles_nonexistent_episode`

#### Episode Complete Email - Template Rendering (8 tests)
16. `test_episode_complete_email_renders_html_template`
17. `test_episode_complete_email_includes_episode_title`
18. `test_episode_complete_email_includes_podcast_title`
19. `test_episode_complete_email_includes_duration`
20. `test_episode_complete_email_includes_listen_link`
21. `test_episode_complete_email_includes_share_link`
22. `test_episode_complete_email_includes_dashboard_link`
23. `test_episode_complete_email_uses_correct_subject_line`

#### Episode Complete Email - SMTP Sending (7 tests)
24. `test_episode_complete_email_sends_via_smtp`
25. `test_episode_complete_email_uses_correct_from_address`
26. `test_episode_complete_email_uses_user_email_as_to_address`
27. `test_episode_complete_email_includes_both_html_and_text_parts`
28. `test_episode_complete_email_handles_smtp_connection_error`
29. `test_episode_complete_email_handles_smtp_auth_error`
30. `test_episode_complete_email_handles_smtp_timeout`

#### Episode Error Email - Preference Checking (6 tests)
31. `test_send_episode_error_email_checks_user_preferences`
32. `test_send_episode_error_email_skips_if_preference_disabled`
33. `test_send_episode_error_email_sends_if_preference_enabled`
34. `test_send_episode_error_email_uses_episode_error_preference_flag`
35. `test_send_episode_error_email_logs_preference_check`
36. `test_send_episode_error_email_handles_missing_preferences`

#### Episode Error Email - Template Rendering (6 tests)
37. `test_episode_error_email_renders_html_template`
38. `test_episode_error_email_includes_error_message`
39. `test_episode_error_email_includes_failed_stage`
40. `test_episode_error_email_includes_support_link`
41. `test_episode_error_email_includes_retry_instructions`
42. `test_episode_error_email_uses_correct_subject_line`

#### Edge Cases & Error Handling (5 tests)
43. `test_email_service_disabled_returns_success_without_sending`
44. `test_email_service_handles_malformed_email_address`
45. `test_email_service_handles_missing_episode_audio_file`
46. `test_email_service_handles_missing_episode_metadata`
47. `test_email_service_logs_all_email_sending_attempts`

#### Logging & Observability (3 tests)
48. `test_email_service_logs_success_with_structured_logging`
49. `test_email_service_logs_failure_with_error_details`
50. `test_email_service_logs_preference_checks_and_skips`

---

### 5.3 Integration Tests

**File**: `backend/tests/integration/services/test_email_notification_integration.py`

**Test Cases** (10 tests):

#### Database Integration (4 tests)
1. `test_send_episode_complete_email_fetches_user_from_db`
2. `test_send_episode_complete_email_fetches_episode_from_db`
3. `test_send_episode_complete_email_fetches_preferences_from_db`
4. `test_send_episode_complete_email_creates_default_preferences_if_missing`

#### SMTP Integration (Mocked) (3 tests)
5. `test_email_service_connects_to_smtp_server`
6. `test_email_service_authenticates_with_smtp`
7. `test_email_service_sends_email_via_smtp`

#### End-to-End Template Rendering (3 tests)
8. `test_episode_complete_email_full_rendering_with_real_data`
9. `test_episode_error_email_full_rendering_with_real_data`
10. `test_email_templates_render_correctly_with_unicode_characters`

---

### 5.4 Template Tests

**File**: `backend/tests/unit/templates/test_email_templates.py`

**Test Cases** (10 tests):

1. `test_episode_complete_template_exists`
2. `test_episode_error_template_exists`
3. `test_episode_complete_template_has_required_placeholders`
4. `test_episode_error_template_has_required_placeholders`
5. `test_episode_complete_template_renders_without_errors`
6. `test_episode_error_template_renders_without_errors`
7. `test_templates_are_mobile_responsive`
8. `test_templates_include_podforger_branding`
9. `test_templates_include_unsubscribe_instructions`
10. `test_templates_validate_html_syntax`

---

## 6. Email Templates

### 6.1 Template Location

**Directory**: `backend/app/templates/emails/`

**Files**:
- `episode_complete.html` - Success notification template
- `episode_error.html` - Failure notification template
- `base_email.html` - Base template with header/footer (optional)

### 6.2 Episode Complete Template

**Template**: `backend/app/templates/emails/episode_complete.html`

**Template Variables**:
- `{{ user_first_name }}` - User's first name
- `{{ podcast_title }}` - Podcast title
- `{{ episode_title }}` - Episode title
- `{{ episode_number }}` - Episode number
- `{{ audio_duration }}` - Duration formatted (e.g., "15:32")
- `{{ listen_url }}` - Direct link to listen to episode
- `{{ dashboard_url }}` - Link to dashboard
- `{{ share_url }}` - Link to share episode
- `{{ unsubscribe_url }}` - Link to email preferences

**Template Structure**:
```html
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Your Episode is Ready!</title>
    <style>
        /* Mobile-responsive styles */
        @media only screen and (max-width: 600px) {
            .container { width: 100% !important; }
        }
    </style>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; margin: 0; padding: 0;">
    <div class="container" style="max-width: 600px; margin: 0 auto; padding: 20px;">
        <!-- Header -->
        <div style="background: #4A90E2; padding: 20px; text-align: center; border-radius: 8px 8px 0 0;">
            <h1 style="color: white; margin: 0; font-size: 24px;">🎉 Your Episode is Ready!</h1>
        </div>

        <!-- Body -->
        <div style="background: #f9f9f9; padding: 30px; border-radius: 0 0 8px 8px;">
            <p style="font-size: 16px;">Hi {{ user_first_name }},</p>

            <p style="font-size: 16px;">Great news! Your podcast episode has finished generating and is ready to listen.</p>

            <div style="background: white; padding: 20px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #4A90E2;">
                <h2 style="margin-top: 0; color: #4A90E2; font-size: 20px;">{{ podcast_title }}</h2>
                <p style="margin: 5px 0; font-size: 16px;"><strong>Episode {{ episode_number }}:</strong> {{ episode_title }}</p>
                <p style="margin: 5px 0; color: #666; font-size: 14px;">Duration: {{ audio_duration }}</p>
            </div>

            <p style="text-align: center; margin: 30px 0;">
                <a href="{{ listen_url }}" style="display: inline-block; background: #4A90E2; color: white; padding: 15px 30px; text-decoration: none; border-radius: 6px; font-size: 16px; font-weight: bold;">
                    Listen Now
                </a>
            </p>

            <p style="font-size: 14px; color: #666; text-align: center;">
                <a href="{{ share_url }}" style="color: #4A90E2; text-decoration: none;">Share this episode</a> •
                <a href="{{ dashboard_url }}" style="color: #4A90E2; text-decoration: none;">View in Dashboard</a>
            </p>
        </div>

        <!-- Footer -->
        <div style="text-align: center; padding: 20px; color: #999; font-size: 12px;">
            <p>This is an automated notification from PodForger.</p>
            <p>
                <a href="{{ unsubscribe_url }}" style="color: #999; text-decoration: underline;">Email Preferences</a>
            </p>
        </div>
    </div>
</body>
</html>
```

### 6.3 Episode Error Template

**Template**: `backend/app/templates/emails/episode_error.html`

**Template Variables**:
- `{{ user_first_name }}` - User's first name
- `{{ podcast_title }}` - Podcast title
- `{{ episode_title }}` - Episode title (if available)
- `{{ episode_number }}` - Episode number (if available)
- `{{ error_message }}` - Error message
- `{{ failed_stage }}` - Stage where failure occurred
- `{{ support_url }}` - Link to support
- `{{ dashboard_url }}` - Link to dashboard
- `{{ retry_instructions }}` - Instructions to retry
- `{{ unsubscribe_url }}` - Link to email preferences

**Template Structure**:
```html
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Episode Generation Failed</title>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; margin: 0; padding: 0;">
    <div class="container" style="max-width: 600px; margin: 0 auto; padding: 20px;">
        <!-- Header -->
        <div style="background: #E74C3C; padding: 20px; text-align: center; border-radius: 8px 8px 0 0;">
            <h1 style="color: white; margin: 0; font-size: 24px;">Episode Generation Failed</h1>
        </div>

        <!-- Body -->
        <div style="background: #f9f9f9; padding: 30px; border-radius: 0 0 8px 8px;">
            <p style="font-size: 16px;">Hi {{ user_first_name }},</p>

            <p style="font-size: 16px;">We encountered an issue while generating your podcast episode.</p>

            <div style="background: white; padding: 20px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #E74C3C;">
                <h2 style="margin-top: 0; color: #E74C3C; font-size: 20px;">{{ podcast_title }}</h2>
                {% if episode_title %}
                <p style="margin: 5px 0; font-size: 16px;"><strong>Episode {{ episode_number }}:</strong> {{ episode_title }}</p>
                {% endif %}
                <p style="margin: 15px 0 5px 0; font-size: 14px; color: #666;"><strong>Failed Stage:</strong> {{ failed_stage }}</p>
                <p style="margin: 5px 0; font-size: 14px; color: #666;"><strong>Error:</strong> {{ error_message }}</p>
            </div>

            <h3 style="color: #333; font-size: 18px;">What you can do:</h3>
            <ol style="font-size: 14px; color: #666;">
                <li>{{ retry_instructions }}</li>
                <li>Check your podcast settings are correct</li>
                <li>If the problem persists, contact our support team</li>
            </ol>

            <p style="text-align: center; margin: 30px 0;">
                <a href="{{ dashboard_url }}" style="display: inline-block; background: #4A90E2; color: white; padding: 15px 30px; text-decoration: none; border-radius: 6px; font-size: 16px; font-weight: bold;">
                    Go to Dashboard
                </a>
            </p>

            <p style="font-size: 14px; color: #666; text-align: center;">
                <a href="{{ support_url }}" style="color: #4A90E2; text-decoration: none;">Contact Support</a>
            </p>
        </div>

        <!-- Footer -->
        <div style="text-align: center; padding: 20px; color: #999; font-size: 12px;">
            <p>This is an automated notification from PodForger.</p>
            <p>
                <a href="{{ unsubscribe_url }}" style="color: #999; text-decoration: underline;">Email Preferences</a>
            </p>
        </div>
    </div>
</body>
</html>
```

---

## 7. Service Architecture

### 7.1 EmailNotificationService

**File**: `backend/app/services/email_notification_service.py`

**Class**: `EmailNotificationService`

**Dependencies**:
- `sqlalchemy.ext.asyncio.AsyncSession` - Database session
- `aiosmtplib.SMTP` - Async SMTP client
- `jinja2.Template` - Template rendering
- `structlog` - Structured logging
- Models: `User`, `UserPreference`, `Episode`, `Podcast`

**Configuration** (from environment variables):
- `ENABLE_USER_EMAIL_NOTIFICATIONS` - Enable/disable user emails (default: true)
- `SMTP_HOST` - SMTP server (default: localhost)
- `SMTP_PORT` - SMTP port (default: 587)
- `SMTP_USERNAME` - SMTP auth username
- `SMTP_PASSWORD` - SMTP auth password
- `FROM_EMAIL` - Sender email (default: noreply@podforger.com)
- `DASHBOARD_BASE_URL` - Dashboard URL for links (default: http://localhost:3000)

**Methods**:

```python
class EmailNotificationService:
    """Service for sending email notifications to podcast creators"""

    def __init__(
        self,
        db_session: AsyncSession,
        enabled: Optional[bool] = None,
        smtp_host: Optional[str] = None,
        smtp_port: Optional[int] = None,
        smtp_username: Optional[str] = None,
        smtp_password: Optional[str] = None,
        from_email: Optional[str] = None,
        dashboard_base_url: Optional[str] = None,
    ):
        """
        Initialize Email Notification Service.

        Args:
            db_session: Database session for fetching user/episode data
            enabled: Whether user email notifications are enabled
            smtp_host: SMTP server hostname
            smtp_port: SMTP server port
            smtp_username: SMTP authentication username
            smtp_password: SMTP authentication password
            from_email: Sender email address
            dashboard_base_url: Base URL for dashboard links
        """

    async def send_episode_complete_email(
        self,
        user_id: int,
        episode_id: int,
    ) -> bool:
        """
        Send email notification when episode generation completes.

        Checks user preferences before sending. If user has disabled
        episode complete notifications, email is skipped.

        Args:
            user_id: User ID (podcast owner)
            episode_id: Episode ID that completed

        Returns:
            bool: True if email sent or disabled, False if failed

        Raises:
            ValueError: If user or episode not found

        Example:
            >>> service = EmailNotificationService(db_session)
            >>> success = await service.send_episode_complete_email(
            ...     user_id=123,
            ...     episode_id=456,
            ... )
        """

    async def send_episode_error_email(
        self,
        user_id: int,
        episode_id: int,
        error_message: str,
        failed_stage: str,
    ) -> bool:
        """
        Send email notification when episode generation fails.

        Checks user preferences before sending. If user has disabled
        episode error notifications, email is skipped.

        Args:
            user_id: User ID (podcast owner)
            episode_id: Episode ID that failed
            error_message: Error message describing the failure
            failed_stage: Stage where generation failed

        Returns:
            bool: True if email sent or disabled, False if failed

        Raises:
            ValueError: If user or episode not found

        Example:
            >>> service = EmailNotificationService(db_session)
            >>> success = await service.send_episode_error_email(
            ...     user_id=123,
            ...     episode_id=456,
            ...     error_message="LLM API timeout",
            ...     failed_stage="script_generation",
            ... )
        """

    async def _check_user_preferences(
        self,
        user_id: int,
        preference_key: str,
    ) -> bool:
        """
        Check if user has enabled email notifications for given type.

        Args:
            user_id: User ID
            preference_key: Preference key ('email_on_episode_complete' or 'email_on_episode_error')

        Returns:
            bool: True if preference enabled (or missing), False if disabled
        """

    async def _get_user_and_episode_data(
        self,
        user_id: int,
        episode_id: int,
    ) -> tuple[User, Episode, Podcast]:
        """
        Fetch user, episode, and podcast data from database.

        Args:
            user_id: User ID
            episode_id: Episode ID

        Returns:
            tuple: (User, Episode, Podcast)

        Raises:
            ValueError: If user or episode not found
        """

    def _render_template(
        self,
        template_name: str,
        context: dict,
    ) -> tuple[str, str]:
        """
        Render email template (HTML and text versions).

        Args:
            template_name: Template file name
            context: Template variables

        Returns:
            tuple: (html_body, text_body)
        """

    async def _send_email(
        self,
        to_email: str,
        subject: str,
        html_body: str,
        text_body: str,
    ) -> bool:
        """
        Send email via SMTP.

        Args:
            to_email: Recipient email address
            subject: Email subject line
            html_body: HTML email body
            text_body: Plain text email body

        Returns:
            bool: True if sent successfully, False otherwise
        """
```

---

## 8. Implementation Files

### 8.1 New Files

**Service**:
- `backend/app/services/email_notification_service.py` - Email notification service

**Templates**:
- `backend/app/templates/emails/episode_complete.html` - Success email template
- `backend/app/templates/emails/episode_error.html` - Error email template

**Tests**:
- `backend/tests/unit/services/test_email_notification_service.py` - Unit tests (50 tests)
- `backend/tests/integration/services/test_email_notification_integration.py` - Integration tests (10 tests)
- `backend/tests/unit/templates/test_email_templates.py` - Template tests (10 tests)

**Total New Files**: 7 files

### 8.2 Modified Files

**Configuration** (if needed):
- `backend/app/core/config.py` - Add email notification settings

**Models** (no changes - existing models sufficient):
- Uses existing `User`, `UserPreference`, `Episode`, `Podcast` models

---

## 9. Configuration

### 9.1 Environment Variables

Add to `.env` file:

```bash
# Email Notification Settings (User-facing)
ENABLE_USER_EMAIL_NOTIFICATIONS=true
FROM_EMAIL=noreply@podforger.com
DASHBOARD_BASE_URL=http://localhost:3000

# SMTP Settings (Reused from existing EmailAlertingService)
SMTP_HOST=localhost
SMTP_PORT=587
SMTP_USERNAME=your_smtp_username
SMTP_PASSWORD=your_smtp_password
```

### 9.2 Development vs Production

**Development**:
- Use local SMTP server or Mailhog for testing
- `ENABLE_USER_EMAIL_NOTIFICATIONS=false` (to avoid sending real emails during dev)

**Production**:
- Use production SMTP provider (Postmark, Mailgun, SendGrid)
- `ENABLE_USER_EMAIL_NOTIFICATIONS=true`
- Configure proper `FROM_EMAIL` and `DASHBOARD_BASE_URL`

---

## 10. Security Considerations

### 10.1 Email Content Security

- **No user-generated content in templates** (only podcast/episode titles from database)
- **HTML sanitization** (Jinja2 auto-escapes variables)
- **No executable content** (no JavaScript in emails)

### 10.2 Privacy & Preferences

- **Respect user preferences** (check `email_on_episode_complete` before sending)
- **Provide unsubscribe link** (link to email preferences page)
- **No tracking pixels** (respect user privacy)

### 10.3 SMTP Security

- **Use TLS** (SMTP over TLS on port 587)
- **Store credentials securely** (environment variables, never in code)
- **Rate limiting** (prevent email spam if service compromised)

---

## 11. Logging & Observability

### 11.1 Structured Logging

Use `structlog` for all logging:

```python
logger.info(
    "episode_complete_email_sent",
    user_id=user_id,
    episode_id=episode_id,
    to_email=user.email,
    preference_checked=True,
    smtp_success=True,
)

logger.warning(
    "episode_complete_email_skipped",
    user_id=user_id,
    episode_id=episode_id,
    reason="User preference disabled",
)

logger.error(
    "episode_complete_email_failed",
    user_id=user_id,
    episode_id=episode_id,
    error=str(e),
    smtp_host=smtp_host,
)
```

### 11.2 Metrics (Future)

Track metrics for monitoring:
- Email send success rate
- Email send failures (by error type)
- Preference opt-out rate
- Template rendering time

---

## 12. Testing Strategy

### 12.1 Unit Test Strategy

**Approach**: Test service methods in isolation with mocked dependencies

**Mocks**:
- Database session (mock user/episode/preference queries)
- SMTP client (mock email sending)
- Template renderer (mock template loading)

**Coverage**:
- Preference checking logic (enabled/disabled/missing)
- Template rendering (variables, formatting)
- SMTP sending (success/failure/timeout)
- Error handling (missing user, missing episode)

### 12.2 Integration Test Strategy

**Approach**: Test service with real database, mocked SMTP

**Database**:
- Use test database with real User, Episode, Podcast records
- Test preference creation/fetching
- Test user/episode data fetching

**SMTP**:
- Mock SMTP to avoid sending real emails
- Verify SMTP called with correct parameters

### 12.3 Template Test Strategy

**Approach**: Test templates render correctly with various data

**Tests**:
- Template file exists
- Template has required placeholders
- Template renders without errors
- Template is mobile-responsive (HTML structure check)
- Template includes unsubscribe link

---

## 13. Rollout Plan

### Phase 1: Service Implementation (Part 1 - This Document)
1. Create `EmailNotificationService` with all methods
2. Create HTML email templates
3. Write 50+ unit tests
4. Write 10+ integration tests
5. Write 10+ template tests
6. Achieve 85%+ test coverage

### Phase 2: Worker Integration (Part 2 - Next Document)
1. Integrate service into episode generation worker
2. Trigger email on episode completion
3. Enqueue email tasks via task queue
4. Write E2E tests
5. Test in staging environment

---

## 14. Future Enhancements (Out of Scope)

### 14.1 Email Verification
- Track email bounces (undeliverable emails)
- Mark email addresses as invalid after bounces
- Require email re-verification for bounced addresses

### 14.2 Email Analytics
- Track email open rates (via tracking pixel)
- Track link click rates (via tracking redirects)
- Dashboard for email engagement metrics

### 14.3 Additional Notification Types
- Weekly episode digest email
- Podcast invitation emails
- Collaborative podcast notifications
- System maintenance notifications

### 14.4 Template Customization
- Allow users to customize email templates (pro tier)
- Brand emails with custom logos/colors
- Multi-language email templates

---

## 15. Acceptance Criteria

### 15.1 Functional Requirements

✅ `EmailNotificationService` class created with complete implementation
✅ `send_episode_complete_email()` method works correctly
✅ `send_episode_error_email()` method works correctly
✅ User preferences checked before sending (respect opt-out)
✅ Email templates render with correct data
✅ SMTP sending works (with proper error handling)
✅ Service can be disabled via environment variable

### 15.2 Test Requirements

✅ 50+ unit tests written and passing
✅ 10+ integration tests written and passing
✅ 10+ template tests written and passing
✅ Test coverage ≥ 85%
✅ All tests follow TDD (written before implementation)
✅ Tests cover happy path, error cases, and edge cases

### 15.3 Code Quality Requirements

✅ Code follows PodForger coding guidelines (CLAUDE.md)
✅ All functions have Google-style docstrings
✅ Type hints on all function parameters and returns
✅ Structured logging with structlog
✅ No linting errors (ruff check passes)
✅ No type errors (mypy passes)
✅ No security issues (bandit scan clean)

### 15.4 Documentation Requirements

✅ Service methods documented with docstrings
✅ Template variables documented
✅ Configuration documented (environment variables)
✅ Example usage provided in docstrings
✅ Implementation report generated

---

## 16. Risks & Mitigations

### Risk 1: SMTP Provider Failures
**Impact**: Emails not delivered
**Mitigation**:
- Graceful error handling (don't block episode completion)
- Log failures for debugging
- Part 2 will add retry logic via task queue

### Risk 2: Template Rendering Errors
**Impact**: Email send fails
**Mitigation**:
- Comprehensive template tests
- Validate all required variables present
- Fallback to plain text if HTML rendering fails

### Risk 3: Missing User Preferences
**Impact**: Uncertain whether to send email
**Mitigation**:
- Default to sending email (opt-out model)
- Create default preferences if missing
- Log when defaults are used

### Risk 4: Large Email Volume
**Impact**: SMTP rate limiting
**Mitigation**:
- Part 2 will add task queue with rate limiting
- Use reliable SMTP provider (Postmark/Mailgun)
- Monitor email send rates

---

## 17. Related Documentation

- **Part 2 Design**: `docs/design/F042-Part2-Worker-Integration-E2E.md` (depends on this)
- **Database Schema**: `docs/db_datamodel.md` (user_preferences table)
- **Existing Email Service**: `backend/app/services/email_alerting.py` (admin alerts)
- **User Preferences**: `backend/app/models/user_preference.py`
- **Coding Guidelines**: `CLAUDE.md`

---

**Document End**
