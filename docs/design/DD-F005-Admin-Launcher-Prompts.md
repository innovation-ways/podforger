# DD-F005 Admin Enhancement - Launcher Prompts

**Document ID**: `DD-F005-Admin-Launcher-Prompts`
**Project**: PodForger Admin Panel Enhancement
**Created**: 2025-11-07
**Status**: APPROVED

---

## Overview

This document provides **ready-to-use copy-paste prompts** to launch all 6 AI developers in parallel for DD-F005 Admin Enhancement implementation.

**Purpose**: Enable simultaneous parallel development by 6 independent AI developers with minimal setup.

---

## Prerequisites

Before launching any developer, ensure:

1. ✅ All design documents generated (12 technical + 2 coordination)
2. ✅ Database schema unchanged (no new migrations needed)
3. ✅ Existing admin endpoints operational
4. ✅ Development environment accessible

---

## Launch Instructions

### How to Use These Prompts

1. **Copy entire prompt** for the desired developer (DEV01-06)
2. **Paste into Claude Code** or your AI development environment
3. **AI will read** the referenced design documents automatically
4. **AI will implement** following TDD discipline
5. **Monitor progress** via TODO tracking

### Parallel Launch Strategy

Launch all 6 developers **simultaneously** in separate sessions:
- ✅ No dependencies between developers
- ✅ Each works on dedicated files
- ✅ Integration happens in DD-F006 (Week 4)

---

## DEV01: Dashboard (Phase 1)

**Copy this entire prompt:**

```
You are DEV01 implementing the Admin Dashboard for PodForger (DD-F005 Phase 1).

REQUIRED READING (Read in this order):
1. docs/design/DD-F005-Admin-AI-DEV-Guidelines.md - Your role and standards
2. docs/design/DD-F005-Admin-Phase1-Step1-Dashboard-Backend.md - Backend specification
3. docs/design/DD-F005-Admin-Phase1-Step2-Dashboard-Frontend.md - Frontend specification
4. docs/prompts/DD-F005-Admin-DEV01-Implementation-Prompt.md - Implementation guide
5. CLAUDE.md - TDD requirements and quality standards
6. docs/db_datamodel.md - Database schema (tables: podcasts, users, episodes, task_queue, audit_logs)

YOUR TASK:
Implement Admin Dashboard including:
- Backend: 3 API endpoints (stats, recent activity, quick actions)
- Frontend: Dashboard homepage with 4 sections (stats cards, activity feed, quick actions, charts)
- Real-time updates: Auto-refresh toggle (Off, 10s, 30s, 60s)
- Charts: Episode trends (line), task breakdown (pie), user growth (line)
- Database indexes: For performance optimization

TDD MANDATORY:
1. Write ALL tests FIRST (RED phase)
2. Implement to pass tests (GREEN phase)
3. Refactor for quality (REFACTOR phase)
4. Target: 25 backend tests, 15 frontend tests, 80%+ coverage

TIME ESTIMATE: 6-8 hours

Proceed with the implementation using TDD methodology and dont stop until all your tasks are finished.
```

---

## DEV02: Podcasts CRUD (Phase 2, Steps 1-2)

**Copy this entire prompt:**

```
You are DEV02 implementing Podcasts Full CRUD for PodForger (DD-F005 Phase 2, Steps 1-2).

REQUIRED READING (Read in this order):
1. docs/design/DD-F005-Admin-AI-DEV-Guidelines.md - Your role and standards
2. docs/design/DD-F005-Admin-Phase2-Step1-Podcasts-CRUD-Backend.md - Backend specification
3. docs/design/DD-F005-Admin-Phase2-Step2-Podcasts-CRUD-Frontend.md - Frontend specification
4. docs/prompts/DD-F005-Admin-DEV02-Implementation-Prompt.md - Implementation guide
5. CLAUDE.md - TDD requirements and quality standards
6. docs/db_datamodel.md - Database schema (tables: podcasts, casters, content_areas, rss_sources)

YOUR TASK:
Upgrade Podcasts from read-only to full CRUD:
- Backend: 6 endpoints (create, update, delete, duplicate, bulk delete, bulk update)
- Frontend: Create/Edit forms, List with actions, bulk selection UI
- Features: Archive instead of delete, duplicate with all relations
- Validation: All podcast wizard rules enforced

TDD MANDATORY:
1. Write ALL tests FIRST (RED phase)
2. Implement to pass tests (GREEN phase)
3. Refactor for quality (REFACTOR phase)
4. Target: 20 backend tests, 15 frontend tests, 80%+ coverage

TIME ESTIMATE: 6-8 hours

Proceed with the implementation using TDD methodology and dont stop until all your tasks are finished.
```

---

## DEV03: Episodes CRUD (Phase 2, Steps 3-4)

**Copy this entire prompt:**

```
You are DEV03 implementing Episodes Full CRUD for PodForger (DD-F005 Phase 2, Steps 3-4).

REQUIRED READING (Read in this order):
1. docs/design/DD-F005-Admin-AI-DEV-Guidelines.md - Your role and standards
2. docs/design/DD-F005-Admin-Phase2-Step3-Episodes-CRUD-Backend.md - Backend specification
3. docs/design/DD-F005-Admin-Phase2-Step4-Episodes-CRUD-Frontend.md - Frontend specification
4. docs/prompts/DD-F005-Admin-DEV03-Implementation-Prompt.md - Implementation guide
5. CLAUDE.md - TDD requirements and quality standards
6. docs/db_datamodel.md - Database schema (tables: episodes, episode_segments, episode_topics, topics)

YOUR TASK:
Upgrade Episodes from read-only to full CRUD with state management:
- Backend: 7 endpoints (create, update, delete, state transition, retry generation, bulk delete, bulk state update)
- Frontend: Create/Edit forms with state dropdown, List with actions, bulk selection UI
- State machine: Manual transitions between 11 episode states
- Features: Retry failed generations, bulk operations

NOTE: You can reference DEV02's CRUD patterns but implement independently (similar React-Admin structures).

TDD MANDATORY:
1. Write ALL tests FIRST (RED phase)
2. Implement to pass tests (GREEN phase)
3. Refactor for quality (REFACTOR phase)
4. Target: 25 backend tests, 15 frontend tests, 80%+ coverage

TIME ESTIMATE: 8-10 hours

Proceed with the implementation using TDD methodology and dont stop until all your tasks are finished.
```

---

## DEV04: Task Queue Monitoring (Phase 3)

**Copy this entire prompt:**

```
You are DEV04 implementing Task Queue Monitoring for PodForger (DD-F005 Phase 3).

REQUIRED READING (Read in this order):
1. docs/design/DD-F005-Admin-AI-DEV-Guidelines.md - Your role and standards
2. docs/design/DD-F005-Admin-Phase3-Step1-TaskQueue-Backend.md - Backend specification
3. docs/design/DD-F005-Admin-Phase3-Step2-TaskQueue-Frontend.md - Frontend specification
4. docs/prompts/DD-F005-Admin-DEV04-Implementation-Prompt.md - Implementation guide
5. CLAUDE.md - TDD requirements and quality standards
6. docs/db_datamodel.md - Database schema (tables: task_queue, scheduled_tasks)

YOUR TASK:
Implement Task Queue & Scheduled Tasks monitoring:
- Backend: 9 endpoints (task queue list/details/cancel/retry, scheduled tasks full CRUD, test execution)
- Frontend: Task Queue List/Show with polling (5-second intervals), Scheduled Tasks CRUD, progress bars
- Real-time updates: Polling-based (no WebSocket/SSE)
- Features: Filter by status/type, cancel running tasks, retry failed tasks

TDD MANDATORY:
1. Write ALL tests FIRST (RED phase)
2. Implement to pass tests (GREEN phase)
3. Refactor for quality (REFACTOR phase)
4. Target: 30 backend tests, 20 frontend tests, 80%+ coverage

TIME ESTIMATE: 8-10 hours

Proceed with the implementation using TDD methodology and dont stop until all your tasks are finished.
```

---

## DEV05: Audit & Security (Phase 4)

**Copy this entire prompt:**

```
You are DEV05 implementing Audit Logs & Security Monitoring for PodForger (DD-F005 Phase 4).

REQUIRED READING (Read in this order):
1. docs/design/DD-F005-Admin-AI-DEV-Guidelines.md - Your role and standards
2. docs/design/DD-F005-Admin-Phase4-Step1-AuditSecurity-Backend.md - Backend specification
3. docs/design/DD-F005-Admin-Phase4-Step2-AuditSecurity-Frontend.md - Frontend specification
4. docs/prompts/DD-F005-Admin-DEV05-Implementation-Prompt.md - Implementation guide
5. CLAUDE.md - TDD requirements and quality standards
6. docs/db_datamodel.md - Database schema (tables: audit_logs, security_incidents, users)

YOUR TASK:
Implement Audit Logs & Security Incidents monitoring:
- Backend: 5 endpoints (audit logs list/export, security incidents list/update, user security profile)
- Frontend: Audit Logs List/Show with CSV export, Security Incidents List/Edit, filters
- CSV Export: Utility functions for audit logs and analytics
- Features: Filter by user/action/date, severity-based color coding, resolution tracking

TDD MANDATORY:
1. Write ALL tests FIRST (RED phase)
2. Implement to pass tests (GREEN phase)
3. Refactor for quality (REFACTOR phase)
4. Target: 25 backend tests, 20 frontend tests, 80%+ coverage

TIME ESTIMATE: 6-8 hours

Proceed with the implementation using TDD methodology and dont stop until all your tasks are finished.
```

---

## DEV06: Analytics (Phase 5)

**Copy this entire prompt:**

```
You are DEV06 implementing Analytics Dashboards for PodForger (DD-F005 Phase 5).

REQUIRED READING (Read in this order):
1. docs/design/DD-F005-Admin-AI-DEV-Guidelines.md - Your role and standards
2. docs/design/DD-F005-Admin-Phase5-Step1-Analytics-Backend.md - Backend specification
3. docs/design/DD-F005-Admin-Phase5-Step2-Analytics-Frontend.md - Frontend specification
4. docs/prompts/DD-F005-Admin-DEV06-Implementation-Prompt.md - Implementation guide
5. CLAUDE.md - TDD requirements and quality standards
6. docs/db_datamodel.md - Database schema (tables: llm_usage_logs, episodes, rss_fetch_jobs, users)

YOUR TASK:
Implement Analytics dashboards:
- Backend: 4 endpoints (LLM costs, episode stats, RSS health, user activity)
- Frontend: 4 analytics dashboards with Recharts (bar, line, pie charts)
- LLM Costs: Track Ollama as $0, OpenAI/Anthropic with actual costs
- Features: Date range filters (Today, 3 days, 7 days, 30 days, custom), CSV export

TDD MANDATORY:
1. Write ALL tests FIRST (RED phase)
2. Implement to pass tests (GREEN phase)
3. Refactor for quality (REFACTOR phase)
4. Target: 25 backend tests, 20 frontend tests, 80%+ coverage

TIME ESTIMATE: 8-10 hours

Proceed with the implementation using TDD methodology and dont stop until all your tasks are finished.
```

---

## Monitoring Progress

### Per Developer

Each developer should:
1. ✅ Confirm reading all documents
2. ✅ Use TodoWrite to track tasks (3+ items = mandatory)
3. ✅ Follow TDD: RED → GREEN → REFACTOR
4. ✅ Run tests frequently: `pytest tests/unit/api/admin/test_[module].py -v --cov`
5. ✅ Achieve 80%+ coverage before completing
6. ✅ Run linting: `ruff check backend/ && black --check backend/ && mypy backend/`
7. ✅ Self-review using code review prompt before marking complete

### Project Manager View

Track overall progress:
```bash
# Check test status across all modules
pytest tests/unit/api/admin/ -v --cov=backend --cov-report=term-missing

# Expected final status:
# - DEV01: 25 backend + 15 frontend tests passing
# - DEV02: 20 backend + 15 frontend tests passing
# - DEV03: 25 backend + 15 frontend tests passing
# - DEV04: 30 backend + 20 frontend tests passing
# - DEV05: 25 backend + 20 frontend tests passing
# - DEV06: 25 backend + 20 frontend tests passing
# TOTAL: 150 backend + 105 frontend tests = 255 tests
```

---

## Week 3: Code Reviews

After all implementations complete (Week 1-2), each developer runs their code review prompt:

**DEV01**: Use `docs/prompts/DD-F005-Admin-DEV01-Code-Review-Prompt.md`
**DEV02**: Use `docs/prompts/DD-F005-Admin-DEV02-Code-Review-Prompt.md`
**DEV03**: Use `docs/prompts/DD-F005-Admin-DEV03-Code-Review-Prompt.md`
**DEV04**: Use `docs/prompts/DD-F005-Admin-DEV04-Code-Review-Prompt.md`
**DEV05**: Use `docs/prompts/DD-F005-Admin-DEV05-Code-Review-Prompt.md`
**DEV06**: Use `docs/prompts/DD-F005-Admin-DEV06-Code-Review-Prompt.md`

Each review generates a report in `docs/reports/DD-F005-Admin-DEV0[N]-Code-Review-Report.md`

---

## Week 4: Integration Testing (DD-F006)

After all code reviews pass, proceed to DD-F006 integration testing:
- Integration agent combines all modules
- End-to-end testing across all features
- Cross-module validation
- Final deployment preparation

**Reference**: `docs/design/DD-F006-Admin-Integration-Testing.md`

---

## Success Criteria

**Individual Developer Success**:
- ✅ All tests passing (80%+ coverage)
- ✅ Linting passes (ruff, black, mypy)
- ✅ Code review completed with all issues addressed
- ✅ No TODO comments in implementation
- ✅ Security requirements met (require_admin, input validation, audit logging)

**Project Success** (DD-F005 Complete):
- ✅ All 6 modules implemented
- ✅ 255 tests passing (150 backend + 105 frontend)
- ✅ All code reviews passed
- ✅ Ready for DD-F006 integration testing

---

## Common Issues & Solutions

### Issue: Developer blocked on dependencies
**Solution**: All developers are independent. If blocked, review AI-DEV-Guidelines.md independence matrix.

### Issue: Tests failing
**Solution**: Follow TDD discipline - write tests first, implement to pass, refactor. Never skip tests.

### Issue: Linting errors
**Solution**: Run `ruff check --fix backend/ && black backend/` to auto-fix most issues.

### Issue: Coverage below 80%
**Solution**: Identify untested code with `pytest --cov-report=html` and add missing tests.

### Issue: Unclear specification
**Solution**: Check design document for clarification. If ambiguous, document assumption and proceed.

---

## Timeline Summary

| Week | Activity | Deliverable |
|------|----------|-------------|
| 1-2 | Parallel Implementation | All 6 modules working |
| 3 | Code Reviews | 6 review reports generated |
| 4 | Integration (DD-F006) | Fully integrated admin panel |

---

**Ready to Launch**: Copy any developer prompt above and paste into Claude Code to begin parallel development.

**End of Launcher Prompts**
