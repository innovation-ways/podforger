# Agent Launch Prompts: F083 - Public Library Subscriptions

**Feature ID**: F083
**Design Document**: `docs/design/DD-F083-Public-Library-Subscriptions.md`
**Created**: 2025-12-06
**Workflow**: Workflow A - Full Pipeline (9 phases)
**Estimated Effort**: 5-7 days

---

## AI Development Strategy Context

This document provides ready-to-use prompts for launching AI agents following **Workflow A**.

**Reference Documents**:
- Design Document: `docs/design/DD-F083-Public-Library-Subscriptions.md`
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow A Specification: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md`

**Specialized Agent Prompts Used**:
- `docs/prompts/agents/04_BACKEND_IMPLEMENTATION_AGENT.md`
- `docs/prompts/agents/05_FRONTEND_IMPLEMENTATION_AGENT.md`
- `docs/prompts/agents/06_CODE_REVIEWER_AGENT.md`
- `docs/prompts/agents/08_INTEGRATION_FIXER_AGENT.md`

---

## Workflow Summary

```
Phase 0: Task Analysis (COMPLETE - F083 assigned Workflow A)
Phase 1: Design & Contracts (COMPLETE - DD-F083 created)
Phase 2: Contract Validation (Automated - type generation)
Phase 3: Backend Implementation
Phase 4: Frontend Implementation
Phase 5: Code Review
Phase 6: Integration Validation (Automated - tests)
Phase 7: E2E Testing
Phase 8: Human Approval & Merge
```

---

## Agent 1: Backend Implementation Agent

### Purpose
Implement the backend database tables, models, services, and API endpoints for the subscription system.

### Prerequisites
- Design document reviewed: `docs/design/DD-F083-Public-Library-Subscriptions.md`
- Feature branch created: `feature/F083-subscriptions-backend`
- Database accessible

### Launch Prompt (Copy-Paste)

```
You are an AI Backend Implementation Agent implementing F083: Public Library Subscriptions for PodForger.

READ THESE DOCUMENTS COMPLETELY BEFORE CODING:
1. Design Document: docs/design/DD-F083-Public-Library-Subscriptions.md
2. Implementation Prompt: docs/prompts/F083-backend-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
5. Database Schema: docs/db_datamodel.md

YOUR MISSION:
Implement the subscription system with:
- user_podcast_subscriptions table and model
- user_episode_views table and model
- Add subscriber_count, total_play_count to podcasts table
- Add play_count to episodes table
- SubscriptionService with subscribe/unsubscribe/feed operations
- EpisodeViewService with view tracking and play counting
- PodcastStatsService with owner-only stats
- Subscription API endpoints
- Episode view/play endpoints
- Podcast stats endpoints

CRITICAL REQUIREMENTS (AUTO-FAIL if missing):
✅ TDD: Write tests FIRST, implementation AFTER (RED-GREEN-REFACTOR)
✅ Test coverage >= 85%
✅ Response matches OpenAPI schema in Design Document Section 4.2
✅ CamelCase serialization (subscriptionId, podcastId, subscriberCount, etc.)
✅ Atomic operations for subscriber_count and play_count updates
✅ Owner-only access for stats endpoints (403 for non-owners)
✅ Pro-tier check for /my-public endpoint
✅ No linting errors (ruff check)
✅ No type errors (mypy)
✅ No security issues (bandit)
✅ db_datamodel.md updated in same commit as migration

FILES TO CREATE:
1. backend/alembic/versions/2025_12_XX_f083_subscriptions.py
2. backend/app/models/user_podcast_subscription.py
3. backend/app/models/user_episode_view.py
4. backend/app/schemas/subscription.py
5. backend/app/services/subscription_service.py
6. backend/app/services/episode_view_service.py
7. backend/app/services/podcast_stats_service.py
8. backend/app/api/v1/subscriptions.py
9. backend/tests/unit/models/test_user_podcast_subscription.py
10. backend/tests/unit/models/test_user_episode_view.py
11. backend/tests/unit/services/test_subscription_service.py
12. backend/tests/unit/services/test_episode_view_service.py
13. backend/tests/unit/services/test_podcast_stats_service.py
14. backend/tests/unit/schemas/test_subscription_schema.py
15. backend/tests/integration/api/test_subscriptions_api.py
16. backend/tests/integration/api/test_podcast_stats_api.py

FILES TO MODIFY:
1. backend/app/models/__init__.py - Export new models
2. backend/app/models/user.py - Add relationships
3. backend/app/models/podcast.py - Add columns and relationship
4. backend/app/models/episode.py - Add column and relationship
5. backend/app/api/v1/__init__.py - Register subscriptions router
6. backend/app/api/v1/episodes.py - Add view/play endpoints
7. backend/app/api/v1/user_podcasts.py - Add stats endpoints
8. docs/db_datamodel.md - Add new tables and columns documentation

WORKFLOW:
1. Create feature branch: git checkout -b feature/F083-subscriptions-backend
2. Create Alembic migration with upgrade() and downgrade()
3. RED Phase: Write failing tests for all components
4. GREEN Phase: Implement to pass tests
5. REFACTOR Phase: Clean up code
6. Update db_datamodel.md (SAME COMMIT as migration)
7. Verify: pytest --cov, ruff check, mypy, bandit
8. Generate report: docs/reports/F083-backend-implementation-report.md

DO NOT:
❌ Skip tests
❌ Write implementation before tests
❌ Leave TODO comments
❌ Use raw SQL queries (use SQLAlchemy ORM)
❌ Forget atomic updates for count fields
❌ Forget to update db_datamodel.md
❌ Create N+1 queries
❌ Expose stats to non-owners

Start by reading the design document completely, then begin TDD implementation.
```

### Expected Output
- Working API endpoints for subscriptions, views, plays, and stats
- All tests passing with >= 85% coverage
- db_datamodel.md updated with 2 new tables and 3 new columns
- Implementation report generated

---

## Agent 2: Frontend Implementation Agent

### Purpose
Implement the frontend TypeScript types, hooks, components, and library page with tabs for the subscription system.

### Prerequisites
- Backend implementation complete and working
- API endpoints accessible: `/api/v1/subscriptions/*`
- Feature branch: `feature/F083-subscriptions-frontend`

### Launch Prompt (Copy-Paste)

```
You are an AI Frontend Implementation Agent implementing F083: Public Library Subscriptions for PodForger.

READ THESE DOCUMENTS COMPLETELY BEFORE CODING:
1. Design Document: docs/design/DD-F083-Public-Library-Subscriptions.md
2. Implementation Prompt: docs/prompts/F083-frontend-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Implement the subscription UI with:
- TypeScript types for subscription API
- React Query hooks for subscriptions, feed, stats
- Tabbed library page (Discover / Subscribed / My Podcasts)
- SubscribeButton component
- FeedEpisodeCard with red dot indicator
- PodcastStatsCard for Pro users
- UpgradeCTA for Free users
- Nav red dot indicator
- 30-second play tracking in audio player

DESIGN REQUIREMENTS:
- Use `frontend-design` skill for Spotify-inspired UI
- Red dots: bg-red-500, 8px on nav, 12px on tab badge
- Dark mode compatible
- Responsive design

CRITICAL REQUIREMENTS (AUTO-FAIL if missing):
✅ TDD: Write tests FIRST (RED-GREEN-REFACTOR)
✅ Test coverage >= 85%
✅ Tabbed library with URL state (?tab=discover)
✅ Red dot on Library nav when unread > 0
✅ Red dot on individual new episodes
✅ Click episode clears red dot
✅ Subscribe/Unsubscribe toggle working
✅ 30-second play tracking in audio player
✅ My Podcasts: stats for Pro, upgrade CTA for Free
✅ No TypeScript errors
✅ No ESLint errors
✅ E2E tests passing

FILES TO CREATE:
1. frontend/src/types/api/subscriptions.generated.ts
2. frontend/lib/api/subscriptions.ts
3. frontend/lib/hooks/useSubscriptions.ts
4. frontend/components/library/DiscoverTab.tsx
5. frontend/components/library/SubscribedTab.tsx
6. frontend/components/library/MyPodcastsTab.tsx
7. frontend/components/library/SubscribeButton.tsx
8. frontend/components/library/FeedEpisodeCard.tsx
9. frontend/components/library/PodcastStatsCard.tsx
10. frontend/components/library/UpgradeCTA.tsx
11. frontend/tests/unit/hooks/useSubscriptions.test.ts
12. frontend/tests/unit/components/library/DiscoverTab.test.tsx
13. frontend/tests/unit/components/library/SubscribedTab.test.tsx
14. frontend/tests/unit/components/library/MyPodcastsTab.test.tsx
15. frontend/tests/unit/components/library/SubscribeButton.test.tsx
16. frontend/tests/e2e/specs/subscriptions.spec.ts

FILES TO MODIFY:
1. frontend/app/library/page.tsx - Refactor with tabs
2. frontend/components/episodes/UnifiedAudioPlayer.tsx - Add play tracking
3. Sidebar/nav component - Add red dot indicator

WORKFLOW:
1. Verify backend API working
2. Create TypeScript types from OpenAPI
3. Create API client
4. RED Phase: Write failing tests
5. GREEN Phase: Implement hooks, then components
6. Style with frontend-design skill (Spotify aesthetic)
7. Create E2E tests
8. Verify: npm test, npm run test:e2e, npm run type-check, npm run lint
9. Generate report: docs/reports/F083-frontend-implementation-report.md

DO NOT:
❌ Skip tests
❌ Leave TODO comments
❌ Use TypeScript `any` types
❌ Skip loading/error states
❌ Forget accessibility (WCAG 2.1 AA)
❌ Forget responsive design

Start by reading the design document completely, then begin TDD implementation.
```

### Expected Output
- Working tabbed library page
- Subscribe/unsubscribe functionality
- Red dot notifications working
- Play tracking at 30s integrated
- All tests passing with >= 85% coverage
- Implementation report generated

---

## Agent 3: Code Reviewer Agent

### Purpose
Review the complete implementation against design document and quality standards.

### Prerequisites
- Backend implementation complete
- Frontend implementation complete
- All tests passing
- Implementation reports generated

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing F083: Public Library Subscriptions for PodForger.

READ THESE DOCUMENTS:
1. Design Document: docs/design/DD-F083-Public-Library-Subscriptions.md
2. Review Prompt: docs/prompts/F083-review-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. Backend Implementation Report: docs/reports/F083-backend-implementation-report.md
5. Frontend Implementation Report: docs/reports/F083-frontend-implementation-report.md

YOUR MISSION:
Review the implementation against the design document and quality standards.

REVIEW CHECKLIST (9 STAGES):

Stage 1: Database Migration Verification (CRITICAL)
- [ ] Migration exists with upgrade() and downgrade()
- [ ] user_podcast_subscriptions table correct
- [ ] user_episode_views table correct
- [ ] podcasts columns added (subscriber_count, total_play_count)
- [ ] episodes column added (play_count)
- [ ] All indexes created
- [ ] Rollback tested

Stage 2: OpenAPI Contract Compliance (CRITICAL)
- [ ] All responses use camelCase (subscriptionId, podcastId, etc.)
- [ ] Response structure matches Design Document Section 4.2
- [ ] Nullable fields handled correctly

Stage 3: TDD Compliance (CRITICAL)
- [ ] Backend coverage >= 85%
- [ ] Frontend coverage >= 85%
- [ ] All tests passing

Stage 4: Backend Implementation (HIGH)
- [ ] Models follow existing patterns
- [ ] Services use atomic operations for counts
- [ ] Owner-only access enforced on stats
- [ ] Pro-tier check on /my-public
- [ ] db_datamodel.md updated

Stage 5: Frontend Implementation (HIGH)
- [ ] Tabs working (Discover/Subscribed/My Podcasts)
- [ ] Red dots on nav and episodes
- [ ] Subscribe/Unsubscribe working
- [ ] 30s play tracking integrated
- [ ] Pro/Free differentiation on My Podcasts

Stage 6: Security (HIGH)
- [ ] bandit scan clean
- [ ] Authentication required on all endpoints
- [ ] Owner validation for stats
- [ ] No data leakage

Stage 7: Performance (MEDIUM)
- [ ] All indexes created
- [ ] No N+1 queries
- [ ] Atomic count updates

Stage 8: Code Quality (MEDIUM)
- [ ] ruff check passes
- [ ] mypy passes
- [ ] ESLint passes
- [ ] TypeScript check passes
- [ ] No TODO comments

Stage 9: UI/UX (MEDIUM)
- [ ] Spotify-inspired design
- [ ] Red dots visible and correct size
- [ ] Responsive design
- [ ] Accessibility (WCAG 2.1 AA)

DECISION:
- PASS: Zero CRITICAL + Zero HIGH issues
- FAIL: Any CRITICAL or unresolved HIGH issues

OUTPUT:
Generate: docs/reports/F083-code-review-report.md with:
1. Results for each of 9 stages
2. Issues found with severity
3. Overall decision (PASS/FAIL)
4. Verification commands
5. Next steps
```

### Expected Output
- Code review report at `docs/reports/F083-code-review-report.md`
- Clear PASS/FAIL decision
- List of any issues found with severity

---

## Agent 4: Integration Fixer Agent (If Review FAILS)

### Purpose
Fix issues identified in code review. Maximum 2 attempts.

### Prerequisites
- Code review report with FAIL decision
- Issues documented with severity

### Launch Prompt (Copy-Paste)

```
You are an AI Integration Fixer Agent fixing F083: Public Library Subscriptions issues for PodForger.

READ THESE DOCUMENTS:
1. Design Document: docs/design/DD-F083-Public-Library-Subscriptions.md
2. Failed Code Review Report: docs/reports/F083-code-review-report.md
3. PodForger Guidelines: CLAUDE.md

YOUR MISSION:
Fix all CRITICAL and HIGH severity issues identified in the code review.

ISSUES TO FIX:
[Copy issues from code review report]

RULES:
1. Fix each issue while maintaining test coverage >= 85%
2. Re-run all tests after fixes
3. Do NOT introduce new issues
4. Document each fix made
5. Maximum 2 fix attempts before escalating to human

WORKFLOW:
1. Read code review report carefully
2. Identify all CRITICAL and HIGH issues
3. Fix issues one by one
4. Re-run tests after each fix
5. Verify all quality checks pass
6. Update implementation report with fixes

OUTPUT:
1. Fixed code
2. Updated test results
3. Request new code review
```

### Expected Output
- Fixed code
- All tests passing
- Ready for re-review

---

## Execution Sequence

```
┌─────────────────────────────────────────────────────────────┐
│  F083 EXECUTION SEQUENCE                                    │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Phase 3: Backend Implementation                            │
│  └─> Agent 1: Backend Implementation Agent                  │
│      └─> Output: Backend code + tests + report              │
│                                                             │
│  Phase 4: Frontend Implementation                           │
│  └─> Agent 2: Frontend Implementation Agent                 │
│      └─> Output: Frontend code + tests + report             │
│                                                             │
│  Phase 5: Code Review                                       │
│  └─> Agent 3: Code Reviewer Agent                           │
│      └─> Output: Review report (PASS/FAIL)                  │
│                                                             │
│  [If FAIL] Phase 5.5: Fix Issues                            │
│  └─> Agent 4: Integration Fixer Agent                       │
│      └─> Loop back to Phase 5 (max 2 attempts)              │
│                                                             │
│  Phase 6-7: Integration & E2E (Automated)                   │
│  └─> Run: pytest + npm run test:e2e                         │
│                                                             │
│  Phase 8: Human Approval                                    │
│  └─> Review reports, approve, merge PR                      │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## Success Criteria

The feature is complete when:

### Backend
- [ ] All backend tests passing (85%+ coverage)
- [ ] Migration applies and rolls back cleanly
- [ ] All API endpoints respond with correct schema
- [ ] Atomic operations for count updates verified
- [ ] db_datamodel.md updated

### Frontend
- [ ] All frontend tests passing (85%+ coverage)
- [ ] E2E tests passing
- [ ] Library tabs working
- [ ] Red dot notifications working
- [ ] Play tracking working

### Quality
- [ ] Code review PASS
- [ ] No linting errors
- [ ] No type errors
- [ ] No security issues
- [ ] Spotify-inspired design

### Merge
- [ ] Feature branch merged to main
- [ ] All reports generated

---

## Files Summary

### Created by Backend Agent (16 files)
- 1 migration
- 2 models
- 1 schema file
- 3 services
- 1 API router
- 6 unit test files
- 2 integration test files

### Created by Frontend Agent (16 files)
- 1 types file
- 1 API client
- 1 hooks file
- 6 components
- 5 unit test files
- 1 E2E test file

### Modified (11 files)
- 7 backend files
- 3 frontend files
- 1 documentation file (db_datamodel.md)

### Reports Generated (3 files)
- Backend implementation report
- Frontend implementation report
- Code review report

---

## Timeline Estimate

| Phase | Agent | Duration |
|-------|-------|----------|
| 3 | Backend Implementation | 1-2 days |
| 4 | Frontend Implementation | 2-3 days |
| 5 | Code Review | 2-4 hours |
| 5.5 | Fixes (if needed) | 4-8 hours |
| 6-7 | Integration/E2E | Automated |
| 8 | Human Approval | 1-2 hours |
| **Total** | | **5-7 days** |
