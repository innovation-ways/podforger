# Unit Test Coverage Analysis

**Generated**: 2025-12-01
**Purpose**: Prioritized module list for unit test improvement

## Coverage Summary

| Module                  | Source Files | Test Files | Coverage | Priority |
|-------------------------|-------------|------------|----------|----------|
| services/               | 63 | 34 | ~54% | HIGH |
| services/llm_clients/   | 3 | 1 | ~33% | MEDIUM |
| services/security/      | 1 | 1 | 100% | DONE |
| services/tts_providers/ | 3 | 2 | ~67% | LOW |
| auth/                   | 8 | 3 | ~38% | HIGH |
| core/                   | 11 | 2 | ~18% | HIGH |
| tasks/                  | 7 | 3 | ~43% | MEDIUM |
| schemas/                | 25 | 4 | ~16% | MEDIUM |
| workers/                | 3 | 0 | 0% | HIGH |
| models/                 | 28 | 0 | 0% | LOW |
| middleware/             | 2 | 0 | 0% | MEDIUM |
| utils/                  | 1 | 0 | 0% | LOW |

---

## Prioritized Module Breakdown

### PRIORITY 1: Critical Business Logic (Start Here)

#### 1.1 services/ - Core Services (29 files missing tests)
```
Missing unit tests for:
- article_classification_service    - article_selection_service
- audio_concatenation_service       - audio_file_service
- audio_generation_service          - audio_processing_service
- audio_storage_service             - audit_service
- billing_service                   - brevo_email_service
- caster_matching_service           - caster_reference_service
- caster_service                    - config_service
- cover_image_service               - email_change_service
- email_verification_rate_limiter   - episode_publishing_rate_limiter
- episode_scheduling_service        - expiration_service
- notification_service              - prompt_template_service
- rbac_service                      - schedule_execution_service
- storage_factory                   - stripe_service
- subscription_service              - task_executor
- task_queue_service                - vibevoice_client
- webhook_service
```

**Recommended sub-splits for services:**
- `services-audio` (6 files): audio_*, vibevoice_client
- `services-billing` (4 files): billing_service, stripe_service, subscription_service, pricing_service
- `services-episode` (4 files): episode_scheduling_service, schedule_execution_service, expiration_service, episode_publishing_rate_limiter
- `services-user` (5 files): email_*, notification_service, rbac_service
- `services-content` (4 files): article_*, caster_*, prompt_template_service
- `services-infra` (6 files): audit_service, config_service, storage_factory, task_*, webhook_service

#### 1.2 workers/ (3 files - ALL missing)
```
- queue_worker
- scheduler_daemon
- tts_worker
```

#### 1.3 auth/ (5 files missing tests)
```
Missing unit tests for:
- backend
- dependencies
- jwt_manager (partially covered by jwt_tokens)
- metrics
- user_manager
```

#### 1.4 core/ (9 files missing tests)
```
Missing unit tests for:
- celery_app
- database
- episode_context
- episode_metrics
- episode_stage
- exceptions
- feature_gates
- langfuse_client
- metrics
```

---

### PRIORITY 2: Supporting Components

#### 2.1 tasks/ (4 files missing/partial tests)
```
Missing unit tests for:
- classification_tasks
- cleanup_tasks
- episode_tasks
- rss_tasks
```

#### 2.2 schemas/ (21 files missing tests)
```
Missing unit tests for:
- admin, admin_user, billing, caster, caster_reference
- content_area, episode, episodes_generated, f058
- notification, podcast, podcast_f004, public_podcast
- quota, scheduled_task, tier, topic, user
- user_podcast, user_preference, user_profile
```

#### 2.3 middleware/ (2 files - ALL missing)
```
- cors_middleware
- request_tracing
```

---

### PRIORITY 3: Lower Priority

#### 3.1 models/ (28 files - ALL missing)
Models typically need less unit testing (integration tests cover them).
Consider testing only complex model methods/validators.

#### 3.2 utils/ (1 file missing)
```
- audio_paths
```

#### 3.3 services/tts_providers/ (1 file missing)
```
- factory
```

---

## Execution Order (Recommended)

| Order | Module | Est. Files | Command Scope |
|-------|--------|-----------|---------------|
| 1 | services-billing | 4 | `services/billing_service.py,stripe_service.py,subscription_service.py` |
| 2 | workers | 3 | `workers/` |
| 3 | auth | 5 | `auth/` |
| 4 | core | 9 | `core/` |
| 5 | services-audio | 6 | `services/audio_*.py,vibevoice_client.py` |
| 6 | services-episode | 4 | `services/*schedul*.py,*expiration*.py` |
| 7 | services-user | 5 | `services/email_*.py,notification*.py,rbac*.py` |
| 8 | services-content | 4 | `services/article_*.py,caster_*.py,prompt_template*.py` |
| 9 | services-infra | 6 | `services/audit*.py,config*.py,storage*.py,task_*.py,webhook*.py` |
| 10 | tasks | 4 | `tasks/` |
| 11 | schemas | 21 | `schemas/` (split into batches of 5-7) |
| 12 | middleware | 2 | `middleware/` |
| 13 | models | 28 | `models/` (optional, low priority) |
| 14 | utils | 1 | `utils/` |

---

## Usage

Use the prompt template at `docs/prompts/UNIT_TEST_AGENT_PROMPT.md` with:

```
MODULE_SCOPE: services-billing
SOURCE_PATH: backend/app/services
TEST_PATH: backend/tests/unit/services
FILES: billing_service.py, stripe_service.py, subscription_service.py
```
