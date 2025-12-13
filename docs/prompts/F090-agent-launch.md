# F090 Agent Launch Sequence

**Feature**: F090 - TTS Architecture Refactoring
**Design Document**: `docs/design/DD-F090-TTS-Architecture-Refactor.md`
**Estimated Total Time**: 35-45 hours

---

## Phase Overview

| Phase | Description | Est. Hours | Dependencies |
|-------|-------------|------------|--------------|
| 1 | Create `tts_common/` shared package | 8-10 | None |
| 2 | Create `tts_vibevoice/` standalone service | 8-10 | Phase 1 |
| 3 | Refactor backend for direct DB insertion | 6-8 | Phase 1 |
| 4 | Update Docker configuration | 3-4 | Phase 2 |
| 5 | Update Chatterbox to use tts_common | 4-5 | Phase 1 |
| - | Code Review | 4-6 | All phases |

**Parallelization**: After Phase 1 completes, Phases 2, 3, and 5 can run in parallel.

---

## Agent Launch Instructions

### Phase 1: tts_common Package (MUST RUN FIRST)

```
Please implement Phase 1 of F090 - TTS Architecture Refactoring.

Read and follow the implementation prompt:
docs/prompts/F090-phase1-tts-common-implementation-prompt.md

Key requirements:
- Create tts_common/ shared package with TDD
- Include: Database, BaseJobProcessor, BaseJobWorker, health endpoints, TTSJob model
- Test coverage ≥85%
- Follow patterns from tts_chatterbox/ reference files

Create implementation report when done:
docs/reports/F090-phase1-tts-common-implementation-report.md
```

**Wait for Phase 1 completion before proceeding with Phases 2, 3, 5.**

---

### Phase 2: tts_vibevoice Service (Can run in parallel with 3, 5)

```
Please implement Phase 2 of F090 - TTS Architecture Refactoring.

Read and follow the implementation prompt:
docs/prompts/F090-phase2-vibevoice-implementation-prompt.md

Key requirements:
- Create tts_vibevoice/ standalone Docker service
- Use tts_common/ for shared infrastructure
- Extend BaseJobProcessor and BaseJobWorker
- Include VibeVoice model loading from existing tts_service/
- Test coverage ≥85%

Create implementation report when done:
docs/reports/F090-phase2-vibevoice-implementation-report.md
```

---

### Phase 3: Backend Refactor (Can run in parallel with 2, 5)

```
Please implement Phase 3 of F090 - TTS Architecture Refactoring.

Read and follow the implementation prompt:
docs/prompts/F090-phase3-backend-implementation-prompt.md

Key requirements:
- Refactor vibevoice_client.py to use direct DB insertion
- Remove all HTTP calls to tts-api
- Update vibevoice_provider.py to stub pattern
- Update all callers to pass db session
- Test coverage ≥85%

Create implementation report when done:
docs/reports/F090-phase3-backend-implementation-report.md
```

---

### Phase 4: Docker Configuration (After Phase 2)

```
Please implement Phase 4 of F090 - TTS Architecture Refactoring.

Read and follow the implementation prompt:
docs/prompts/F090-phase4-docker-implementation-prompt.md

Key requirements:
- Remove tts-api service from docker-compose
- Replace tts-worker with tts-vibevoice
- Remove AUDIO_API_URL from backend environment
- Validate configuration syntax

Create implementation report when done:
docs/reports/F090-phase4-docker-implementation-report.md
```

---

### Phase 5: Chatterbox Update (Can run in parallel with 2, 3)

```
Please implement Phase 5 of F090 - TTS Architecture Refactoring.

Read and follow the implementation prompt:
docs/prompts/F090-phase5-chatterbox-implementation-prompt.md

Key requirements:
- Add tts_common dependency to Chatterbox
- Remove local database.py (use tts_common)
- Extend BaseJobProcessor and BaseJobWorker
- Update imports throughout
- Test coverage ≥85%

Create implementation report when done:
docs/reports/F090-phase5-chatterbox-implementation-report.md
```

---

### Code Review (After all phases)

```
Please review F090 - TTS Architecture Refactoring implementation.

Read and follow the review prompt:
docs/prompts/F090-review-prompt.md

Review all phases:
- Phase 1: tts_common/
- Phase 2: tts_vibevoice/
- Phase 3: backend refactor
- Phase 4: docker config
- Phase 5: chatterbox update

Create review report:
docs/reports/F090-code-review-report.md

Include:
- Overall assessment
- Issues by severity
- Test coverage summary
- Blockers for merge
```

---

## Execution Order

### Sequential Execution (Safest)

```
Phase 1 → Phase 2 → Phase 4 → Phase 3 → Phase 5 → Review
```

### Parallel Execution (Faster)

```
Phase 1
    ├── Phase 2 → Phase 4
    ├── Phase 3
    └── Phase 5
              ↓
           Review
```

---

## Pre-Launch Checklist

Before launching implementation agents:

- [ ] Design document reviewed and approved
- [ ] Feature branch created: `feature/F090-tts-architecture-refactor`
- [ ] All reference files exist and are accessible
- [ ] Database migrations are up to date
- [ ] Docker environment is working

---

## Reference Documents

| Document | Purpose |
|----------|---------|
| `docs/design/DD-F090-TTS-Architecture-Refactor.md` | Full design specification |
| `docs/prompts/F090-phase1-tts-common-implementation-prompt.md` | Phase 1 implementation |
| `docs/prompts/F090-phase2-vibevoice-implementation-prompt.md` | Phase 2 implementation |
| `docs/prompts/F090-phase3-backend-implementation-prompt.md` | Phase 3 implementation |
| `docs/prompts/F090-phase4-docker-implementation-prompt.md` | Phase 4 implementation |
| `docs/prompts/F090-phase5-chatterbox-implementation-prompt.md` | Phase 5 implementation |
| `docs/prompts/F090-review-prompt.md` | Code review checklist |

---

## Reference Source Files

### tts_chatterbox (Primary Reference)
- `tts_chatterbox/src/chatterbox_service/db/database.py`
- `tts_chatterbox/src/chatterbox_service/worker/job_processor.py`
- `tts_chatterbox/src/chatterbox_service/worker/job_worker.py`
- `tts_chatterbox/src/chatterbox_service/api/health.py`
- `tts_chatterbox/src/chatterbox_service/main.py`

### tts_service (VibeVoice Source)
- `tts_service/core/vibevoice_client.py`
- `tts_service/worker/tts_job_processor.py`
- `tts_service/worker/tts_job_worker.py`
- `tts_service/config/settings.py`

### Backend
- `backend/app/services/vibevoice_client.py`
- `backend/app/services/tts_providers/chatterbox_provider.py`
- `backend/app/services/tts_providers/vibevoice_provider.py`

---

## Success Criteria

F090 is complete when:

1. **tts_common** package exists and is installable
2. **tts_vibevoice** service runs as standalone Docker container
3. **Backend** inserts TTS jobs directly to database
4. **Docker** configuration removes tts-api, adds tts-vibevoice
5. **Chatterbox** uses tts_common for shared code
6. **All tests** pass with ≥85% coverage
7. **Code review** passes with no critical/major issues
8. **Integration test** confirms end-to-end job flow works

---

## Rollback Plan

If issues occur during deployment:

1. **Keep old tts_service/** directory until validation complete
2. Restore `docker-compose.dev.yml.backup` if needed
3. Backend can revert to HTTP client if direct DB fails
4. Both old and new services can run simultaneously for testing

---

**Document End**
