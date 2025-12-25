# Integration Test Strategy - Module-by-Module Fix Plan

**Purpose**: Execute integration tests in batches and fix failures systematically.
**Total Tests**: ~2,414 integration tests across 10 modules
**Test Database**: `postgresql://podforger:test@localhost:5433/podforger_test`

---

## Quick Reference - Module Summary

| Module | Test Files | Tests | Result | Priority |
|--------|-----------|-------|--------|----------|
| middleware | 1 | 8 | ✅ ALL PASSED | 1 (smallest, easiest) |
| core | 2 | 15 | ✅ ALL PASSED | 2 |
| auth | 1 | 8 | ❌ 1 failed, 2 errors, 5 passed | 3 |
| models | 10 | 67 | ❌ 10 failed, 5 errors, 52 passed | 4 |
| security | 1 | ~5 | ⏳ Pending | 5 |
| tasks | 10 | ~80 | ⏳ Pending | 6 |
| workers | 3 | ~30 | ⏳ Pending | 7 |
| services | 52 | ~500 | ⏳ Pending (3 failed in feedback_service) | 8 (largest) |
| api (non-admin) | 35 | ~400 | ⏳ Pending | 9 |
| api/admin | 13 | ~200 | ⏳ Pending | 10 |

**Total verified**: 98 tests (75 passed, 14 failed, 9 errors)
**Pass rate**: ~77% (would be higher after fixing cleanup fixture)

### Known Failures (Auth Module)
```
FAILED: test_system_admin_has_all_permissions
  - RBAC check returning False instead of True
  - User lookup not finding the admin user properly

ERRORS: test_cannot_manage_other_user_podcast, test_admin_can_manage_any_podcast
  - SQLAlchemy InvalidRequestError: Could not refresh instance
  - Transaction rollback issues in fixture setup
```

---

## CRITICAL: Systemic Transaction/Cleanup Issue

**Many test failures are caused by a common root issue:**

The cleanup fixture (`cleanup_integration_test_data` in `tests/integration/conftest.py`) is experiencing:

1. **Deadlock errors**: `deadlock detected` when trying to delete from tables
2. **Transaction rollback failures**: `InFailedSqlTransaction` errors
3. **Data contamination**: Tests see leftover data from previous tests

**Symptoms across modules:**
- Count assertions off by 1-3 (e.g., expected 2, got 4)
- "Empty" state tests finding existing data
- SQLAlchemy refresh errors after cleanup failures

**Recommended Fix Priority:**
1. **FIX THE CLEANUP FIXTURE FIRST** - This will resolve many test failures
2. Location: `tests/integration/conftest.py:396` - `cleanup_integration_test_data`
3. The fixture uses synchronous cleanup with `shared_cleanup_engine` but tests are async
4. Consider using TRUNCATE CASCADE with proper transaction handling

**Quick diagnostic:**
```bash
# Check if cleanup is working by running two tests in sequence
cd /mnt/c/dev/podforger/backend && source .venv/bin/activate
python -m pytest tests/integration/services/test_feedback_service.py::TestFeedbackStatistics::test_get_stats_empty -v --no-cov
# If this passes, run it again - if it fails the second time, cleanup is broken
```

---

## Files Explicitly Ignored (Known Issues)

The following files are in `collect_ignore` in conftest.py and are excluded from test runs:

```
Root Level:
- test_episode_service.py (EpisodeService creates /output at import)
- test_episode_ownership.py (Imports EpisodeService)
- test_audio_pipeline.py (Requires /output directory)
- test_audio_generation_service.py (Mock issues)
- test_episode_service_f056.py (Status mapping assertions fail)
- test_launch_processes_api.py (Validation errors 422 vs expected)

Services:
- services/test_episode_service.py (EpisodeService creates /output at import)
- services/test_tts_multi_provider.py ('tier' invalid keyword for User)
- services/test_script_generation_service.py (Requires prompt_templates seed)
- services/test_topic_script_workflow.py (Requires prompt_templates seed)
- services/test_topic_discovery_service.py (Requires prompt_templates seed)
- services/test_episode_workflow_service.py (Requires prompt_templates seed)
- services/test_article_classification_service.py (Requires prompt_templates + LLM)
- services/test_caster_service.py (Mock patterns + NOT NULL violations)
- services/test_classification_job_service.py (Requires prompt_templates seed)

Tasks:
- tasks/test_subscription_tasks_integration.py (User doesn't have 'tier')
- tasks/test_task_scheduler.py (FK constraint violations)

Security:
- security/test_dd17_security.py (app.auth.backend module missing)

Auth:
- auth/test_user_manager.py (pwd_context import missing)
- auth/test_auth_api.py (Multiple fixture and assertion failures)

Core:
- core/test_database.py (Session cleanup tests fail in async context)
```

---

## Test Execution Order

Execute tests in this order (smallest → largest, least dependencies → most dependencies):

---

## BATCH 1: Middleware Tests (Priority 1)

### Command to Run
```bash
cd /mnt/c/dev/podforger/backend && source .venv/bin/activate && python -m pytest tests/integration/middleware/ -v --no-cov --tb=short
```

### Expected: 8 tests, all should pass

---

## BATCH 2: Core Tests (Priority 2)

### Command to Run
```bash
cd /mnt/c/dev/podforger/backend && source .venv/bin/activate && python -m pytest tests/integration/core/ -v --no-cov --tb=short
```

### Notes
- `test_database.py` is ignored due to async session cleanup issues
- Should only run `test_episode_context.py` and `test_episode_stage.py`

---

## BATCH 3: Auth Tests (Priority 3)

### Command to Run
```bash
cd /mnt/c/dev/podforger/backend && source .venv/bin/activate && python -m pytest tests/integration/auth/test_rbac.py -v --no-cov --tb=short
```

### Notes
- `test_auth_api.py` and `test_user_manager.py` are ignored due to import errors
- Only `test_rbac.py` should run

---

## BATCH 4: Models Tests (Priority 4)

### Command to Run
```bash
cd /mnt/c/dev/podforger/backend && source .venv/bin/activate && python -m pytest tests/integration/models/ -v --no-cov --tb=short
```

### Test Files
- test_caster_model_updates.py
- test_caster_ref_model.py
- test_episode_model.py
- test_llm_models.py
- test_podcast_model.py
- test_podcast_model_updates.py
- test_podforger_config_model.py
- test_rss_models.py
- test_user_model.py

---

## BATCH 5: Security Tests (Priority 5)

### Command to Run
```bash
cd /mnt/c/dev/podforger/backend && source .venv/bin/activate && python -m pytest tests/integration/security/ -v --no-cov --tb=short
```

### Notes
- `test_dd17_security.py` is ignored (missing module)
- May have no runnable tests

---

## BATCH 6: Tasks Tests (Priority 6)

### Command to Run
```bash
cd /mnt/c/dev/podforger/backend && source .venv/bin/activate && python -m pytest tests/integration/tasks/ -v --no-cov --tb=short
```

### Test Files (excluding ignored)
- test_audio_tasks_integration.py
- test_classification_tasks.py
- test_cleanup_tasks_integration.py
- test_consumption_tracking_integration.py
- test_episode_tasks.py
- test_rss_tasks.py
- test_task_executor.py
- test_task_queue_service.py
- test_task_system_integration.py

---

## BATCH 7: Workers Tests (Priority 7)

### Command to Run
```bash
cd /mnt/c/dev/podforger/backend && source .venv/bin/activate && python -m pytest tests/integration/workers/ -v --no-cov --tb=short
```

### Test Files
- test_queue_worker_integration.py
- test_scheduler_daemon_integration.py
- test_tts_worker_integration.py

---

## BATCH 8: Services Tests (Priority 8 - LARGEST)

### Command to Run (Full)
```bash
cd /mnt/c/dev/podforger/backend && source .venv/bin/activate && python -m pytest tests/integration/services/ -v --no-cov --tb=short
```

### Run in Sub-Batches

#### Services Batch 8a - Core Services
```bash
python -m pytest tests/integration/services/test_config_service.py tests/integration/services/test_tier_service.py tests/integration/services/test_quota_service.py tests/integration/services/test_rbac_service.py -v --no-cov --tb=short
```

#### Services Batch 8b - User Services
```bash
python -m pytest tests/integration/services/test_user_profile_service.py tests/integration/services/test_user_podcast_service.py tests/integration/services/test_user_notification_service.py -v --no-cov --tb=short
```

#### Services Batch 8c - Episode Services
```bash
python -m pytest tests/integration/services/test_episode_state_machine.py tests/integration/services/test_episode_state_service.py tests/integration/services/test_episode_view_service.py tests/integration/services/test_episode_service_detail.py tests/integration/services/test_episode_scheduling_service.py -v --no-cov --tb=short
```

#### Services Batch 8d - Billing Services
```bash
python -m pytest tests/integration/services/test_billing_service.py tests/integration/services/test_stripe_service.py tests/integration/services/test_subscription_service_billing.py tests/integration/services/test_pricing_service_billing.py tests/integration/services/test_minute_package_service_billing.py -v --no-cov --tb=short
```

#### Services Batch 8e - RSS/Content Services
```bash
python -m pytest tests/integration/services/test_rss_parser.py tests/integration/services/test_rss_source_service_int.py tests/integration/services/test_article_selection_service.py tests/integration/services/test_content_extractor.py -v --no-cov --tb=short
```

#### Services Batch 8f - Audio Services
```bash
python -m pytest tests/integration/services/test_audio_streaming_service.py tests/integration/services/test_local_audio_storage_service.py tests/integration/services/test_storage_factory.py tests/integration/services/test_voice_file_service.py tests/integration/services/test_tts_validator.py -v --no-cov --tb=short
```

#### Services Batch 8g - Other Services
```bash
python -m pytest tests/integration/services/test_audit_service.py tests/integration/services/test_brevo_email_service_integration.py tests/integration/services/test_caster_matching_service.py tests/integration/services/test_caster_reference_service_int.py tests/integration/services/test_cover_image_service.py tests/integration/services/test_downgrade_service.py tests/integration/services/test_email_alerting_integration.py tests/integration/services/test_email_change_service.py -v --no-cov --tb=short
```

#### Services Batch 8h - Rate Limiter & Feedback Services
```bash
python -m pytest tests/integration/services/test_email_verification_rate_limiter_integration.py tests/integration/services/test_episode_publishing_rate_limiter_integration.py tests/integration/services/test_feedback_rate_limiter_integration.py tests/integration/services/test_feedback_service.py -v --no-cov --tb=short
```

#### Services Batch 8i - Schedule & Notification Services
```bash
python -m pytest tests/integration/services/test_schedule_execution_service.py tests/integration/services/test_schedule_run_history_service.py tests/integration/services/test_notification_service.py tests/integration/services/test_password_reset_service.py -v --no-cov --tb=short
```

#### Services Batch 8j - Webhook & Other Integration Services
```bash
python -m pytest tests/integration/services/test_webhook_service_integration.py tests/integration/services/test_expiration_service_integration.py tests/integration/services/test_prompt_injection_validator_integration.py tests/integration/services/test_llm_config_selector.py tests/integration/services/test_llm_config_service.py -v --no-cov --tb=short
```

#### Services Batch 8k - Podcast & Usage Services
```bash
python -m pytest tests/integration/services/test_podcast_service.py tests/integration/services/test_podcast_stats_service_int.py tests/integration/services/test_podcast_subscription_service_new.py tests/integration/services/test_public_podcast_service.py tests/integration/services/test_usage_service.py tests/integration/services/test_usage_service_f081.py -v --no-cov --tb=short
```

---

## BATCH 9: API Tests (Non-Admin) (Priority 9)

### Command to Run (Full)
```bash
cd /mnt/c/dev/podforger/backend && source .venv/bin/activate && python -m pytest tests/integration/api/ --ignore=tests/integration/api/admin/ -v --no-cov --tb=short
```

### Run in Sub-Batches

#### API Batch 9a - Auth & User APIs
```bash
python -m pytest tests/integration/api/test_auth_nextauth.py tests/integration/api/test_change_password_api.py tests/integration/api/test_user_preferences_api.py tests/integration/api/test_user_profile_api.py tests/integration/api/test_user_deletion_api.py -v --no-cov --tb=short
```

#### API Batch 9b - Podcast APIs
```bash
python -m pytest tests/integration/api/test_podcast_api.py tests/integration/api/test_podcast_api_f095.py tests/integration/api/test_podcast_caster_edit_fix.py tests/integration/api/test_podcast_stats_api.py tests/integration/api/test_podcast_wizard_api.py tests/integration/api/test_podcasts_f058.py tests/integration/api/test_user_podcast_api.py -v --no-cov --tb=short
```

#### API Batch 9c - Episode APIs
```bash
python -m pytest tests/integration/api/test_episode_detail_f093.py tests/integration/api/v1/test_episode_publishing_f025.py tests/integration/api/v1/test_episodes_public_integration.py -v --no-cov --tb=short
```

#### API Batch 9d - Billing & Pricing APIs
```bash
python -m pytest tests/integration/api/test_billing_api.py tests/integration/api/test_pricing_api.py tests/integration/api/test_pricing_api_f082.py tests/integration/api/test_packages_api.py tests/integration/api/test_quota_api.py tests/integration/api/test_subscriptions_api.py tests/integration/api/test_upgrade_api_f089.py -v --no-cov --tb=short
```

#### API Batch 9e - Content & RSS APIs
```bash
python -m pytest tests/integration/api/test_articles_api.py tests/integration/api/test_content_areas_api.py tests/integration/api/test_rss_sources_api_integration.py tests/integration/api/test_topic_api.py -v --no-cov --tb=short
```

#### API Batch 9f - Schedule & Notification APIs
```bash
python -m pytest tests/integration/api/test_schedule_history_api.py tests/integration/api/test_schedule_timezone_f096.py tests/integration/api/test_user_schedules_api.py tests/integration/api/test_notifications_api.py -v --no-cov --tb=short
```

#### API Batch 9g - Other APIs
```bash
python -m pytest tests/integration/api/test_audio_api.py tests/integration/api/test_casters_user_api.py tests/integration/api/test_cors_registration.py tests/integration/api/test_feature_gates.py tests/integration/api/test_feedback_api.py tests/integration/api/test_public_podcast_api.py tests/integration/api/test_public_podcasts_landing_api.py tests/integration/api/test_tiers_api.py tests/integration/api/test_usage_history_api.py tests/integration/api/test_webhooks_api_integration.py -v --no-cov --tb=short
```

---

## BATCH 10: Admin API Tests (Priority 10)

### Command to Run (Full)
```bash
cd /mnt/c/dev/podforger/backend && source .venv/bin/activate && python -m pytest tests/integration/api/admin/ -v --no-cov --tb=short
```

### Run in Sub-Batches

#### Admin API Batch 10a - Core Admin APIs
```bash
python -m pytest tests/integration/api/admin/test_dashboard_api.py tests/integration/api/admin/test_analytics_api.py tests/integration/api/admin/test_metrics_api.py -v --no-cov --tb=short
```

#### Admin API Batch 10b - Admin Entity APIs
```bash
python -m pytest tests/integration/api/admin/test_users_api.py tests/integration/api/admin/test_podcasts_api.py tests/integration/api/admin/test_episodes_api.py tests/integration/api/admin/test_casters_api.py -v --no-cov --tb=short
```

#### Admin API Batch 10c - Admin Config APIs
```bash
python -m pytest tests/integration/api/admin/test_rss_sources_api.py tests/integration/api/admin/test_task_queue_api.py tests/integration/api/admin/test_launch_processes_api.py -v --no-cov --tb=short
```

#### Admin API Batch 10d - Admin Security APIs
```bash
python -m pytest tests/integration/api/admin/test_audit_security_api.py tests/integration/api/admin/test_admin_feedback_api.py -v --no-cov --tb=short
```

#### Admin API Batch 10e - Other Admin Test Files (root level)
```bash
python -m pytest tests/integration/api/test_admin_casters_api.py tests/integration/api/test_admin_episodes_params_fix.py tests/integration/api/test_admin_llm_configs_api.py tests/integration/api/test_admin_podcasts_api.py tests/integration/api/test_admin_quota_api.py tests/integration/api/test_admin_rss_sources_api.py tests/integration/api/test_admin_schedules_api_integration.py tests/integration/api/test_admin_tiers_api_integration.py tests/integration/api/test_admin_users_api.py -v --no-cov --tb=short
```

---

## AI Agent Prompts for Each Batch

Below are copy-paste prompts for Claude Code AI agents to fix each batch.

---

### PROMPT 0: Fix Cleanup Fixture (RUN THIS FIRST!)

```
## Task: Fix Integration Test Cleanup Fixture

**Context**: PodForger backend integration tests have a systemic cleanup issue
**Test Database**: postgresql://podforger:test@localhost:5433/podforger_test
**Working Directory**: /mnt/c/dev/podforger/backend

### Problem Description:

The cleanup fixture `cleanup_integration_test_data` in `tests/integration/conftest.py:396` is causing:

1. **Deadlock errors**: PostgreSQL reports "deadlock detected" during table cleanup
2. **Transaction failures**: "InFailedSqlTransaction" errors cascade through tests
3. **Data contamination**: Tests see leftover data from previous tests, causing assertion failures

### Observed Symptoms:
- Count assertions off by 1-3 (expected 2, got 4)
- "Empty state" tests finding existing records
- SQLAlchemy refresh errors after cleanup failures
- Many tests fail that would otherwise pass

### Instructions:

1. Read the current cleanup fixture:
   ```bash
   cd /mnt/c/dev/podforger/backend
   ```
   Read file: tests/integration/conftest.py (lines 396-476)

2. Analyze the issue:
   - The fixture uses synchronous `shared_cleanup_engine` but tests are async
   - TRUNCATE CASCADE is being used but transaction handling may be broken
   - The `SET session_replication_role = 'replica'` approach may conflict with async operations

3. Proposed fixes to try:
   a. Use async cleanup with the same session as tests
   b. Add explicit ROLLBACK before cleanup
   c. Use a fresh connection for cleanup (not shared engine)
   d. Add connection pool reset between tests
   e. Consider using savepoints instead of full truncate

4. Test the fix:
   ```bash
   # Run feedback service tests twice - if cleanup works, both runs should pass
   source .venv/bin/activate
   python -m pytest tests/integration/services/test_feedback_service.py -v --no-cov --tb=short
   python -m pytest tests/integration/services/test_feedback_service.py -v --no-cov --tb=short
   ```

5. Verify with auth tests (known to have cleanup issues):
   ```bash
   python -m pytest tests/integration/auth/test_rbac.py -v --no-cov --tb=short
   ```

6. Report what changes were made

**Important Rules**:
- Do NOT modify the test database credentials
- Ensure cleanup runs BEFORE each test (not after)
- Preserve the tables_to_skip list: ['alembic_version', 'prompt_templates', 'minute_packages']
- Test cleanup must be reliable - no deadlocks or transaction errors
```

---

### PROMPT 1: Middleware Tests

```
## Task: Fix Integration Tests - Middleware Module

**Context**: PodForger backend integration tests - middleware module
**Test Database**: postgresql://podforger:test@localhost:5433/podforger_test
**Working Directory**: /mnt/c/dev/podforger/backend

### Instructions:

1. Run the middleware integration tests:
   ```bash
   cd /mnt/c/dev/podforger/backend && source .venv/bin/activate && python -m pytest tests/integration/middleware/ -v --no-cov --tb=long
   ```

2. For any failures:
   - Read the failing test file
   - Understand the test intent
   - Read the relevant source code being tested
   - Fix either the test or the source code (prefer fixing tests if the source works correctly)
   - Re-run to verify the fix

3. Continue until all tests pass

4. Report summary of changes made

**Important Rules**:
- Do NOT modify the test database credentials
- Do NOT skip or ignore tests - fix them
- Prefer minimal changes to make tests pass
- If a test expectation is wrong, fix the test
- If source code has a bug, fix the source code
```

---

### PROMPT 2: Core Tests

```
## Task: Fix Integration Tests - Core Module

**Context**: PodForger backend integration tests - core module
**Test Database**: postgresql://podforger:test@localhost:5433/podforger_test
**Working Directory**: /mnt/c/dev/podforger/backend

**Note**: `test_database.py` is in collect_ignore due to async session cleanup issues.

### Instructions:

1. Run the core integration tests:
   ```bash
   cd /mnt/c/dev/podforger/backend && source .venv/bin/activate && python -m pytest tests/integration/core/ -v --no-cov --tb=long
   ```

2. For any failures:
   - Read the failing test file
   - Understand the test intent
   - Read the relevant source code (app/core/)
   - Fix either the test or the source code
   - Re-run to verify the fix

3. Continue until all tests pass

4. Report summary of changes made

**Important Rules**:
- Do NOT modify the test database credentials
- Do NOT remove tests from collect_ignore unless you fully fix them
- If fixing test_database.py, it needs to handle async session cleanup properly
```

---

### PROMPT 3: Auth Tests

```
## Task: Fix Integration Tests - Auth Module

**Context**: PodForger backend integration tests - auth module
**Test Database**: postgresql://podforger:test@localhost:5433/podforger_test
**Working Directory**: /mnt/c/dev/podforger/backend

**Note**: `test_auth_api.py` and `test_user_manager.py` are in collect_ignore due to import errors.

### Known Failures to Fix:

1. **FAILED: test_system_admin_has_all_permissions**
   - Location: tests/integration/auth/test_rbac.py:19
   - Issue: `has_admin` returns False instead of True
   - Root cause: RBAC check not finding user properly (user_found=False in logs)
   - Check: app/services/rbac_service.py - the has_role check logic

2. **ERROR: test_cannot_manage_other_user_podcast**
   - Location: tests/integration/auth/test_rbac.py
   - Issue: SQLAlchemy InvalidRequestError during fixture setup
   - Root cause: Transaction rollback issues - previous test left transaction in bad state
   - Check: tests/conftest.py:674 `other_user_podcast` fixture

3. **ERROR: test_admin_can_manage_any_podcast**
   - Location: tests/integration/auth/test_rbac.py
   - Issue: Same transaction issue as above
   - Root cause: Fixture `admin_user` fails due to transaction state

### Instructions:

1. Run the auth integration tests:
   ```bash
   cd /mnt/c/dev/podforger/backend && source .venv/bin/activate && python -m pytest tests/integration/auth/ -v --no-cov --tb=long
   ```

2. Fix the RBAC issue first:
   - Read tests/integration/auth/test_rbac.py
   - Read app/services/rbac_service.py
   - The issue is that user lookup returns user_found=False even though admin user exists
   - Check if the RBAC service is using the right session/query

3. Fix the transaction issues:
   - The cleanup fixture in conftest.py is leaving transactions in bad state
   - Check tests/integration/conftest.py cleanup_integration_test_data fixture
   - May need to add explicit rollback or transaction handling

4. Re-run to verify all 8 tests pass

5. Report summary of changes made

**Important Rules**:
- Do NOT modify the test database credentials
- The project uses NextAuth.js (F070 migration) - test JWT tokens accordingly
- Check app/auth/jwt_manager.py for token handling
- Focus on fixing the transaction isolation between tests
```

---

### PROMPT 4: Models Tests

```
## Task: Fix Integration Tests - Models Module

**Context**: PodForger backend integration tests - models module
**Test Database**: postgresql://podforger:test@localhost:5433/podforger_test
**Working Directory**: /mnt/c/dev/podforger/backend

### Instructions:

1. Run the models integration tests:
   ```bash
   cd /mnt/c/dev/podforger/backend && source .venv/bin/activate && python -m pytest tests/integration/models/ -v --no-cov --tb=long
   ```

2. For any failures:
   - Read the failing test file
   - Understand the test intent
   - Read the relevant model (app/models/)
   - Fix either the test or the model
   - Re-run to verify the fix

3. Continue until all tests pass

4. Report summary of changes made

**Important Rules**:
- Do NOT modify the test database credentials
- Model changes may require Alembic migrations
- Check docs/db_datamodel.md for schema reference
- User model has first_name/last_name (not full_name)
```

---

### PROMPT 5: Security Tests

```
## Task: Fix Integration Tests - Security Module

**Context**: PodForger backend integration tests - security module
**Test Database**: postgresql://podforger:test@localhost:5433/podforger_test
**Working Directory**: /mnt/c/dev/podforger/backend

**Note**: `test_dd17_security.py` is in collect_ignore due to missing app.auth.backend module.

### Instructions:

1. Run the security integration tests:
   ```bash
   cd /mnt/c/dev/podforger/backend && source .venv/bin/activate && python -m pytest tests/integration/security/ -v --no-cov --tb=long
   ```

2. For any failures:
   - Read the failing test file
   - Understand the test intent
   - Read the relevant source code (app/core/security.py, app/services/security/)
   - Fix either the test or the source code
   - Re-run to verify the fix

3. Continue until all tests pass

4. Report summary of changes made

**Important Rules**:
- Do NOT modify the test database credentials
- Security is critical - be careful with changes
- Check for prompt injection detection at app/core/security.py::detect_prompt_injection()
```

---

### PROMPT 6: Tasks Tests

```
## Task: Fix Integration Tests - Tasks Module

**Context**: PodForger backend integration tests - tasks module
**Test Database**: postgresql://podforger:test@localhost:5433/podforger_test
**Working Directory**: /mnt/c/dev/podforger/backend

**Note**: `test_subscription_tasks_integration.py` and `test_task_scheduler.py` are in collect_ignore.

### Instructions:

1. Run the tasks integration tests:
   ```bash
   cd /mnt/c/dev/podforger/backend && source .venv/bin/activate && python -m pytest tests/integration/tasks/ -v --no-cov --tb=long
   ```

2. For any failures:
   - Read the failing test file
   - Understand the test intent
   - Read the relevant task code (app/tasks/)
   - Fix either the test or the task code
   - Re-run to verify the fix

3. Continue until all tests pass

4. Report summary of changes made

**Important Rules**:
- Do NOT modify the test database credentials
- Tasks use the database task queue pattern (not Celery/Redis)
- Check app/tasks/registry.py for task registration
```

---

### PROMPT 7: Workers Tests

```
## Task: Fix Integration Tests - Workers Module

**Context**: PodForger backend integration tests - workers module
**Test Database**: postgresql://podforger:test@localhost:5433/podforger_test
**Working Directory**: /mnt/c/dev/podforger/backend

### Instructions:

1. Run the workers integration tests:
   ```bash
   cd /mnt/c/dev/podforger/backend && source .venv/bin/activate && python -m pytest tests/integration/workers/ -v --no-cov --tb=long
   ```

2. For any failures:
   - Read the failing test file
   - Understand the test intent
   - Read the relevant worker code (app/workers/)
   - Fix either the test or the worker code
   - Re-run to verify the fix

3. Continue until all tests pass

4. Report summary of changes made

**Important Rules**:
- Do NOT modify the test database credentials
- Workers include: queue_worker, scheduler_daemon, tts_worker
- TTS uses async job pattern - see DD-16 documentation
```

---

### PROMPT 8: Services Tests (Run Sub-Batches)

```
## Task: Fix Integration Tests - Services Module

**Context**: PodForger backend integration tests - services module (LARGEST MODULE)
**Test Database**: postgresql://podforger:test@localhost:5433/podforger_test
**Working Directory**: /mnt/c/dev/podforger/backend

**Note**: Many service tests are in collect_ignore. Focus on non-ignored tests.

### Instructions:

1. Run service tests in sub-batches to isolate failures:

   **Batch 8a - Core Services**:
   ```bash
   python -m pytest tests/integration/services/test_config_service.py tests/integration/services/test_tier_service.py tests/integration/services/test_quota_service.py tests/integration/services/test_rbac_service.py -v --no-cov --tb=long
   ```

   **Batch 8b - User Services**:
   ```bash
   python -m pytest tests/integration/services/test_user_profile_service.py tests/integration/services/test_user_podcast_service.py tests/integration/services/test_user_notification_service.py -v --no-cov --tb=long
   ```

   (Continue with other sub-batches as needed)

2. For any failures:
   - Read the failing test file
   - Understand the test intent
   - Read the relevant service code (app/services/)
   - Fix either the test or the service code
   - Re-run to verify the fix

3. Continue until all tests pass in each sub-batch

4. Report summary of changes made for each sub-batch

**Important Rules**:
- Do NOT modify the test database credentials
- Services are the core business logic - changes may have wide impact
- Follow existing patterns in the codebase
- Use async/await properly - all DB operations are async
```

---

### PROMPT 9: API Tests (Non-Admin)

```
## Task: Fix Integration Tests - API Module (Non-Admin)

**Context**: PodForger backend integration tests - API module (excluding admin)
**Test Database**: postgresql://podforger:test@localhost:5433/podforger_test
**Working Directory**: /mnt/c/dev/podforger/backend

### Instructions:

1. Run API tests in sub-batches:

   **Batch 9a - Auth & User APIs**:
   ```bash
   python -m pytest tests/integration/api/test_auth_nextauth.py tests/integration/api/test_change_password_api.py tests/integration/api/test_user_preferences_api.py tests/integration/api/test_user_profile_api.py tests/integration/api/test_user_deletion_api.py -v --no-cov --tb=long
   ```

   **Batch 9b - Podcast APIs**:
   ```bash
   python -m pytest tests/integration/api/test_podcast_api.py tests/integration/api/test_podcast_api_f095.py tests/integration/api/test_podcast_caster_edit_fix.py tests/integration/api/test_podcast_stats_api.py tests/integration/api/test_podcast_wizard_api.py tests/integration/api/test_podcasts_f058.py tests/integration/api/test_user_podcast_api.py -v --no-cov --tb=long
   ```

   (Continue with other sub-batches as needed)

2. For any failures:
   - Read the failing test file
   - Understand the expected API behavior
   - Read the relevant route code (app/api/v1/)
   - Check Pydantic schemas (app/schemas/)
   - Fix either the test or the route code
   - Re-run to verify the fix

3. Continue until all tests pass

4. Report summary of changes made

**Important Rules**:
- Do NOT modify the test database credentials
- API routes use FastAPI with Pydantic validation
- Authentication uses JWT tokens via NextAuth.js
- Check app/api/deps.py for dependency injection
```

---

### PROMPT 10: Admin API Tests

```
## Task: Fix Integration Tests - Admin API Module

**Context**: PodForger backend integration tests - Admin API module
**Test Database**: postgresql://podforger:test@localhost:5433/podforger_test
**Working Directory**: /mnt/c/dev/podforger/backend

### Instructions:

1. Run admin API tests in sub-batches:

   **Batch 10a - Core Admin APIs**:
   ```bash
   python -m pytest tests/integration/api/admin/test_dashboard_api.py tests/integration/api/admin/test_analytics_api.py tests/integration/api/admin/test_metrics_api.py -v --no-cov --tb=long
   ```

   **Batch 10b - Admin Entity APIs**:
   ```bash
   python -m pytest tests/integration/api/admin/test_users_api.py tests/integration/api/admin/test_podcasts_api.py tests/integration/api/admin/test_episodes_api.py tests/integration/api/admin/test_casters_api.py -v --no-cov --tb=long
   ```

   (Continue with other sub-batches as needed)

2. For any failures:
   - Read the failing test file
   - Understand the expected admin behavior
   - Read the relevant admin route code (app/api/admin.py, app/api/v1/admin/)
   - Check admin-specific schemas
   - Fix either the test or the route code
   - Re-run to verify the fix

3. Continue until all tests pass

4. Report summary of changes made

**Important Rules**:
- Do NOT modify the test database credentials
- Admin endpoints require is_superuser=True
- Check RBAC permissions at app/services/rbac_service.py
```

---

## Final Verification

After fixing all batches, run the full integration test suite:

```bash
cd /mnt/c/dev/podforger/backend && source .venv/bin/activate && python -m pytest tests/integration/ -v --no-cov --tb=short
```

Expected: All tests should pass (except those in collect_ignore which are known issues).

---

## Troubleshooting

### Database Connection Issues
```bash
# Check database is running
docker ps | grep postgres-test

# Test connection
psql "postgresql://podforger:test@localhost:5433/podforger_test" -c "SELECT 1"

# Rebuild test database if needed
make test-db-rebuild
```

### Import Errors
- Check if the test file imports deprecated modules
- Update imports to use current module paths
- Check conftest.py collect_ignore for known problematic files

### Fixture Issues
- Read tests/integration/conftest.py for available fixtures
- Use TestDataFactory for creating test data
- Check tests/utils/factories.py for factory methods

---

## Appendix: File Counts by Module

```
middleware/: 1 file
core/: 3 files (1 ignored)
auth/: 3 files (2 ignored)
models/: 10 files
security/: 2 files (1 ignored)
tasks/: 12 files (2 ignored)
workers/: 4 files
services/: 54 files (10 ignored)
api/: ~60 files
api/admin/: 13 files
Root level: 15 files (6 ignored)
```

**Document Version**: 1.0
**Created**: 2025-12-25
**Author**: Claude Code AI Agent
