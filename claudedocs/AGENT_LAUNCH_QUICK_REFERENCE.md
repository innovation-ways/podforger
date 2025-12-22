# Integration Test Fix - Quick Launch Reference

**Quick copy-paste prompts for launching each agent**

---

## 🚀 AGENT 1: Database Operations (HIGHEST PRIORITY)

```
Fix critical database operation errors in PodForger integration tests.

FILES: services/test_user_notification_service.py (34), services/test_webhook_service_integration.py (24), services/test_podcast_stats_service_int.py (25), services/test_schedule_run_history_service.py (21), api/test_webhooks_api_integration.py (14), services/test_email_change_service.py (7), services/test_public_podcast_service.py (4), tasks/test_cleanup_tasks_integration.py (7)

ERRORS: Database INSERT/UPDATE/SELECT operation failures

CONTEXT: PodForger uses FastAPI + SQLAlchemy 2.0 async + PostgreSQL. Database schema is in docs/db_datamodel.md (SINGLE SOURCE OF TRUTH). Models in backend/app/models/

ROOT CAUSES: Column name mismatches, incorrect table relationships, async transaction issues, fixture data using outdated fields, constraint violations

WORKFLOW:
1. cd /mnt/c/dev/podforger/backend && pytest services/test_user_notification_service.py -v
2. Analyze SQL operation error
3. Check model: backend/app/models/user_notification.py
4. Verify against docs/db_datamodel.md
5. Fix model/service/fixture
6. Repeat for each file

COMPLETION: ✅ All 132+ database tests passing, no SQL errors, fixtures valid, async transactions isolated

DO NOT STOP until every database operation test passes.
```

---

## 🚀 AGENT 2: AttributeError Fixes

```
Fix AttributeError failures in PodForger integration tests.

FILES: tasks/test_episode_tasks.py (17), api/test_admin_schedules_api_integration.py (13), services/test_episode_publishing_rate_limiter_integration.py (10), services/test_voice_file_service.py (10), services/test_email_verification_rate_limiter_integration.py (7), workers/test_scheduler_daemon_integration.py (2), services/test_caster_reference_service_int.py (2), services/test_storage_factory.py (2)

ERRORS: AttributeError when accessing object attributes

CONTEXT: Pydantic V2 schemas (backend/app/schemas/), SQLAlchemy 2.0 models (backend/app/models/)

ROOT CAUSES: Pydantic V1→V2 migration incomplete, schema field name changes, None values not handled, missing .dict()/.model_dump(), fixture objects missing fields

WORKFLOW:
1. cd /mnt/c/dev/podforger/backend && pytest tasks/test_episode_tasks.py::test_successful_content_generation -v
2. Identify missing attribute
3. Check Pydantic schema and SQLAlchemy model
4. Fix schema/model/accessor
5. Verify no regressions

COMPLETION: ✅ All 63+ AttributeError tests passing, no missing attributes, Pydantic V2 schemas correct

DO NOT STOP until every AttributeError test passes.
```

---

## 🚀 AGENT 3: TypeError Fixes

```
Fix TypeError failures in PodForger integration tests.

FILES: services/test_feedback_rate_limiter_integration.py (8), api/test_rss_sources_api_integration.py (6), services/test_integrated_classification.py (3), services/test_episode_service_detail.py (2), workers/test_scheduler_daemon_integration.py (1)

ERRORS: TypeError from incorrect function arguments or type mismatches

CONTEXT: Python 3.11+ with type hints, FastAPI auto-validates types, SQLAlchemy 2.0 requires specific types

ROOT CAUSES: Function signature changes, async functions not awaited, DateTime vs string mismatches, UUID/int/str confusion, Pydantic validation errors

WORKFLOW:
1. cd /mnt/c/dev/podforger/backend && pytest services/test_feedback_rate_limiter_integration.py -v
2. Read traceback to identify function and argument
3. Check function signature: backend/app/services/
4. Fix type mismatches, missing await, wrong arguments
5. Verify no regressions

COMPLETION: ✅ All 20+ TypeError tests passing, function signatures match, async functions awaited, type hints correct

DO NOT STOP until every TypeError test passes.
```

---

## 🚀 AGENT 4: API Response Assertions

```
Fix HTTP status code assertion failures in PodForger API tests.

FILES: api/test_admin_schedules_api_integration.py (1), api/test_podcast_wizard_api.py (2), api/v1/test_episode_publishing_f025.py (4), api/test_episode_detail_f093.py (1), api/test_podcast_api_f095.py (2), api/test_rss_sources_api_integration.py (2), api/test_podcasts_f058.py (1)

ERRORS: Expected status code (200/201/401/404) doesn't match actual response

CONTEXT: FastAPI REST API, httpx AsyncClient, NextAuth.js JWT authentication

PATTERNS:
- 201→422: Schema validation error
- 200→500: Backend exception
- 401/403→200: Auth bypass
- 404→200: Data leak

ROOT CAUSES: Request schema validation, backend exceptions, authorization not enforced, database constraints, test data setup

WORKFLOW:
1. cd /mnt/c/dev/podforger/backend && pytest api/test_podcast_wizard_api.py::test_create_podcast_success -v
2. Print response.json() to see error details
3. Identify root cause (schema/backend/auth/data)
4. Fix in backend/app/api/v1/ or backend/app/schemas/
5. Verify fix passes, no new failures

COMPLETION: ✅ All 13+ API assertion tests passing, status codes correct, schemas valid, auth enforced

DO NOT STOP until every API assertion test passes.
```

---

## 🚀 AGENT 5: ValueError & KeyError Fixes

```
Fix ValueError and KeyError failures in PodForger tests.

FILES: api/v1/test_episode_publishing_f025.py (1 ValueError), services/test_notification_service.py (1), services/test_podcast_service.py (1), tasks/test_episode_tasks.py (1), workers/test_scheduler_daemon_integration.py (1), api/test_episode_detail_f093.py (2 KeyError)

ERRORS: ValueError from invalid data, KeyError from missing dict keys

ROOT CAUSES: Pydantic validation failures, business logic validation (e.g., not found), missing keys in API response, schema changes removed fields, invalid test data

WORKFLOW:
1. cd /mnt/c/dev/podforger/backend && pytest api/test_episode_detail_f093.py -v
2. Identify problematic key/value
3. Check schema: backend/app/schemas/
4. Verify API returns expected keys
5. Fix missing fields or validation

COMPLETION: ✅ All 7+ ValueError/KeyError tests passing, expected keys present, validation correct

DO NOT STOP until every ValueError/KeyError test passes.
```

---

## 🚀 AGENT 6: Exception Group & Async

```
Fix Exception Group and async exception handling errors in PodForger tests.

FILES: api/test_admin_schedules_api_integration.py (20), api/test_rss_sources_api_integration.py (8)

ERRORS: Exception Group Traceback from async exception handling

CONTEXT: Python 3.11+ ExceptionGroup, Starlette/FastAPI wraps exceptions, SQLAlchemy 2.0 async sessions

ROOT CAUSES: Unhandled exceptions in async endpoints, database session not closed, async context managers incorrect, transaction rollback failures, missing exception handlers

WORKFLOW:
1. cd /mnt/c/dev/podforger/backend && pytest api/test_admin_schedules_api_integration.py::test_create_schedule_as_admin -v
2. Read full Exception Group traceback
3. Find original exception in group
4. Fix in backend/app/api/v1/
5. Add exception handling if needed

COMPLETION: ✅ All 28+ Exception Group tests passing, async exceptions handled, database sessions managed

DO NOT STOP until every Exception Group test passes.
```

---

## 🚀 AGENT 7: Workers & Tasks

```
Fix Celery worker and async task test failures in PodForger.

FILES: workers/test_queue_worker_integration.py (12), workers/test_tts_worker_integration.py (14), workers/test_scheduler_daemon_integration.py (remaining), tasks/test_audio_tasks_integration.py (14), tasks/test_episode_tasks.py (remaining)

ERRORS: Various worker and task integration issues

CONTEXT: Celery async tasks (episode generation, TTS), workers: backend/app/workers/, tasks: backend/app/tasks/, TTS multi-provider architecture

ROOT CAUSES: Celery task signature changes, TTS job queue schema changes (F085/F090 refactor), worker config issues, mock TTS provider setup, async task result handling

WORKFLOW:
1. cd /mnt/c/dev/podforger/backend && pytest workers/test_queue_worker_integration.py -v
2. Check worker: backend/app/workers/
3. Verify task: backend/app/tasks/
4. Check TTS job model: backend/app/models/tts_job.py
5. Fix worker/task/model

COMPLETION: ✅ All 54+ worker/task tests passing, Celery workers functional, TTS queue working

DO NOT STOP until every worker/task test passes.
```

---

## 🚀 AGENT 8: Admin APIs (No Error Message)

```
Fix admin API test failures showing "No error message" in PodForger.

FILES: api/admin/test_admin_feedback_api.py (13), api/test_admin_llm_configs_api.py (23), api/test_admin_quota_api.py (18), api/test_admin_tiers_api_integration.py (11), api/test_casters_user_api.py (20), api/test_quota_api.py (20), api/test_audio_api.py (15), api/test_articles_api.py (5)

ERRORS: "No error message" indicates setup/fixture failure before test runs

CONTEXT: Admin APIs require admin role, endpoints: backend/app/api/admin.py and backend/app/api/v1/admin/

ROOT CAUSES: Test fixtures failing to create admin user/token, database session not initialized, test DB not seeded, import errors, pytest config issues

WORKFLOW:
1. cd /mnt/c/dev/podforger/backend && pytest api/admin/test_admin_feedback_api.py::TestListFeedback::test_list_feedback_success -v -s
2. Check fixtures: backend/tests/integration/conftest.py
3. Verify admin user creation
4. Check database state
5. Fix fixture or test setup

COMPLETION: ✅ All 125+ admin API tests running (not "No error message"), fixtures working, admin auth working

DO NOT STOP until every admin API test shows clear pass/fail (not "No error message").
```

---

## 🚀 AGENT 9: Remaining Services

```
Fix remaining service integration test failures in PodForger.

FILES: services/test_brevo_email_service_integration.py (3), services/test_quota_service.py (1), services/test_rss_parser.py (1), services/test_rss_source_service_int.py (1), services/test_schedule_execution_service.py (1), services/test_usage_service.py (1), services/test_prompt_injection_validator_integration.py (1)

ERRORS: Various service-level integration issues

CONTEXT: Services in backend/app/services/, validate business logic with real database

ROOT CAUSES: External service mocking (Brevo email), business logic changes, RSS parsing updates, schedule timing issues, quota/usage calculation errors, prompt injection detection

WORKFLOW:
1. cd /mnt/c/dev/podforger/backend && pytest services/test_brevo_email_service_integration.py -v
2. Understand service: backend/app/services/<service>.py
3. Identify test vs implementation mismatch
4. Fix service/test/mock
5. Verify no side effects

COMPLETION: ✅ All 9+ service tests passing, business logic correct, external mocks working

DO NOT STOP until every service integration test passes.
```

---

## 🎯 FINAL VERIFICATION

```
Perform final verification of all integration test fixes for PodForger.

TASK:
1. Run full integration test suite:
   cd /mnt/c/dev/podforger/backend && pytest tests/integration/ -v --tb=short > test_results_final.txt

2. Generate dashboard: make test-integration

3. Compare results:
   - Previous: 403 failures, 1910 passing (79.5%)
   - Target: 0 failures, 2403 passing (100%)
   - Minimum: <20 failures, >95% pass rate

4. Document remaining issues with root cause analysis

5. Create summary report:
   - Total fixes applied
   - Pass rate improvement
   - Remaining work
   - Next steps

COMPLETION: ✅ Pass rate ≥95% (2280+ passing), critical tests passing, no DB/import errors, full report generated

Report findings to project owner.
```

---

## 📋 EXECUTION CHECKLIST

### Round 1 (Parallel):
- [ ] AGENT 1: Database Operations (CRITICAL)
- [ ] AGENT 8: Admin API "No error message"

### Round 2 (After Round 1):
- [ ] AGENT 2: AttributeError
- [ ] AGENT 3: TypeError
- [ ] AGENT 4: API Assertions

### Round 3 (After Round 2):
- [ ] AGENT 5: ValueError/KeyError
- [ ] AGENT 6: Exception Groups

### Round 4 (After Round 3):
- [ ] AGENT 7: Workers & Tasks
- [ ] AGENT 9: Remaining Services

### Final:
- [ ] FINAL VERIFICATION

---

## 💡 TIPS FOR AGENTS

1. **Start fresh**: Read `CLAUDE.md` for PodForger context
2. **TDD mindset**: Fix root causes, not symptoms
3. **Schema alignment**: `docs/db_datamodel.md` = truth
4. **Async everywhere**: All DB ops use async/await
5. **Test whole module**: Verify no regressions
6. **Document fixes**: Complex fixes need comments
7. **Report blockers**: Can't fix? Document clearly

**Current State**: 403 failures (79.5% pass)
**Target**: 0 failures (100% pass)
**Minimum**: <20 failures (>95% pass)

**Let's fix PodForger! 🚀**
