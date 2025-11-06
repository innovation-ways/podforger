# Test Coverage Audit - PodForger System

**Date**: 2025-11-06
**Objective**: Achieve 80%+ test coverage across all modules
**Status**: In Progress

---

## Executive Summary

### Current State
- **Backend**: 140+ modules, 89 test files
- **Frontend**: 95+ components, 40 E2E test files
- **TTS Service**: 25+ modules, 6 test files
- **Target**: 80% coverage minimum for all modules

---

## Backend Modules Inventory (140+ modules)

### 1. API Routes (31 modules) - `/backend/app/api/`

#### REST API v0 (Legacy) - 4 modules
| Module | Path | Tests | Coverage | Status |
|--------|------|-------|----------|--------|
| auth.py | `/backend/app/api/routes/auth.py` | ❓ | ❓ | PENDING |
| users.py | `/backend/app/api/routes/users.py` | ❓ | ❓ | PENDING |
| episodes.py | `/backend/app/api/routes/episodes.py` | ✅ `/backend/tests/unit/api/test_episodes.py` | ❓ | PENDING |
| topics.py | `/backend/app/api/routes/topics.py` | ❓ | ❓ | PENDING |

#### REST API v1 - Admin (7 modules)
| Module | Path | Tests | Coverage | Status |
|--------|------|-------|----------|--------|
| casters.py | `/backend/app/api/v1/admin/casters.py` | ✅ `/backend/tests/integration/api/test_admin_casters_api.py` | ❓ | PENDING |
| episodes.py | `/backend/app/api/v1/admin/episodes.py` | ❓ | ❓ | PENDING |
| llm_configs.py | `/backend/app/api/v1/admin/llm_configs.py` | ✅ `/backend/tests/integration/test_llm_config_api.py` | ❓ | PENDING |
| podcasts.py | `/backend/app/api/v1/admin/podcasts.py` | ❓ | ❓ | PENDING |
| rss_sources.py | `/backend/app/api/v1/admin/rss_sources.py` | ❓ | ❓ | PENDING |
| users.py | `/backend/app/api/v1/admin/users.py` | ✅ `/backend/tests/integration/api/test_admin_users_api.py` | ❓ | PENDING |
| launch_processes.py | `/backend/app/api/v1/admin/launch_processes.py` | ✅ `/backend/tests/integration/test_launch_processes_api.py` | ❓ | PENDING |

#### REST API v1 - Public (20 modules)
| Module | Path | Tests | Coverage | Status |
|--------|------|-------|----------|--------|
| audio.py | `/backend/app/api/v1/audio.py` | ❓ | ❓ | PENDING |
| articles.py | `/backend/app/api/v1/articles.py` | ❓ | ❓ | PENDING |
| casters.py | `/backend/app/api/v1/casters.py` | ❓ | ❓ | PENDING |
| caster_references.py | `/backend/app/api/v1/caster_references.py` | ✅ `/backend/tests/integration/api/test_caster_reference_api.py` | ❓ | PENDING |
| content_areas.py | `/backend/app/api/v1/content_areas.py` | ❓ | ❓ | PENDING |
| episodes.py | `/backend/app/api/v1/episodes.py` | ✅ `/backend/tests/integration/test_episode_api.py` | ❓ | PENDING |
| llm_configs.py | `/backend/app/api/v1/llm_configs.py` | ❓ | ❓ | PENDING |
| podcasts.py | `/backend/app/api/v1/podcasts.py` | ✅ `/backend/tests/integration/api/test_podcast_api.py` | ❓ | PENDING |
| podcasts_f004.py | `/backend/app/api/v1/podcasts_f004.py` | ❓ | ❓ | PENDING |
| podcast_schedules.py | `/backend/app/api/v1/podcast_schedules.py` | ❓ | ❓ | PENDING |
| public_podcasts.py | `/backend/app/api/v1/public_podcasts.py` | ✅ `/backend/tests/integration/api/test_public_podcast_api.py` | ❓ | PENDING |
| rss_sources.py | `/backend/app/api/v1/rss_sources.py` | ❓ | ❓ | PENDING |
| topics.py | `/backend/app/api/v1/topics.py` | ✅ `/backend/tests/integration/api/test_topic_api.py` | ❓ | PENDING |
| user_podcasts.py | `/backend/app/api/v1/user_podcasts.py` | ✅ `/backend/tests/integration/api/test_user_podcast_api.py` | ❓ | PENDING |
| user_profile.py | `/backend/app/api/v1/user_profile.py` | ✅ `/backend/tests/integration/api/test_user_profile_api.py` | ❓ | PENDING |
| admin_schedules.py | `/backend/app/api/v1/admin_schedules.py` | ❓ | ❓ | PENDING |
| dependencies.py | `/backend/app/api/v1/dependencies.py` | ❓ | ❓ | PENDING |

---

### 2. Models (20 modules) - `/backend/app/models/`

| Module | Path | Tests | Coverage | Status |
|--------|------|-------|----------|--------|
| associations.py | `/backend/app/models/associations.py` | ❓ | ❓ | PENDING |
| audio.py | `/backend/app/models/audio.py` | ❓ | ❓ | PENDING |
| audit.py | `/backend/app/models/audit.py` | ❓ | ❓ | PENDING |
| caster.py | `/backend/app/models/caster.py` | ❓ | ❓ | PENDING |
| caster_reference.py | `/backend/app/models/caster_reference.py` | ❓ | ❓ | PENDING |
| classification.py | `/backend/app/models/classification.py` | ❓ | ❓ | PENDING |
| content_area.py | `/backend/app/models/content_area.py` | ❓ | ❓ | PENDING |
| episode.py | `/backend/app/models/episode.py` | ✅ `/backend/tests/unit/models/test_episode_model.py` | ❓ | PENDING |
| llm.py | `/backend/app/models/llm.py` | ✅ `/backend/tests/unit/models/test_llm_models.py` | ❓ | PENDING |
| llm_extended.py | `/backend/app/models/llm_extended.py` | ❓ | ❓ | PENDING |
| podcast.py | `/backend/app/models/podcast.py` | ✅ `/backend/tests/unit/models/test_podcast_model.py` | ❓ | PENDING |
| rss.py | `/backend/app/models/rss.py` | ✅ `/backend/tests/unit/models/test_rss_models.py` | ❓ | PENDING |
| scheduled_task.py | `/backend/app/models/scheduled_task.py` | ❓ | ❓ | PENDING |
| task_queue.py | `/backend/app/models/task_queue.py` | ❓ | ❓ | PENDING |
| task_system.py | `/backend/app/models/task_system.py` | ❓ | ❓ | PENDING |
| topic.py | `/backend/app/models/topic.py` | ❓ | ❓ | PENDING |
| tts_job.py | `/backend/app/models/tts_job.py` | ✅ `/tests/unit/models/test_tts_job.py` | ❓ | PENDING |
| user.py | `/backend/app/models/user.py` | ✅ `/backend/tests/unit/models/test_user_model.py` | ❓ | PENDING |
| user_preference.py | `/backend/app/models/user_preference.py` | ❓ | ❓ | PENDING |

---

### 3. Schemas (19 modules) - `/backend/app/schemas/`

| Module | Path | Tests | Coverage | Status |
|--------|------|-------|----------|--------|
| caster.py | `/backend/app/schemas/caster.py` | ❓ | ❓ | PENDING |
| caster_reference.py | `/backend/app/schemas/caster_reference.py` | ❓ | ❓ | PENDING |
| content_area.py | `/backend/app/schemas/content_area.py` | ❓ | ❓ | PENDING |
| episode.py | `/backend/app/schemas/episode.py` | ❓ | ❓ | PENDING |
| llm_config.py | `/backend/app/schemas/llm_config.py` | ✅ `/backend/tests/unit/schemas/test_llm_config_schema.py` | ❓ | PENDING |
| podcast.py | `/backend/app/schemas/podcast.py` | ❓ | ❓ | PENDING |
| podcast_f004.py | `/backend/app/schemas/podcast_f004.py` | ❓ | ❓ | PENDING |
| public_podcast.py | `/backend/app/schemas/public_podcast.py` | ❓ | ❓ | PENDING |
| scheduled_task.py | `/backend/app/schemas/scheduled_task.py` | ❓ | ❓ | PENDING |
| topic.py | `/backend/app/schemas/topic.py` | ❓ | ❓ | PENDING |
| user.py | `/backend/app/schemas/user.py` | ❓ | ❓ | PENDING |
| user_podcast.py | `/backend/app/schemas/user_podcast.py` | ❓ | ❓ | PENDING |
| user_preference.py | `/backend/app/schemas/user_preference.py` | ❓ | ❓ | PENDING |
| user_profile.py | `/backend/app/schemas/user_profile.py` | ❓ | ❓ | PENDING |

---

### 4. Services (43 modules) - `/backend/app/services/`

#### LLM Clients (3 modules)
| Module | Path | Tests | Coverage | Status |
|--------|------|-------|----------|--------|
| anthropic_client.py | `/backend/app/services/llm_clients/anthropic_client.py` | ✅ `/backend/tests/unit/services/test_llm_clients.py` | ❓ | PENDING |
| ollama_client.py | `/backend/app/services/llm_clients/ollama_client.py` | ✅ `/backend/tests/unit/services/test_llm_clients.py` | ❓ | PENDING |
| openai_client.py | `/backend/app/services/llm_clients/openai_client.py` | ✅ `/backend/tests/unit/services/test_llm_clients.py` | ❓ | PENDING |

#### Security (1 module)
| Module | Path | Tests | Coverage | Status |
|--------|------|-------|----------|--------|
| url_validator.py | `/backend/app/services/security/url_validator.py` | ❓ | ❓ | PENDING |

#### Core Services (39 modules)
| Module | Path | Tests | Coverage | Status |
|--------|------|-------|----------|--------|
| article_classification_service.py | `/backend/app/services/article_classification_service.py` | ✅ `/backend/tests/unit/services/test_article_classification_service.py` | ❓ | PENDING |
| article_selection_service.py | `/backend/app/services/article_selection_service.py` | ✅ `/backend/tests/unit/services/test_article_selection_service.py` | ❓ | PENDING |
| audio_concatenation_service.py | `/backend/app/services/audio_concatenation_service.py` | ✅ `/backend/tests/unit/test_audio_concatenation_service.py` | ❓ | PENDING |
| audio_file_service.py | `/backend/app/services/audio_file_service.py` | ✅ `/backend/tests/unit/test_audio_file_service.py` | ❓ | PENDING |
| audio_generation_service.py | `/backend/app/services/audio_generation_service.py` | ✅ `/backend/tests/unit/test_audio_generation_service.py` | ❓ | PENDING |
| audio_processing_service.py | `/backend/app/services/audio_processing_service.py` | ✅ `/backend/tests/unit/test_audio_processing_service.py` | ❓ | PENDING |
| audio_storage_service.py | `/backend/app/services/audio_storage_service.py` | ✅ `/backend/tests/unit/test_audio_storage_service.py` | ❓ | PENDING |
| audit_service.py | `/backend/app/services/audit_service.py` | ✅ `/backend/tests/unit/services/test_audit_service.py` | ❓ | PENDING |
| caster_matching_service.py | `/backend/app/services/caster_matching_service.py` | ✅ `/backend/tests/unit/services/test_caster_matching_service.py` | ❓ | PENDING |
| caster_reference_service.py | `/backend/app/services/caster_reference_service.py` | ✅ `/backend/tests/unit/services/test_caster_reference_service.py` | ❓ | PENDING |
| caster_service.py | `/backend/app/services/caster_service.py` | ✅ `/backend/tests/unit/services/test_caster_service.py` | ❓ | PENDING |
| classification_job_service.py | `/backend/app/services/classification_job_service.py` | ✅ `/backend/tests/unit/services/test_classification_job_service.py` | ❓ | PENDING |
| content_extractor.py | `/backend/app/services/content_extractor.py` | ✅ `/backend/tests/unit/services/test_content_extractor.py` | ❓ | PENDING |
| email_alerting.py | `/backend/app/services/email_alerting.py` | ✅ `/backend/tests/unit/services/test_email_alerting.py` | ❓ | PENDING |
| episode_service.py | `/backend/app/services/episode_service.py` | ✅ Multiple | ❓ | PENDING |
| episode_state_machine.py | `/backend/app/services/episode_state_machine.py` | ✅ `/backend/tests/unit/services/test_episode_state_machine.py` | ❓ | PENDING |
| episode_workflow_service.py | `/backend/app/services/episode_workflow_service.py` | ❓ | ❓ | PENDING |
| fetch_job_service.py | `/backend/app/services/fetch_job_service.py` | ✅ `/backend/tests/unit/services/test_fetch_job_service.py` | ❓ | PENDING |
| llm_config_selector.py | `/backend/app/services/llm_config_selector.py` | ✅ `/backend/tests/unit/services/test_llm_config_selector.py` | ❓ | PENDING |
| llm_config_service.py | `/backend/app/services/llm_config_service.py` | ✅ `/backend/tests/unit/services/test_llm_config_service.py` | ❓ | PENDING |
| local_audio_storage_service.py | `/backend/app/services/local_audio_storage_service.py` | ❓ | ❓ | PENDING |
| podcast_service.py | `/backend/app/services/podcast_service.py` | ✅ `/backend/tests/unit/services/test_podcast_service.py` | ❓ | PENDING |
| prompt_injection_validator.py | `/backend/app/services/prompt_injection_validator.py` | ✅ `/backend/tests/unit/services/test_prompt_injection_validator.py` | ❓ | PENDING |
| public_podcast_service.py | `/backend/app/services/public_podcast_service.py` | ✅ `/backend/tests/unit/services/test_public_podcast_service.py` | ❓ | PENDING |
| rbac_service.py | `/backend/app/services/rbac_service.py` | ❓ | ❓ | PENDING |
| rss_parser.py | `/backend/app/services/rss_parser.py` | ✅ `/backend/tests/unit/services/test_rss_parser.py` | ❓ | PENDING |
| rss_source_service.py | `/backend/app/services/rss_source_service.py` | ✅ `/backend/tests/unit/services/test_rss_source_service.py` | ❓ | PENDING |
| script_generation_service.py | `/backend/app/services/script_generation_service.py` | ✅ `/backend/tests/unit/services/test_script_generation_service.py` | ❓ | PENDING |
| storage_factory.py | `/backend/app/services/storage_factory.py` | ❓ | ❓ | PENDING |
| task_executor.py | `/backend/app/services/task_executor.py` | ✅ `/backend/tests/unit/tasks/test_task_executor.py` | ❓ | PENDING |
| task_queue_service.py | `/backend/app/services/task_queue_service.py` | ✅ `/backend/tests/unit/tasks/test_task_queue_service.py` | ❓ | PENDING |
| task_scheduler.py | `/backend/app/services/task_scheduler.py` | ✅ `/backend/tests/unit/tasks/test_task_scheduler.py` | ❓ | PENDING |
| topic_discovery_service.py | `/backend/app/services/topic_discovery_service.py` | ✅ `/backend/tests/unit/services/test_topic_discovery_service.py` | ❓ | PENDING |
| tts_validator.py | `/backend/app/services/tts_validator.py` | ❓ | ❓ | PENDING |
| user_podcast_service.py | `/backend/app/services/user_podcast_service.py` | ✅ `/backend/tests/unit/services/test_user_podcast_service.py` | ❓ | PENDING |
| user_profile_service.py | `/backend/app/services/user_profile_service.py` | ✅ `/backend/tests/unit/services/test_user_profile_service.py` | ❓ | PENDING |
| vibevoice_client.py | `/backend/app/services/vibevoice_client.py` | ✅ `/backend/tests/unit/test_vibevoice_client.py` | ❓ | PENDING |
| voice_file_service.py | `/backend/app/services/voice_file_service.py` | ✅ `/backend/tests/unit/services/test_voice_file_service.py` | ❓ | PENDING |

---

### 5. Core Infrastructure (9 modules) - `/backend/app/core/`

| Module | Path | Tests | Coverage | Status |
|--------|------|-------|----------|--------|
| config.py | `/backend/app/core/config.py` | ❓ | ❓ | PENDING |
| database.py | `/backend/app/core/database.py` | ❓ | ❓ | PENDING |
| logging.py | `/backend/app/core/logging.py` | ✅ `/backend/tests/unit/core/test_logging.py` | ❓ | PENDING |
| metrics.py | `/backend/app/core/metrics.py` | ❓ | ❓ | PENDING |
| celery_app.py | `/backend/app/core/celery_app.py` | ❓ | ❓ | PENDING |
| langfuse_client.py | `/backend/app/core/langfuse_client.py` | ❓ | ❓ | PENDING |
| episode_context.py | `/backend/app/core/episode_context.py` | ✅ `/backend/tests/unit/core/test_episode_context.py` | ❓ | PENDING |
| episode_stage.py | `/backend/app/core/episode_stage.py` | ✅ `/backend/tests/unit/core/test_episode_stage.py` | ❓ | PENDING |
| episode_metrics.py | `/backend/app/core/episode_metrics.py` | ❓ | ❓ | PENDING |

---

### 6. Authentication & Authorization (9 modules) - `/backend/app/auth/`

| Module | Path | Tests | Coverage | Status |
|--------|------|-------|----------|--------|
| backend.py | `/backend/app/auth/backend.py` | ❓ | ❓ | PENDING |
| dependencies.py | `/backend/app/auth/dependencies.py` | ❓ | ❓ | PENDING |
| jwt_manager.py | `/backend/app/auth/jwt_manager.py` | ✅ `/backend/tests/unit/auth/test_jwt_tokens.py` | ❓ | PENDING |
| metrics.py | `/backend/app/auth/metrics.py` | ❓ | ❓ | PENDING |
| password.py | `/backend/app/auth/password.py` | ❓ | ❓ | PENDING |
| password_validator.py | `/backend/app/auth/password_validator.py` | ✅ `/backend/tests/unit/auth/test_password_validation.py` | ❓ | PENDING |
| permissions.py | `/backend/app/auth/permissions.py` | ❓ | ❓ | PENDING |
| user_manager.py | `/backend/app/auth/user_manager.py` | ❓ | ❓ | PENDING |

---

### 7. Middleware & Dependencies (3 modules)

| Module | Path | Tests | Coverage | Status |
|--------|------|-------|----------|--------|
| request_tracing.py | `/backend/app/middleware/request_tracing.py` | ✅ `/backend/tests/unit/middleware/test_request_tracing.py` | ❓ | PENDING |
| audit.py | `/backend/app/dependencies/audit.py` | ❓ | ❓ | PENDING |

---

### 8. Tasks (6 modules) - `/backend/app/tasks/`

| Module | Path | Tests | Coverage | Status |
|--------|------|-------|----------|--------|
| audio_tasks.py | `/backend/app/tasks/audio_tasks.py` | ❓ | ❓ | PENDING |
| classification_tasks.py | `/backend/app/tasks/classification_tasks.py` | ❓ | ❓ | PENDING |
| episode_tasks.py | `/backend/app/tasks/episode_tasks.py` | ❓ | ❓ | PENDING |
| example_tasks.py | `/backend/app/tasks/example_tasks.py` | ❓ | ❓ | PENDING |
| registry.py | `/backend/app/tasks/registry.py` | ❓ | ❓ | PENDING |
| rss_tasks.py | `/backend/app/tasks/rss_tasks.py` | ❓ | ❓ | PENDING |

---

### 9. Workers (3 modules) - `/backend/app/workers/`

| Module | Path | Tests | Coverage | Status |
|--------|------|-------|----------|--------|
| queue_worker.py | `/backend/app/workers/queue_worker.py` | ❓ | ❓ | PENDING |
| scheduler_daemon.py | `/backend/app/workers/scheduler_daemon.py` | ❓ | ❓ | PENDING |

---

### 10. Entry Points (1 module)

| Module | Path | Tests | Coverage | Status |
|--------|------|-------|----------|--------|
| main.py | `/backend/app/main.py` | ❓ | ❓ | PENDING |

---

## TTS Service Modules Inventory (25+ modules)

### 1. Core TTS Components (3 modules) - `/tts_service/core/`

| Module | Path | Tests | Coverage | Status |
|--------|------|-------|----------|--------|
| audio_processor.py | `/tts_service/core/audio_processor.py` | ✅ `/tts_service/tests/unit/test_audio_processor.py` | ❓ | PENDING |
| episode_concatenator.py | `/tts_service/core/episode_concatenator.py` | ✅ `/tts_service/tests/unit/test_episode_concatenator.py` | ❓ | PENDING |
| vibevoice_client.py | `/tts_service/core/vibevoice_client.py` | ✅ `/tts_service/tests/unit/test_vibevoice_client.py` | ❓ | PENDING |

---

### 2. API Endpoints (2 modules) - `/tts_service/api/`

| Module | Path | Tests | Coverage | Status |
|--------|------|-------|----------|--------|
| tts_jobs.py | `/tts_service/api/tts_jobs.py` | ✅ `/tests/unit/api/test_tts_jobs_api.py` | ❓ | PENDING |

---

### 3. Database Layer (2 modules) - `/tts_service/db/`

| Module | Path | Tests | Coverage | Status |
|--------|------|-------|----------|--------|
| database.py | `/tts_service/db/database.py` | ✅ `/tts_service/tests/unit/test_database.py` | ❓ | PENDING |
| queries.py | `/tts_service/db/queries.py` | ❓ | ❓ | PENDING |

---

### 4. Worker System (4 modules) - `/tts_service/worker/`

| Module | Path | Tests | Coverage | Status |
|--------|------|-------|----------|--------|
| main.py | `/tts_service/worker/main.py` | ❓ | ❓ | PENDING |
| tts_job_worker.py | `/tts_service/worker/tts_job_worker.py` | ❓ | ❓ | PENDING |
| tts_job_processor.py | `/tts_service/worker/tts_job_processor.py` | ❓ | ❓ | PENDING |
| segment_processor.py | `/tts_service/worker/segment_processor.py` | ✅ `/tts_service/tests/unit/test_segment_processor.py` | ❓ | PENDING |

---

### 5. Configuration (2 modules) - `/tts_service/config/`

| Module | Path | Tests | Coverage | Status |
|--------|------|-------|----------|--------|
| settings.py | `/tts_service/config/settings.py` | ❓ | ❓ | PENDING |

---

### 6. Storage (1 module) - `/tts_service/storage/`

| Module | Path | Tests | Coverage | Status |
|--------|------|-------|----------|--------|
| file_storage.py | `/tts_service/storage/file_storage.py` | ✅ `/tts_service/tests/unit/test_file_storage.py` | ❓ | PENDING |

---

### 7. Entry Points (4 modules)

| Module | Path | Tests | Coverage | Status |
|--------|------|-------|----------|--------|
| api_server.py | `/tts_service/api_server.py` | ❓ | ❓ | PENDING |
| healthcheck.py | `/tts_service/healthcheck.py` | ❓ | ❓ | PENDING |
| test_tts.py | `/tts_service/test_tts.py` | N/A | N/A | TEST FILE |
| convert_to_mp3.py | `/tts_service/convert_to_mp3.py` | ❓ | ❓ | PENDING |

---

## Frontend Components Inventory (95+ components)

### E2E Test Coverage (40 test files)
- Authentication flows: ✅ Covered (login, register, password reset, logout)
- Dashboard: ✅ Covered (7 dashboard tests)
- Podcast wizard: ✅ Covered (5 wizard tests)
- Episode management: ✅ Covered (detail, list)
- Admin panel: ✅ Covered
- Accessibility: ✅ Covered
- Protected routes: ✅ Covered
- Theme toggle: ✅ Covered

**Note**: Frontend uses E2E tests (Playwright) instead of unit tests for React components

---

## Summary Statistics

### Backend
- **Total Modules**: 140+
- **Modules with Tests**: ~60 (43%)
- **Modules without Tests**: ~80 (57%)
- **Target Coverage**: 80% per module

### TTS Service
- **Total Modules**: 25+
- **Modules with Tests**: 6 (24%)
- **Modules without Tests**: ~19 (76%)
- **Target Coverage**: 80% per module

### Frontend
- **Total Components**: 95+
- **E2E Test Files**: 40
- **Coverage**: Good E2E coverage, but unit tests may be needed

---

## Next Steps

1. ✅ Run coverage reports for backend and TTS service
2. ⏳ Identify modules with <80% coverage
3. ⏳ Check for any .skip() markers in tests
4. ⏳ Implement missing unit tests
5. ⏳ Enhance integration test coverage
6. ⏳ Validate final coverage metrics

---

## Coverage Command

```bash
# Backend
cd /home/user/podforger/backend
pytest --cov=app --cov-report=html --cov-report=term-missing --cov-report=xml

# TTS Service
cd /home/user/podforger/tts_service
pytest --cov=. --cov-report=html --cov-report=term-missing --cov-report=xml

# Root Integration Tests
cd /home/user/podforger
pytest tests/ --cov=backend/app --cov=tts_service --cov-report=html --cov-report=term-missing
```
