# DD-F005 Admin Enhancement - AI Developer Guidelines

**Document ID**: `DD-F005-Admin-AI-DEV-Guidelines`
**Project**: PodForger Admin Panel Enhancement
**Created**: 2025-11-07
**Status**: APPROVED

---

## Overview

This document provides the coordination strategy for **6 AI developers** implementing PodForger admin panel enhancements in parallel. Each developer has independent modules with clear boundaries to enable simultaneous development.

---

## Project Scope

**Feature**: Admin Panel Enhancement (DD-F005)
**Goal**: Upgrade React-Admin panel with dashboard, full CRUD, monitoring, audit trails, and analytics
**Timeline**: 2-3 weeks (parallel implementation)
**Integration**: DD-F006 (Week 4)

---

## Developer Assignments

### DEV01: Dashboard (Phase 1)
**Modules**: Admin Homepage + System Overview
**Backend**: `backend/app/api/v1/admin/dashboard.py`
**Frontend**: `frontend/src/admin/resources/dashboard/`

**Responsibilities**:
- Dashboard stats API (active podcasts, task queue, users, episodes)
- Recent activity feed (last 20 audit logs)
- Quick actions (Launch RSS Fetch, Launch Classification, View Failed Tasks, Check Security Alerts)
- Charts: Episode trends, task breakdown, user growth (Recharts)
- Auto-refresh toggle (Off, 10s, 30s, 60s)
- Database indexes for performance (audit_logs, task_queue)

**Key Deliverables**:
- 3 new API endpoints
- Dashboard homepage with 4 sections
- 3 charts (line, pie, line)
- Auto-refresh mechanism
- 25 backend tests, 15 frontend tests

**Can Start**: ✅ Immediately (no dependencies)

---

### DEV02: Podcasts CRUD (Phase 2, Step 1-2)
**Modules**: Full CRUD for Podcasts
**Backend**: `backend/app/api/v1/admin/podcasts.py` (enhanced)
**Frontend**: `frontend/src/admin/resources/podcasts/`

**Responsibilities**:
- Upgrade from read-only to full CRUD
- POST `/admin/podcasts` - Create podcast
- PUT `/admin/podcasts/{id}` - Update podcast
- DELETE `/admin/podcasts/{id}` - Delete podcast
- POST `/admin/podcasts/{id}/duplicate` - Duplicate podcast
- DELETE `/admin/podcasts?ids=...` - Bulk delete
- PUT `/admin/podcasts?ids=...` - Bulk update (archive)
- List view with Edit/Delete/Duplicate buttons
- Bulk selection UI

**Key Deliverables**:
- 6 new/enhanced API endpoints
- Podcast Create/Edit components
- Bulk operations UI
- 20 backend tests, 15 frontend tests

**Can Start**: ✅ Immediately (no dependencies)

---

### DEV03: Episodes CRUD (Phase 2, Step 3-4)
**Modules**: Full CRUD for Episodes + State Management
**Backend**: `backend/app/api/v1/admin/episodes.py` (enhanced)
**Frontend**: `frontend/src/admin/resources/episodes/`

**Responsibilities**:
- Upgrade from read-only to full CRUD
- POST `/admin/episodes` - Create episode
- PUT `/admin/episodes/{id}` - Update episode
- PUT `/admin/episodes/{id}/state` - Manual state transition
- DELETE `/admin/episodes/{id}` - Delete episode
- DELETE `/admin/episodes?ids=...` - Bulk delete
- Episode state dropdown (pending, running, completed, failed, etc.)
- List view with Edit/Delete buttons
- Bulk selection UI

**Key Deliverables**:
- 7 new/enhanced API endpoints
- Episode Create/Edit components with state management
- Bulk operations UI
- 25 backend tests, 15 frontend tests

**Can Start**: ✅ Immediately
**Note**: References DEV02 CRUD patterns but implements independently (similar structure)

---

### DEV04: Task Queue Monitoring (Phase 3)
**Modules**: Real-time Task Queue + Scheduled Tasks
**Backend**: `backend/app/api/v1/admin/task-queue.py`, `backend/app/api/v1/admin/scheduled-tasks.py`
**Frontend**: `frontend/src/admin/resources/taskQueue/`, `frontend/src/admin/resources/scheduledTasks/`

**Responsibilities**:
- Task Queue monitoring (list with filters: status, type, date)
- GET `/admin/task-queue` - List tasks with pagination
- GET `/admin/task-queue/{id}` - Task details
- POST `/admin/task-queue/{id}/cancel` - Cancel running task
- POST `/admin/task-queue/{id}/retry` - Retry failed task
- Scheduled Tasks CRUD (5 endpoints)
- Real-time updates via polling (5-second intervals)
- Progress bars for running tasks
- Test execution button for scheduled tasks

**Key Deliverables**:
- 9 new API endpoints
- Task Queue List/Show components with polling
- Scheduled Tasks full CRUD UI
- 30 backend tests, 20 frontend tests

**Can Start**: ✅ Immediately (no dependencies)

---

### DEV05: Audit & Security (Phase 4)
**Modules**: Audit Logs + Security Incidents + CSV Export
**Backend**: `backend/app/api/v1/admin/audit-logs.py`, `backend/app/api/v1/admin/security-incidents.py`
**Frontend**: `frontend/src/admin/resources/auditLogs/`, `frontend/src/admin/resources/securityIncidents/`

**Responsibilities**:
- Audit Logs viewer with filters (user, action_type, date range)
- GET `/admin/audit-logs` - List with advanced filters
- GET `/admin/audit-logs/export` - Export to CSV
- Security Incidents dashboard
- GET `/admin/security-incidents` - List incidents
- PUT `/admin/security-incidents/{id}` - Update status/resolution
- GET `/admin/users/{id}/security-profile` - User security view
- CSV export utility functions
- Severity-based color coding (critical=red, high=orange)

**Key Deliverables**:
- 5 new API endpoints
- Audit Logs List/Show with export
- Security Incidents List/Edit
- CSV export functionality
- 25 backend tests, 20 frontend tests

**Can Start**: ✅ Immediately (no dependencies)

---

### DEV06: Analytics (Phase 5)
**Modules**: LLM Costs + Episode Stats + RSS Health + User Activity
**Backend**: `backend/app/api/v1/admin/analytics.py`
**Frontend**: `frontend/src/admin/resources/analytics/`

**Responsibilities**:
- LLM Cost Analytics (Ollama=$0, OpenAI, Anthropic)
- GET `/admin/analytics/llm-costs` - Cost breakdown
- GET `/admin/analytics/episode-stats` - Episode performance
- GET `/admin/analytics/rss-health` - RSS feed monitoring
- GET `/admin/analytics/user-activity` - User growth/activity
- Date range filters: Today, Last 3 days, 7 days, 30 days, Custom
- Charts using Recharts (bar, line, pie)
- CSV export for all analytics
- Aggregation queries with no caching

**Key Deliverables**:
- 4 new API endpoints
- 4 analytics dashboards
- Multiple charts (6+ total)
- CSV export UI
- 25 backend tests, 20 frontend tests

**Can Start**: ✅ Immediately (no dependencies)

---

## Parallelization Strategy

### Independence Matrix

| Developer | Depends On | Blocks | Can Start |
|-----------|-----------|--------|-----------|
| DEV01 | None | None | ✅ Immediately |
| DEV02 | None | None | ✅ Immediately |
| DEV03 | DEV02 patterns (soft) | None | ✅ Immediately |
| DEV04 | None | None | ✅ Immediately |
| DEV05 | None | None | ✅ Immediately |
| DEV06 | None | None | ✅ Immediately |

**Key Notes**:
- **DEV03** references DEV02 CRUD patterns but can start immediately
- Both implement similar React-Admin CRUD structures independently
- Integration testing happens in DD-F006 after all complete

---

## Shared Standards

### All Developers Must

**TDD Requirements**:
- ✅ Write tests FIRST (RED phase)
- ✅ Implement to pass tests (GREEN phase)
- ✅ Refactor for quality (REFACTOR phase)
- ✅ Achieve 80%+ test coverage
- ✅ No skipped tests, no TODOs

**Security Requirements**:
- ✅ All admin endpoints use `require_admin` dependency
- ✅ JWT authentication enforced
- ✅ RBAC checks (admin role only)
- ✅ Input validation with Pydantic
- ✅ No SQL injection (SQLAlchemy ORM only)
- ✅ No sensitive data in logs
- ✅ Audit logging for all operations

**Code Quality**:
- ✅ Type hints on all functions
- ✅ Docstrings on all public methods (Google style)
- ✅ Structured logging with structlog
- ✅ Prometheus metrics (where applicable)
- ✅ No placeholder implementations
- ✅ Pass linting: ruff, black, mypy

**Observability**:
- ✅ Structured logs: `logger.info("event_name", field1=val1, admin_id=admin.id)`
- ✅ Error logs: `logger.error("error_name", error=str(e), context=...)`
- ✅ Prometheus metrics for operations
- ✅ Audit trail for all admin actions

---

## Technology Stack

### Backend
- **Framework**: FastAPI (Python 3.11+)
- **Database**: PostgreSQL 15+ (SQLAlchemy ORM)
- **Authentication**: FastAPI-Users (JWT)
- **Authorization**: RBAC via `require_admin`
- **Logging**: Structlog (JSON structured logs)
- **Metrics**: Prometheus client
- **Testing**: pytest, pytest-asyncio
- **Linting**: ruff, black, mypy

### Frontend
- **Framework**: React-Admin 4.x
- **UI Library**: Material-UI (MUI)
- **Charts**: Recharts
- **State**: React-Admin built-in
- **Data Provider**: Custom REST adapter
- **Auth**: JWT stored in localStorage
- **Testing**: Vitest, React Testing Library

---

## File Structure

### Backend Structure
```
backend/
├── app/
│   ├── api/
│   │   └── v1/
│   │       └── admin/
│   │           ├── dashboard.py          # DEV01
│   │           ├── podcasts.py           # DEV02
│   │           ├── episodes.py           # DEV03
│   │           ├── task_queue.py         # DEV04
│   │           ├── scheduled_tasks.py    # DEV04
│   │           ├── audit_logs.py         # DEV05
│   │           ├── security_incidents.py # DEV05
│   │           └── analytics.py          # DEV06
│   ├── schemas/
│   │   └── admin/
│   │       ├── dashboard.py              # DEV01
│   │       ├── podcast_admin.py          # DEV02
│   │       ├── episode_admin.py          # DEV03
│   │       ├── task_queue.py             # DEV04
│   │       ├── audit.py                  # DEV05
│   │       └── analytics.py              # DEV06
│   └── services/
│       └── admin/
│           ├── dashboard_service.py      # DEV01
│           ├── csv_export_service.py     # DEV05
│           └── analytics_service.py      # DEV06
└── tests/
    ├── unit/
    │   └── api/
    │       └── admin/
    │           ├── test_dashboard.py     # DEV01
    │           ├── test_podcasts.py      # DEV02
    │           ├── test_episodes.py      # DEV03
    │           ├── test_task_queue.py    # DEV04
    │           ├── test_audit.py         # DEV05
    │           └── test_analytics.py     # DEV06
    └── integration/
        └── admin/
            └── [same structure]
```

### Frontend Structure
```
frontend/
└── src/
    └── admin/
        └── resources/
            ├── dashboard/                # DEV01
            │   ├── AdminDashboard.tsx
            │   ├── SystemStatusCards.tsx
            │   ├── RecentActivityFeed.tsx
            │   ├── QuickActionsPanel.tsx
            │   └── ChartsSection.tsx
            ├── podcasts/                 # DEV02
            │   ├── PodcastList.tsx
            │   ├── PodcastEdit.tsx
            │   ├── PodcastCreate.tsx
            │   └── PodcastShow.tsx
            ├── episodes/                 # DEV03
            │   ├── EpisodeList.tsx
            │   ├── EpisodeEdit.tsx
            │   ├── EpisodeCreate.tsx
            │   └── EpisodeShow.tsx
            ├── taskQueue/                # DEV04
            │   ├── TaskQueueList.tsx
            │   ├── TaskQueueShow.tsx
            │   └── TaskProgressBar.tsx
            ├── scheduledTasks/           # DEV04
            │   ├── ScheduledTaskList.tsx
            │   ├── ScheduledTaskEdit.tsx
            │   └── ScheduledTaskCreate.tsx
            ├── auditLogs/                # DEV05
            │   ├── AuditLogList.tsx
            │   └── AuditLogShow.tsx
            ├── securityIncidents/        # DEV05
            │   ├── SecurityIncidentList.tsx
            │   ├── SecurityIncidentShow.tsx
            │   └── SecurityIncidentEdit.tsx
            └── analytics/                # DEV06
                ├── LLMCostDashboard.tsx
                ├── EpisodeAnalytics.tsx
                ├── RSSHealthMonitor.tsx
                └── UserActivityCharts.tsx
```

---

## Communication Protocol

### Developer Independence
- Each developer owns their module completely
- No cross-module code dependencies during development
- Integration happens in DD-F006 (Week 4)

### Shared Resources
- **Database**: No schema changes (all tables exist)
- **Models**: Use existing SQLAlchemy models (no modifications)
- **Auth**: Use existing `require_admin` dependency
- **Logging**: Use existing structlog setup
- **Metrics**: Use existing Prometheus setup

### Conflict Prevention
- Each developer has dedicated files
- No shared files between developers
- All API endpoints have unique paths
- Frontend components in separate directories

---

## Testing Requirements

### Per Developer
| Developer | Unit Tests | Integration Tests | Total Coverage |
|-----------|-----------|-------------------|----------------|
| DEV01 | 25+ | 15+ | 80%+ |
| DEV02 | 20+ | 15+ | 80%+ |
| DEV03 | 25+ | 15+ | 80%+ |
| DEV04 | 30+ | 20+ | 80%+ |
| DEV05 | 25+ | 20+ | 80%+ |
| DEV06 | 25+ | 20+ | 80%+ |

### Test Execution
```bash
# Each developer runs independently
pytest tests/unit/api/admin/test_[module].py -v --cov

# Expected: All tests passing, 80%+ coverage
```

---

## Quality Gates

### Stage 1: Self-Testing
- ✅ All tests passing
- ✅ 80%+ coverage verified
- ✅ Linting passes (ruff, black, mypy)
- ✅ Manual testing completed

### Stage 2: Code Review
- ✅ Code review prompt executed
- ✅ Review report generated
- ✅ All issues addressed

### Stage 3: Integration (DD-F006)
- ✅ All 6 modules integrated
- ✅ End-to-end testing
- ✅ Cross-module validation

---

## Timeline

### Week 1-2: Parallel Implementation
- All 6 developers implement simultaneously
- Daily: Run own tests, fix issues
- End of Week 2: Self-testing complete

### Week 3: Code Reviews
- Each developer runs code review prompt
- Generate review reports
- Fix identified issues
- Re-test after fixes

### Week 4: Integration (DD-F006)
- Integration agent combines all work
- End-to-end testing
- Cross-module validation
- Final deployment preparation

---

## Success Criteria

**Individual Module Success** (per developer):
- ✅ All API endpoints working
- ✅ All frontend components rendering
- ✅ 80%+ test coverage achieved
- ✅ All tests passing
- ✅ Security requirements met
- ✅ Observability implemented
- ✅ Code review passed

**Project Success** (DD-F005 complete):
- ✅ All 6 modules implemented
- ✅ 150+ backend tests passing
- ✅ 105+ frontend tests passing
- ✅ All code reviews passed
- ✅ Ready for DD-F006 integration

---

## References

### Design Documents
Each developer has 2 design documents:
- `docs/design/DD-F005-Admin-Phase[N]-Step[X]-[Module]-Backend.md`
- `docs/design/DD-F005-Admin-Phase[N]-Step[X]-[Module]-Frontend.md`

### Implementation Prompts
- `docs/prompts/DD-F005-Admin-DEV0[N]-Implementation-Prompt.md`

### Code Review Prompts
- `docs/prompts/DD-F005-Admin-DEV0[N]-Code-Review-Prompt.md`

### Launcher
- `docs/design/DD-F005-Admin-Launcher-Prompts.md`

### Integration
- `docs/design/DD-F006-Admin-Integration-Testing.md` (Future)

---

**End of AI Developer Guidelines**
