# Integration Test Creation - Agent Prompts

This document contains prompts for 4 AI agents to create missing integration tests for PodForger.

**Total Tests to Create:** ~48 integration test files
**Estimated Time per Agent:** 2-4 hours

---

## Agent 1: Business & Payments (CRITICAL)

**Scope:** Billing, payments, subscriptions, pricing - the revenue-critical services

**Files to Create:** 8 test files

```
You are tasked with creating integration tests for PodForger's billing and payment systems. This is CRITICAL priority work.

## Context
- Project: PodForger - AI podcast generation platform
- Location: /mnt/c/dev/podforger/backend
- Test Location: tests/integration/services/ and tests/integration/api/
- Framework: pytest with pytest-asyncio, FastAPI TestClient
- Database: PostgreSQL with async SQLAlchemy

## Your Tasks

Create the following integration test files:

### Services (tests/integration/services/)

1. **test_billing_service.py**
   - Source: app/services/billing_service.py
   - Test: Invoice generation, billing calculations, billing history
   - Coverage: calculate_usage_cost, generate_invoice, get_billing_history

2. **test_stripe_service.py**
   - Source: app/services/stripe_service.py
   - Test: Stripe customer creation, subscription management, webhook handling
   - Mock: Stripe API calls using unittest.mock
   - Coverage: create_customer, create_subscription, handle_webhook, cancel_subscription

3. **test_subscription_service.py**
   - Source: app/services/subscription_service.py
   - Test: User subscription lifecycle, plan upgrades/downgrades
   - Coverage: create_subscription, update_subscription, cancel_subscription, check_subscription_status

4. **test_pricing_service.py**
   - Source: app/services/pricing_service.py
   - Test: Dynamic pricing calculations, tier pricing, discount application
   - Coverage: calculate_price, apply_discount, get_tier_pricing, get_annual_discount

5. **test_minute_package_service.py**
   - Source: app/services/minute_package_service.py
   - Test: Credit package purchases, minute allocation, balance tracking
   - Coverage: purchase_package, allocate_minutes, get_balance, consume_minutes

### API Endpoints (tests/integration/api/)

6. **test_billing_api.py**
   - Source: app/api/v1/billing.py
   - Test: All billing endpoints with authentication
   - Coverage: GET /billing/invoices, GET /billing/usage, POST /billing/payment-method

### Related API Enhancements

7. **test_packages_api.py** (enhance existing)
   - Add tests for minute package purchase flow
   - Test package listing, purchase, and balance endpoints

8. **test_subscriptions_api.py** (enhance existing)
   - Add tests for subscription upgrade/downgrade
   - Test Stripe webhook integration

## Requirements

1. Follow existing test patterns in tests/integration/services/
2. Use fixtures from tests/integration/conftest.py
3. All tests must be async (use @pytest.mark.asyncio)
4. Mock external services (Stripe) appropriately
5. Achieve 80%+ coverage for each service
6. Include both happy path and error cases
7. Test permission/authorization where applicable

## Test Structure Template

```python
"""
Integration tests for [Service Name].
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestServiceName:
    """Tests for ServiceName."""

    async def test_happy_path(self, db_session, test_user):
        """Test successful operation."""
        # Arrange
        # Act
        # Assert

    async def test_error_case(self, db_session):
        """Test error handling."""
        # Test specific error scenarios

    async def test_edge_case(self, db_session):
        """Test edge cases."""
        # Test boundary conditions
```

## Fixtures Available
- db_session: Async database session
- test_user: Test user with basic tier
- test_admin: Admin user
- test_podcast: Test podcast instance
- async_client: FastAPI async test client

## Run Tests
```bash
cd /mnt/c/dev/podforger/backend
source .venv/bin/activate
pytest tests/integration/services/test_billing_service.py -v --tb=short
```

Begin by reading the source files to understand the service interfaces, then create comprehensive tests.
```

---

## Agent 2: User Features (HIGH PRIORITY)

**Scope:** Feedback, notifications, episode views, password/email management

**Files to Create:** 12 test files

```
You are tasked with creating integration tests for PodForger's user-facing features. This is HIGH priority work.

## Context
- Project: PodForger - AI podcast generation platform
- Location: /mnt/c/dev/podforger/backend
- Test Location: tests/integration/services/ and tests/integration/api/
- Framework: pytest with pytest-asyncio, FastAPI TestClient
- Database: PostgreSQL with async SQLAlchemy

## Your Tasks

Create the following integration test files:

### Services (tests/integration/services/)

1. **test_feedback_service.py**
   - Source: app/services/feedback_service.py
   - Test: Feedback submission, retrieval, status updates
   - Coverage: submit_feedback, get_user_feedback, update_feedback_status, get_all_feedback

2. **test_episode_view_service.py**
   - Source: app/services/episode_view_service.py
   - Test: Episode play tracking, view counts, playback position
   - Coverage: record_view, update_playback_position, mark_completed, get_view_history

3. **test_podcast_subscription_service.py**
   - Source: app/services/podcast_subscription_service.py
   - Test: Public podcast subscriptions (follow/unfollow)
   - Coverage: subscribe, unsubscribe, get_subscriptions, check_subscription

4. **test_user_notification_service.py**
   - Source: app/services/user_notification_service.py
   - Test: User notification CRUD, read/unread status
   - Coverage: create_notification, get_notifications, mark_read, mark_all_read, delete

5. **test_notification_service.py**
   - Source: app/services/notification_service.py
   - Test: Notification dispatch, batching, delivery
   - Coverage: send_notification, batch_send, get_pending, mark_delivered

6. **test_password_reset_service.py**
   - Source: app/services/password_reset_service.py
   - Test: Password reset token generation, validation, reset flow
   - Coverage: create_reset_token, validate_token, reset_password, expire_token

7. **test_email_change_service.py**
   - Source: app/services/email_change_service.py
   - Test: Email change request, verification, completion
   - Coverage: request_email_change, verify_change, complete_change, cancel_change

8. **test_episode_state_service.py**
   - Source: app/services/episode_state_service.py
   - Test: Episode state transitions, validation
   - Coverage: get_state, transition_state, can_transition, get_valid_transitions

9. **test_episode_state_machine.py**
   - Source: app/services/episode_state_machine.py
   - Test: State machine logic, transition rules
   - Coverage: All state transitions (pending→processing→completed, etc.)

10. **test_schedule_run_history_service.py**
    - Source: app/services/schedule_run_history_service.py
    - Test: Schedule execution history tracking
    - Coverage: record_run, get_history, get_latest, cleanup_old_runs

### API Endpoints (tests/integration/api/)

11. **test_articles_api.py**
    - Source: app/api/v1/articles.py
    - Test: Article listing, filtering, management
    - Coverage: GET /articles, GET /articles/{id}, filtering by podcast/status

12. **test_podcast_wizard_api.py**
    - Source: app/api/v1/podcast_wizard.py
    - Test: Podcast creation wizard flow
    - Coverage: Wizard steps, validation, creation completion

### Admin API (tests/integration/api/admin/)

13. **test_admin_feedback_api.py**
    - Source: app/api/v1/admin/feedback.py
    - Test: Admin feedback management
    - Coverage: GET /admin/feedback, PUT /admin/feedback/{id}, status updates

## Requirements

1. Follow existing test patterns in tests/integration/services/
2. Use fixtures from tests/integration/conftest.py
3. All tests must be async (use @pytest.mark.asyncio)
4. Test user permissions where applicable
5. Achieve 80%+ coverage for each service
6. Include both happy path and error cases
7. Test rate limiting where applicable (feedback_rate_limiter)

## Test Structure Template

```python
"""
Integration tests for [Service Name].
"""

import pytest
from datetime import datetime, timezone

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestServiceName:
    """Tests for ServiceName."""

    async def test_create_operation(self, db_session, test_user):
        """Test creating a new record."""
        pass

    async def test_read_operation(self, db_session, test_user):
        """Test reading records."""
        pass

    async def test_update_operation(self, db_session, test_user):
        """Test updating records."""
        pass

    async def test_delete_operation(self, db_session, test_user):
        """Test deleting records."""
        pass

    async def test_unauthorized_access(self, db_session):
        """Test access control."""
        pass
```

## Fixtures Available
- db_session: Async database session
- test_user: Test user with basic tier
- test_admin: Admin user
- test_podcast: Test podcast instance
- test_episode: Test episode instance
- async_client: FastAPI async test client

## Run Tests
```bash
cd /mnt/c/dev/podforger/backend
source .venv/bin/activate
pytest tests/integration/services/test_feedback_service.py -v --tb=short
```

Begin by reading the source files to understand the service interfaces, then create comprehensive tests.
```

---

## Agent 3: Infrastructure & Content (MEDIUM PRIORITY)

**Scope:** Audio services, storage, content extraction, RSS parsing

**Files to Create:** 14 test files

```
You are tasked with creating integration tests for PodForger's infrastructure and content processing services. This is MEDIUM priority work.

## Context
- Project: PodForger - AI podcast generation platform
- Location: /mnt/c/dev/podforger/backend
- Test Location: tests/integration/services/ and tests/integration/api/
- Framework: pytest with pytest-asyncio, FastAPI TestClient
- Database: PostgreSQL with async SQLAlchemy

## Your Tasks

Create the following integration test files:

### Audio & Storage Services (tests/integration/services/)

1. **test_audio_streaming_service.py**
   - Source: app/services/audio_streaming_service.py
   - Test: Audio file streaming, range requests, content-type handling
   - Coverage: stream_audio, get_audio_range, validate_audio_file

2. **test_local_audio_storage_service.py**
   - Source: app/services/local_audio_storage_service.py
   - Test: Local file storage operations
   - Coverage: save_file, get_file, delete_file, list_files, get_file_url

3. **test_storage_factory.py**
   - Source: app/services/storage_factory.py
   - Test: Storage backend selection and instantiation
   - Coverage: get_storage, get_storage_type, storage provider switching

4. **test_tts_validator.py**
   - Source: app/services/tts_validator.py
   - Test: TTS output validation, audio quality checks
   - Coverage: validate_audio, check_duration, check_format, validate_segments

5. **test_voice_file_service.py**
   - Source: app/services/voice_file_service.py
   - Test: Voice file management, caching
   - Coverage: get_voice_file, cache_voice, invalidate_cache

### Content Processing Services

6. **test_content_extractor.py**
   - Source: app/services/content_extractor.py
   - Test: Article content extraction from URLs
   - Mock: HTTP requests to external URLs
   - Coverage: extract_content, parse_html, clean_text, extract_metadata

7. **test_rss_parser.py**
   - Source: app/services/rss_parser.py
   - Test: RSS feed parsing, item extraction
   - Mock: HTTP requests to RSS feeds
   - Coverage: parse_feed, extract_items, validate_feed, handle_malformed_feeds

8. **test_rss_source_service.py**
   - Source: app/services/rss_source_service.py
   - Test: RSS source CRUD operations
   - Coverage: create_source, update_source, delete_source, get_sources, refresh_source

9. **test_caster_reference_service.py**
   - Source: app/services/caster_reference_service.py
   - Test: Caster reference data management
   - Coverage: get_casters, get_caster_by_id, filter_casters, get_default_casters

10. **test_podcast_stats_service.py**
    - Source: app/services/podcast_stats_service.py
    - Test: Podcast statistics calculation and aggregation
    - Coverage: get_stats, calculate_listens, calculate_duration, get_trending

### API Endpoints (tests/integration/api/)

11. **test_audio_api.py**
    - Source: app/api/v1/audio.py
    - Test: Audio streaming endpoints
    - Coverage: GET /audio/{id}, range request handling, content-type headers

12. **test_casters_api.py**
    - Source: app/api/v1/casters.py
    - Test: User caster management
    - Coverage: GET /casters, GET /casters/{id}, user caster preferences

13. **test_content_areas_api.py**
    - Source: app/api/v1/content_areas.py
    - Test: Content area listing
    - Coverage: GET /content-areas, filtering, pagination

14. **test_quota_api.py**
    - Source: app/api/v1/quota.py
    - Test: User quota information
    - Coverage: GET /quota, GET /quota/usage, quota limits

### Admin API (tests/integration/api/admin/)

15. **test_admin_llm_configs_api.py**
    - Source: app/api/v1/admin/llm_configs.py
    - Test: LLM configuration management
    - Coverage: GET /admin/llm-configs, PUT /admin/llm-configs/{id}

16. **test_admin_quota_api.py**
    - Source: app/api/v1/admin/quota.py
    - Test: Admin quota management
    - Coverage: GET /admin/quota/users, PUT /admin/quota/users/{id}

## Requirements

1. Follow existing test patterns in tests/integration/services/
2. Use fixtures from tests/integration/conftest.py
3. All tests must be async (use @pytest.mark.asyncio)
4. Mock external HTTP calls (content extraction, RSS feeds)
5. Use tmp_path fixture for file operations
6. Achieve 80%+ coverage for each service
7. Include both happy path and error cases

## Test Structure Template

```python
"""
Integration tests for [Service Name].
"""

import pytest
from unittest.mock import AsyncMock, patch
from pathlib import Path

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestServiceName:
    """Tests for ServiceName."""

    async def test_with_valid_input(self, db_session):
        """Test with valid input."""
        pass

    async def test_with_invalid_input(self, db_session):
        """Test error handling for invalid input."""
        pass

    async def test_with_mocked_external_service(self, db_session):
        """Test with mocked external dependencies."""
        with patch('app.services.service_name.external_call') as mock:
            mock.return_value = ...
            # Test
```

## Fixtures Available
- db_session: Async database session
- test_user: Test user with basic tier
- test_podcast: Test podcast instance
- tmp_path: Temporary directory for file tests
- async_client: FastAPI async test client

## Run Tests
```bash
cd /mnt/c/dev/podforger/backend
source .venv/bin/activate
pytest tests/integration/services/test_content_extractor.py -v --tb=short
```

Begin by reading the source files to understand the service interfaces, then create comprehensive tests.
```

---

## Agent 4: Workers, Tasks & Security (LOWER PRIORITY)

**Scope:** Background workers, task modules, rate limiters, security validators

**Files to Create:** 14 test files

```
You are tasked with creating integration tests for PodForger's background workers, task modules, and security services. This covers infrastructure and security components.

## Context
- Project: PodForger - AI podcast generation platform
- Location: /mnt/c/dev/podforger/backend
- Test Location: tests/integration/workers/, tests/integration/tasks/, tests/integration/services/
- Framework: pytest with pytest-asyncio
- Database: PostgreSQL with async SQLAlchemy

## Your Tasks

Create the following integration test files:

### Workers (tests/integration/workers/)

1. **test_queue_worker.py**
   - Source: app/workers/queue_worker.py
   - Test: Task queue processing, job execution, error handling
   - Coverage: process_job, handle_failure, retry_logic, shutdown

2. **test_scheduler_daemon.py**
   - Source: app/workers/scheduler_daemon.py
   - Test: Scheduled task execution, cron parsing, next run calculation
   - Coverage: run_scheduler, execute_scheduled, calculate_next_run

3. **test_tts_worker.py**
   - Source: app/workers/tts_worker.py
   - Test: TTS job processing, audio generation flow
   - Mock: VibeVoice API calls
   - Coverage: process_tts_job, handle_tts_error, retry_tts, cleanup

### Tasks (tests/integration/tasks/)

4. **test_audio_tasks.py**
   - Source: app/tasks/audio_tasks.py
   - Test: Audio generation task orchestration
   - Coverage: generate_segment_audio, concatenate_audio, process_audio_queue

5. **test_cleanup_tasks.py**
   - Source: app/tasks/cleanup_tasks.py
   - Test: Data cleanup background jobs
   - Coverage: cleanup_old_episodes, cleanup_temp_files, cleanup_expired_tokens

### Rate Limiters (tests/integration/services/)

6. **test_email_verification_rate_limiter.py**
   - Source: app/services/email_verification_rate_limiter.py
   - Test: Email verification rate limiting
   - Coverage: check_rate_limit, record_attempt, reset_limit, get_remaining

7. **test_episode_publishing_rate_limiter.py**
   - Source: app/services/episode_publishing_rate_limiter.py
   - Test: Episode publishing rate limits
   - Coverage: check_rate_limit, record_publish, get_remaining, tier_based_limits

8. **test_feedback_rate_limiter.py**
   - Source: app/services/feedback_rate_limiter.py
   - Test: Feedback submission rate limiting
   - Coverage: check_rate_limit, record_submission, reset_limit

### Security & Email Services

9. **test_expiration_service.py**
   - Source: app/services/expiration_service.py
   - Test: Token and data expiration management
   - Coverage: check_expired, expire_tokens, cleanup_expired, extend_expiration

10. **test_prompt_injection_validator.py**
    - Source: app/services/prompt_injection_validator.py
    - Test: Input sanitization against prompt injection
    - Coverage: validate_input, detect_injection, sanitize_text, log_incident

11. **test_webhook_service.py**
    - Source: app/services/webhook_service.py
    - Test: Webhook processing and delivery
    - Coverage: process_webhook, validate_signature, retry_failed, log_webhook

12. **test_brevo_email_service.py**
    - Source: app/services/brevo_email_service.py
    - Mock: Brevo API calls
    - Coverage: send_email, send_template, batch_send, check_delivery_status

13. **test_email_alerting.py**
    - Source: app/services/email_alerting.py
    - Test: Admin email alerts
    - Mock: Email sending
    - Coverage: send_alert, send_critical_alert, batch_alerts, throttle_alerts

### API Endpoints (tests/integration/api/)

14. **test_webhooks_api.py**
    - Source: app/api/v1/webhooks.py
    - Test: Webhook endpoints (Stripe, etc.)
    - Coverage: POST /webhooks/stripe, signature verification

15. **test_rss_sources_api.py**
    - Source: app/api/v1/rss_sources.py
    - Test: User RSS source management
    - Coverage: GET /rss-sources, POST /rss-sources, DELETE /rss-sources/{id}

16. **test_admin_schedules_api.py**
    - Source: app/api/v1/admin_schedules.py
    - Test: Admin schedule management
    - Coverage: GET /admin/schedules, PUT /admin/schedules/{id}

17. **test_admin_tiers_api.py**
    - Source: app/api/v1/admin/tiers.py
    - Test: Tier management
    - Coverage: GET /admin/tiers, PUT /admin/tiers/{id}

## Requirements

1. Follow existing test patterns in the respective directories
2. Use fixtures from conftest.py files
3. All tests must be async (use @pytest.mark.asyncio)
4. Mock external services (email, webhooks, TTS API)
5. Test concurrency and race conditions for workers
6. Achieve 80%+ coverage for each component
7. Include security-focused test cases

## Test Structure Template

```python
"""
Integration tests for [Component Name].
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import asyncio

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestWorkerComponent:
    """Tests for worker component."""

    async def test_process_job_success(self, db_session):
        """Test successful job processing."""
        pass

    async def test_process_job_failure(self, db_session):
        """Test job failure handling."""
        pass

    async def test_retry_logic(self, db_session):
        """Test retry mechanism."""
        pass

    async def test_concurrent_processing(self, db_session):
        """Test concurrent job processing."""
        pass


class TestRateLimiter:
    """Tests for rate limiter."""

    async def test_within_limit(self, db_session, test_user):
        """Test requests within rate limit."""
        pass

    async def test_exceeds_limit(self, db_session, test_user):
        """Test rate limit exceeded."""
        pass

    async def test_limit_reset(self, db_session, test_user):
        """Test rate limit reset after window."""
        pass
```

## Fixtures Available
- db_session: Async database session
- test_user: Test user with basic tier
- test_admin: Admin user
- async_client: FastAPI async test client
- event_loop: Async event loop for concurrent tests

## Run Tests
```bash
cd /mnt/c/dev/podforger/backend
source .venv/bin/activate
pytest tests/integration/workers/test_queue_worker.py -v --tb=short
```

Begin by reading the source files to understand the component interfaces, then create comprehensive tests.
```

---

## Execution Order

1. **Agent 1** (Business & Payments) - Launch first, most critical
2. **Agent 2** (User Features) - Launch second, high user impact
3. **Agent 3** (Infrastructure & Content) - Launch third, supports core features
4. **Agent 4** (Workers & Security) - Launch fourth, completes coverage

## Post-Completion

After all agents complete, run the full integration test suite:

```bash
cd /mnt/c/dev/podforger/backend
source .venv/bin/activate
pytest tests/integration/ -v --tb=short -q 2>&1 | tail -20
```

Expected result: ~1200+ tests passing with comprehensive coverage.
