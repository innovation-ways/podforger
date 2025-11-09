# Design Document: F043-Part2 - Weekly Newsletter Generation & Delivery

**Feature ID**: F043-Part2
**Feature Name**: Weekly Newsletter Generation & Delivery
**Parent Feature**: F043 - Email Newsletter System
**Priority**: HIGH
**Effort Estimate**: Medium (2-3 days)
**Dependencies**: F043-Part1 (Email Infrastructure must be complete)
**Phase**: Phase 2 Completion
**Created**: 2025-11-09
**Status**: Planning

---

## 1. Overview

### 1.1 Purpose

Implement automatic weekly newsletter generation and delivery to engaged users, showcasing new episodes from their subscribed podcasts to drive re-engagement and increase listen rates.

### 1.2 Problem Statement

**Current State** (After Part 1):
- Email infrastructure exists (SMTP service, templates, email_logs)
- Users can receive transactional emails (welcome, password reset, episode complete)
- NO automated weekly digest email
- Users don't know about new episodes from podcasts they follow
- Low re-engagement after initial signup

**Consequences Without Weekly Newsletter**:
1. **Low Engagement**: Users forget about PodForger after initial excitement
2. **Missed Episodes**: Users don't discover new episodes from their subscribed podcasts
3. **No Re-engagement Loop**: No automated touch point to bring users back
4. **Low Listen Rates**: Episodes generated but not listened to
5. **Churn Risk**: Inactive users likely to churn

### 1.3 Goals

**Primary Goals**:
- Automatically generate weekly newsletter for users with new episodes
- Aggregate new episodes from user's subscribed podcasts (last 7 days)
- Send newsletter every Monday at 9:00 AM user's local time (configurable)
- Respect user preferences (skip if `email_weekly_digest` disabled)
- Track newsletter delivery and open rates
- Retry failed deliveries

**Secondary Goals**:
- Include podcast cover images in newsletter
- Group episodes by podcast
- Include episode duration and publish date
- Direct links to listen to episodes
- Unsubscribe link (CAN-SPAM compliance)
- Track email opens via tracking pixel (optional)

### 1.4 Non-Goals

- **User preference UI** (Part 3)
- **Email analytics dashboard** (future feature)
- **A/B testing** (future feature)
- **Personalized recommendations** (future feature - use ML to suggest episodes)
- **Multiple newsletter frequencies** (daily, monthly) - only weekly for MVP

### 1.5 Success Criteria

✅ Weekly newsletter sent every Monday at 9:00 AM
✅ Newsletter includes all new episodes from last 7 days
✅ Episodes grouped by podcast with cover images
✅ User preference `email_weekly_digest` respected
✅ Newsletter template renders correctly in Gmail, Outlook, iOS Mail
✅ Delivery tracked in `email_logs` table
✅ Failed deliveries retried (up to 3 attempts)
✅ Newsletter includes unsubscribe link
✅ Scheduled task runs via cron (integration with `scheduled_tasks` table)
✅ Test coverage ≥ 85%
✅ Newsletter generation < 5 seconds per user (for users with 100+ episodes)

---

## 2. Database Changes

### 2.1 New Tables

**No new tables required.**

Uses existing tables:
- `email_logs` (Part 1) - tracks newsletter delivery
- `scheduled_tasks` - cron job for weekly newsletter generation
- `user_preferences` - checks `email_weekly_digest` flag
- `episodes` - fetches new episodes from last 7 days
- `podcasts` - gets podcast metadata
- `users` - gets user email and name

---

### 2.2 Modified Tables

**No table modifications required.**

All necessary columns already exist.

---

### 2.3 Seed Data

**No seed data required** (scheduled task created via code, not seed data).

---

### 2.4 Migration Required

**No Alembic migration required** (no database schema changes).

---

## 3. API Changes

### 3.1 New Endpoints

#### POST /api/v1/admin/newsletters/send-weekly-digest

**Purpose**: Manually trigger weekly newsletter generation (admin/testing only).

**Authentication**: Admin only

**Request**:
```json
{
  "user_id": 123,
  "dry_run": false
}
```

**Request Fields**:
- `user_id` (optional): Send to specific user (for testing). If omitted, sends to all eligible users.
- `dry_run` (optional, default: false): If true, generates newsletter but doesn't send (preview only).

**Response** (202):
```json
{
  "job_id": "newsletter_job_abc123",
  "users_queued": 1500,
  "estimated_completion": "2025-11-09T10:30:00Z",
  "message": "Newsletter generation queued for 1500 users"
}
```

**Error Responses**:
- 400: Invalid request
- 403: Not admin
- 500: Newsletter service error

---

#### GET /api/v1/admin/newsletters/preview

**Purpose**: Preview newsletter for a specific user (admin/testing only).

**Authentication**: Admin only

**Query Parameters**:
- `user_id` (required): User ID to generate preview for

**Response** (200):
```json
{
  "user_id": 123,
  "user_name": "John Doe",
  "episode_count": 5,
  "newsletter_html": "<html>...</html>",
  "newsletter_plaintext": "Hello John...",
  "subject": "Your Weekly Podcast Digest - 5 New Episodes"
}
```

**Error Responses**:
- 400: Missing user_id
- 403: Not admin
- 404: User not found or no new episodes

---

### 3.2 Modified Endpoints

**No existing endpoints modified.**

---

## 4. Seed Data Requirements

**Not applicable.**

---

## 5. Test Requirements

### 5.1 Test Coverage Target

**Target**: 85%+ test coverage for newsletter generation service.

---

### 5.2 Unit Tests

**File**: `backend/tests/unit/services/test_newsletter_service.py`

**Test Cases** (30+ tests):

**1. Newsletter Content Generation**:
- `test_fetches_new_episodes_from_last_7_days`
- `test_groups_episodes_by_podcast`
- `test_sorts_episodes_by_publish_date_desc`
- `test_includes_podcast_cover_images`
- `test_includes_episode_metadata` (title, duration, publish date)
- `test_generates_html_newsletter`
- `test_generates_plaintext_newsletter`
- `test_includes_unsubscribe_link`

**2. User Eligibility**:
- `test_includes_users_with_email_weekly_digest_enabled`
- `test_skips_users_with_email_weekly_digest_disabled`
- `test_skips_users_with_no_new_episodes`
- `test_skips_users_with_no_subscribed_podcasts`
- `test_includes_users_with_at_least_one_new_episode`

**3. Episode Filtering**:
- `test_filters_episodes_from_last_7_days`
- `test_excludes_episodes_older_than_7_days`
- `test_includes_only_completed_episodes` (status='completed')
- `test_excludes_failed_episodes` (status='failed')
- `test_respects_podcast_public_private_status`

**4. Scheduled Task Integration**:
- `test_scheduled_task_created_on_app_startup`
- `test_scheduled_task_runs_every_monday_9am`
- `test_scheduled_task_uses_correct_cron_expression`
- `test_scheduled_task_handles_worker_restart`

**5. Email Delivery**:
- `test_sends_newsletter_via_email_service`
- `test_creates_email_log_record`
- `test_retries_failed_deliveries`
- `test_respects_email_rate_limits`

**6. Error Handling**:
- `test_handles_missing_podcast_cover_image`
- `test_handles_missing_episode_metadata`
- `test_handles_email_service_errors`
- `test_handles_database_errors`

**7. Edge Cases**:
- `test_handles_user_with_100_plus_new_episodes` (pagination)
- `test_handles_user_with_no_email_address`
- `test_handles_invalid_email_addresses`
- `test_handles_unicode_in_episode_titles`

---

### 5.3 Integration Tests

**File**: `backend/tests/integration/test_newsletter_workflow.py`

**Test Cases** (15+ tests):

1. `test_full_newsletter_generation_workflow`
2. `test_scheduled_task_triggers_newsletter_generation`
3. `test_newsletter_sent_to_eligible_users_only`
4. `test_newsletter_includes_all_new_episodes`
5. `test_newsletter_respects_user_preferences`
6. `test_newsletter_delivery_logged_in_email_logs`
7. `test_failed_newsletters_retried`
8. `test_admin_can_manually_trigger_newsletter`
9. `test_admin_can_preview_newsletter`
10. `test_newsletter_sends_to_1000_users_concurrently`
11. `test_newsletter_generation_performance` (< 5s per user)
12. `test_newsletter_includes_unsubscribe_link`
13. `test_newsletter_html_renders_in_email_clients`
14. `test_dry_run_generates_but_doesnt_send`
15. `test_handles_concurrent_newsletter_generation`

---

## 6. Security Considerations

### 6.1 Newsletter Security

✅ **User Privacy**: Newsletter shows only user's own subscribed podcasts
✅ **Email Privacy**: BCC all recipients (don't expose email addresses)
✅ **Unsubscribe**: One-click unsubscribe link in every newsletter
✅ **Rate Limiting**: Limit newsletters sent per minute (prevent spam)
✅ **Authorization**: Only admins can manually trigger newsletters
✅ **Data Minimization**: Newsletter doesn't include sensitive user data

### 6.2 CAN-SPAM Compliance

**Requirements**:
- Every newsletter has unsubscribe link
- Unsubscribe processed within 10 business days
- Physical mailing address in footer
- Accurate "From" line (PodForger <noreply@podforger.com>)
- Accurate subject line ("Your Weekly Podcast Digest - N New Episodes")
- Clear identification as advertisement (if applicable)

### 6.3 GDPR Compliance

**Requirements**:
- User must opt-in to weekly digest (default: false in `user_preferences`)
- Newsletter logs stored for max 90 days
- User can request data deletion (GDPR right to be forgotten)
- Privacy policy discloses email tracking (if pixel used)

---

## 7. Performance Considerations

### 7.1 Performance Requirements

| Metric | Target | Measurement |
|--------|--------|-------------|
| **Newsletter generation per user** | < 5 seconds | P95 |
| **Database query for episodes** | < 500ms | P95 |
| **Template rendering** | < 200ms | P95 |
| **Email sending** | < 2 seconds | P95 |
| **Throughput** | 100 newsletters/minute | Load test |
| **Total job duration** (10K users) | < 3 hours | End-to-end |

### 7.2 Optimization Strategies

**1. Batch Processing**:
```python
# Process users in batches to avoid overwhelming database
async def send_weekly_newsletters():
    batch_size = 100
    users = await get_eligible_users()

    for i in range(0, len(users), batch_size):
        batch = users[i:i+batch_size]
        await asyncio.gather(*[send_newsletter(user) for user in batch])
        await asyncio.sleep(1)  # Rate limiting
```

**2. Database Query Optimization**:
```python
# Single query to fetch all new episodes for user
async def get_new_episodes_for_user(user_id: int) -> list:
    query = (
        select(Episode)
        .join(Podcast)
        .where(
            Podcast.user_id == user_id,
            Episode.status == 'completed',
            Episode.created_at >= datetime.utcnow() - timedelta(days=7)
        )
        .order_by(Episode.created_at.desc())
        .limit(100)  # Cap at 100 episodes per newsletter
    )
    result = await db.execute(query)
    return result.scalars().all()
```

**3. Template Caching**:
```python
# Cache compiled newsletter template
newsletter_template = jinja_env.get_template('weekly_digest.html')
```

**4. Async Email Sending**:
```python
# Send emails asynchronously
await email_service.send_email_async(recipient, template, variables)
```

---

## 8. Implementation Plan

### 8.1 Phase 1: Newsletter Service Core (Day 1, 6 hours)

**Tasks**:
1. Create `NewsletterService` class
2. Implement episode fetching logic (last 7 days)
3. Implement user eligibility checking
4. Implement newsletter content generation
5. Write unit tests (85%+ coverage)

**Deliverables**:
- `backend/app/services/newsletter_service.py`
- Unit tests passing

---

### 8.2 Phase 2: Email Template (Day 1-2, 4 hours)

**Tasks**:
1. Create `weekly_digest.html` template
2. Create `weekly_digest.txt` plaintext template
3. Add podcast cover image support
4. Add episode metadata (duration, publish date)
5. Add unsubscribe link
6. Test template in email clients (Gmail, Outlook, iOS Mail)

**Deliverables**:
- `backend/app/templates/emails/weekly_digest/` templates
- Template tests passing

---

### 8.3 Phase 3: Scheduled Task Integration (Day 2, 4 hours)

**Tasks**:
1. Create scheduled task for weekly newsletter
2. Configure cron expression (every Monday 9:00 AM)
3. Integrate with `scheduled_tasks` table
4. Test task execution
5. Add retry logic for failed tasks

**Deliverables**:
- Scheduled task registered in database
- Task runs automatically every Monday

---

### 8.4 Phase 4: Admin API Endpoints (Day 2-3, 4 hours)

**Tasks**:
1. Implement manual trigger endpoint
2. Implement preview endpoint
3. Add admin authentication
4. Write integration tests

**Deliverables**:
- Admin endpoints implemented
- Integration tests passing

---

### 8.5 Phase 5: Testing & Optimization (Day 3, 6 hours)

**Tasks**:
1. Integration testing (full workflow)
2. Performance testing (10K users)
3. Load testing (100 newsletters/minute)
4. Email client testing (Gmail, Outlook, iOS Mail)
5. Update documentation

**Deliverables**:
- All tests passing
- Performance requirements met
- Documentation complete
- Implementation report

---

## 9. Dependencies

### 9.1 Internal Dependencies

**Depends On (MUST BE COMPLETE FIRST)**:
- F043-Part1 (Email Infrastructure) - email service, templates, email_logs table

**Uses Existing Systems**:
- `scheduled_tasks` table and worker (for cron jobs)
- `user_preferences` table (for email_weekly_digest flag)
- `episodes` table (for fetching new episodes)
- `podcasts` table (for podcast metadata)
- `users` table (for user email and name)

---

### 9.2 External Dependencies

**No new external dependencies required.**

Uses packages from Part 1:
- `jinja2` (template engine)
- `aiosmtplib` (email sending)
- `premailer` (inline CSS for emails)

---

### 9.3 Configuration Requirements

**Environment Variables** (add to `.env`):
```bash
# Newsletter Configuration
NEWSLETTER_ENABLED=true
NEWSLETTER_SEND_DAY=1  # 1=Monday, 7=Sunday (ISO 8601)
NEWSLETTER_SEND_HOUR=9  # 9 AM
NEWSLETTER_SEND_MINUTE=0
NEWSLETTER_MAX_EPISODES_PER_USER=100
NEWSLETTER_LOOKBACK_DAYS=7

# Email Rate Limiting
NEWSLETTER_BATCH_SIZE=100  # Users per batch
NEWSLETTER_BATCH_DELAY_SECONDS=1  # Delay between batches
NEWSLETTER_MAX_PER_MINUTE=100  # Max emails per minute
```

---

## 10. Rollback Plan

### 10.1 Rollback Triggers

**When to rollback**:
- Newsletter generation causes database performance issues
- Email service overwhelmed (too many emails queued)
- Newsletter template broken in major email clients
- Users complaining about spam
- Critical bug in newsletter logic

### 10.2 Rollback Procedure

**Quick Rollback** (Environment Variable):
```bash
# Disable newsletter generation without code deployment
NEWSLETTER_ENABLED=false
```

**Disable Scheduled Task**:
```bash
# Disable scheduled task in database
UPDATE scheduled_tasks SET is_active = FALSE WHERE task_name = 'send_weekly_newsletters';
```

**Full Rollback**:
1. Disable newsletter via environment variable
2. Disable scheduled task in database
3. Redeploy application
4. Keep email infrastructure (Part 1) intact

### 10.3 Rollback Testing

**Test Scenarios**:
1. Disable newsletter → verify task doesn't run
2. Disable scheduled task → verify no emails sent
3. Revert to previous deployment → verify functionality

---

## 11. Acceptance Criteria

### 11.1 Functional Acceptance

- [ ] Newsletter sent every Monday at 9:00 AM
- [ ] Newsletter includes all new episodes from last 7 days
- [ ] Episodes grouped by podcast with cover images
- [ ] Episodes sorted by publish date (newest first)
- [ ] Newsletter includes episode metadata (title, duration, publish date)
- [ ] Newsletter includes direct links to episodes
- [ ] Newsletter includes unsubscribe link
- [ ] User preference `email_weekly_digest` respected
- [ ] Users with no new episodes don't receive newsletter
- [ ] Newsletter renders correctly in Gmail, Outlook, iOS Mail
- [ ] Admin can manually trigger newsletter generation
- [ ] Admin can preview newsletter for specific user
- [ ] Failed deliveries retried up to 3 times

### 11.2 Technical Acceptance

- [ ] Test coverage ≥ 85%
- [ ] All tests passing (100% pass rate)
- [ ] No linting errors (ruff clean)
- [ ] No type errors (mypy clean)
- [ ] No security issues (bandit clean)
- [ ] Newsletter generation < 5 seconds per user (P95)
- [ ] Database query < 500ms per user (P95)
- [ ] Can handle 100+ newsletters per minute
- [ ] Scheduled task registered in database
- [ ] Scheduled task runs via cron worker
- [ ] Documentation updated

### 11.3 User Experience Acceptance

- [ ] Newsletter subject clear ("Your Weekly Podcast Digest - N New Episodes")
- [ ] Newsletter easy to read (good typography, spacing)
- [ ] Podcast cover images load correctly
- [ ] Episode links work (click → listen)
- [ ] Unsubscribe link works (one-click)
- [ ] Newsletter not marked as spam (Gmail, Outlook)
- [ ] Newsletter mobile-friendly (responsive design)

---

## 12. Definition of Done

**Feature F043-Part2 is considered DONE when**:

✅ **Implementation Complete**:
- Newsletter service implemented and tested
- Email template created (HTML + plaintext)
- Scheduled task integrated
- Admin API endpoints implemented
- All code committed to git

✅ **Testing Complete**:
- Unit tests ≥ 85% coverage
- Integration tests passing
- Performance tests passing (< 5s per user, 100 emails/min)
- Newsletter tested in Gmail, Outlook, iOS Mail

✅ **Documentation Complete**:
- `docs/api-design.md` updated (admin newsletter endpoints)
- Environment variable documentation complete
- Implementation report created

✅ **Quality Gates Passed**:
- All tests passing (pytest)
- No linting errors (ruff)
- No type errors (mypy)
- No security issues (bandit)
- Code review PASSED

✅ **Deployment Ready**:
- Scheduled task registered in production database
- Environment variables configured
- Newsletter tested with real users (staging)
- Monitoring in place (email delivery metrics)

---

## 13. Newsletter Template Structure

### 13.1 Newsletter Content Layout

```
+-------------------------------------------+
| PodForger Logo                            |
+-------------------------------------------+
| Hello [User Name]!                        |
| You have [N] new episodes this week.      |
+-------------------------------------------+

+-------------------------------------------+
| [Podcast Cover]  Podcast Title            |
|                  Episode 1 Title          |
|                  [15 min] • Nov 9, 2025   |
|                  [Listen Now Button]      |
+-------------------------------------------+
| [Podcast Cover]  Podcast Title            |
|                  Episode 2 Title          |
|                  [20 min] • Nov 8, 2025   |
|                  [Listen Now Button]      |
+-------------------------------------------+

+-------------------------------------------+
| Footer:                                   |
| - Unsubscribe link                        |
| - Company address                         |
| - Privacy policy link                     |
+-------------------------------------------+
```

### 13.2 Template Variables

**Newsletter Template Variables**:
- `user_name` - User's first name
- `episode_count` - Total new episodes
- `podcasts` - List of podcast objects with episodes:
  ```python
  [
    {
      "podcast_id": 1,
      "podcast_title": "Tech Daily",
      "podcast_cover_url": "https://cdn.podforger.com/covers/1.jpg",
      "episodes": [
        {
          "episode_id": 101,
          "title": "AI News - Nov 9",
          "duration_minutes": 15,
          "publish_date": "2025-11-09",
          "audio_url": "https://podforger.com/episodes/101"
        }
      ]
    }
  ]
  ```
- `base_url` - Base URL for links
- `unsubscribe_url` - Unsubscribe link
- `company_name` - Company name
- `company_address` - Physical address

---

**Document End**
