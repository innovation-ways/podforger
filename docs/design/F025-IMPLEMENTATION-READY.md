# F025: Public/Private Episode Publishing Control - IMPLEMENTATION READY

**Status**: ✅ All design documents and implementation prompts complete
**Date**: 2025-11-20
**Feature ID**: F025
**Dependencies**: F020 (API Integration), F048 (Tier Implementation)
**Blocks**: F026 (Public Library), F036 (RSS Feeds)

---

## 📋 Executive Summary

F025: Public/Private Episode Publishing Control is now **ready for implementation**. All design documents and AI agent prompts have been created following PodForger's Workflow A (Full Pipeline) requirements.

### What F025 Delivers

- **Pro users** can publish podcast episodes publicly
- **Free users** can browse, listen to, and download public episodes
- **Episode owners** control public/private status with a toggle
- **Audit logging** tracks all publish/unpublish actions
- **Tier enforcement** prevents Free users from publishing

### Business Impact

- **User Growth**: Public episodes attract new users
- **Conversion**: Free users discover content → upgrade to Pro
- **Content Platform**: Transforms PodForger from creation tool to content platform
- **Network Effects**: More public content → more creators → more listeners

---

## 📚 Documentation Deliverables

### Design Documents (4 files, ~23,300 lines)

#### 1. DD-F025-Overview.md (~6,500 lines)
**Purpose**: Complete feature overview and architecture

**Contents**:
- Executive summary with user stories and success metrics
- System architecture diagrams and data flows
- Technical design summary for all 3 modules
- Security and access control specifications
- 9-phase implementation plan (15-20 hours estimated)
- Testing strategy and rollout plan
- Future enhancements (F026 and beyond)

**Key Sections**:
- Architecture overview with component diagrams
- Publishing flow (Pro user clicks → backend validates → audit log → UI updates)
- Access control matrix (who can access what)
- Implementation plan with phase-by-phase breakdown

---

#### 2. DD-F025-Database.md (~2,800 lines)
**Purpose**: Database schema changes and migration specifications

**Contents**:
- Schema changes: `is_public BOOLEAN`, `published_at TIMESTAMP`
- Complete Alembic migration code (copy-paste ready)
- Check constraint: `published_at` only when `is_public = true`
- Partial indexes for efficient public episode queries
- SQLAlchemy model updates with full code
- Pydantic schema updates with type specifications
- Migration testing strategy (upgrade/downgrade/constraint validation)
- Performance analysis and index strategy
- Rollback procedures

**Deliverables**:
- Migration file with upgrade() and downgrade() functions
- Updated Episode model with new fields and constraints
- Updated EpisodeResponse and EpisodePublishResponse schemas
- Updated `docs/db_datamodel.md` documentation

---

#### 3. DD-F025-Backend.md (~7,600 lines)
**Purpose**: Backend API endpoint specifications and implementation guide

**Contents**:
- 4 API endpoints with complete specifications:
  - `POST /episodes/{id}/publish` (Pro only, tier check, audit log)
  - `POST /episodes/{id}/unpublish` (owner or admin)
  - `GET /episodes/{id}` (updated: owner OR public access)
  - `GET /podcasts/{id}/episodes` (updated: is_public filter)
- Complete function implementations with docstrings
- TierService integration for Pro tier validation
- AuditService integration for action logging
- Comprehensive error handling (401, 403, 404, 400, 429)
- TDD test specifications (16+ unit tests, 3+ integration tests)
- Security considerations (SQL injection prevention, rate limiting)
- Performance analysis and optimization strategies

**Deliverables**:
- Updated `backend/app/api/v1/episodes.py` with new endpoints
- Test files with 80%+ coverage:
  - `tests/unit/api/v1/test_episodes_publishing.py`
  - `tests/integration/api/v1/test_episodes_publishing_integration.py`

---

#### 4. DD-F025-Frontend.md (~6,400 lines)
**Purpose**: Frontend UI components and page updates

**Contents**:
- 3 React components with complete implementations:
  - **PublishButton**: Tier-aware publish/unpublish button with loading states
  - **PublicPrivateIndicator**: Badge showing public/private status + published date
  - **UpgradePrompt**: Modal for Free users with feature list and pricing link
- Episode detail page updates with new UI sections
- TypeScript type definitions for API integration
- API client functions (publishEpisode, unpublishEpisode)
- Custom hooks (useUserTier for tier checking)
- E2E test specifications with Playwright (15+ scenarios)
- Accessibility requirements (WCAG 2.1 AA compliance)
- Performance considerations (React Query caching, lazy loading)

**Deliverables**:
- 3 new components: `PublishButton.tsx`, `PublicPrivateIndicator.tsx`, `UpgradePrompt.tsx`
- Updated episode detail page: `app/(dashboard)/podcasts/[id]/episodes/[episode_id]/page.tsx`
- Updated TypeScript types: `src/types/api/episodes.generated.ts`
- Updated API client: `lib/api/episodes.ts`
- E2E tests: `tests/e2e/specs/episode-publishing.spec.ts`

---

## 🤖 Implementation Prompts (9 files)

### Database Module (3 prompts)

#### F025-Database-Implementation-Prompt.md
- **Purpose**: TDD-driven Alembic migration creation
- **Estimated Time**: 1-2 hours
- **TDD Cycle**: Red (create migration) → Green (test upgrade/downgrade) → Refactor (update docs)
- **Deliverables**: Migration file, updated models/schemas, updated documentation

#### F025-Database-Code-Review-Prompt.md
- **Purpose**: Comprehensive code review with scoring rubric
- **Estimated Time**: 1-2 hours
- **Review Areas**: Architecture (30 pts), Security (20 pts), Performance (15 pts), Code Quality (15 pts), Testing (10 pts), Documentation (10 pts)
- **Output**: Code review report with approval status and required fixes

#### F025-Database-Code-Fix-Prompt.md
- **Purpose**: Fix issues identified during code review
- **Estimated Time**: 30 min - 2 hours
- **Common Issues**: Check constraint logic, index definitions, model mismatches, schema types, documentation gaps
- **Output**: Fixed implementation ready for re-review

---

### Backend Module (3 prompts)

#### F025-Backend-Implementation-Prompt.md
- **Purpose**: TDD-driven API endpoint implementation
- **Estimated Time**: 4-6 hours
- **TDD Cycle**: Red (write failing tests) → Green (implement endpoints) → Refactor (optimize & clean)
- **Test Coverage**: 16+ unit tests, 3+ integration tests, 80%+ coverage
- **Deliverables**: 4 endpoints with tests, TierService integration, AuditService integration

#### F025-Backend-Code-Review-Prompt.md
- **Purpose**: API implementation and test review
- **Estimated Time**: 2-3 hours
- **Review Areas**: API design, security, tier/audit integration, error handling, test coverage, documentation
- **Output**: Code review report with specific issues and recommendations

#### F025-Backend-Code-Fix-Prompt.md
- **Purpose**: Fix backend implementation issues
- **Estimated Time**: 1-3 hours
- **Common Issues**: Tier validation missing, access control bugs, audit logging incorrect, error responses wrong
- **Output**: Fixed endpoints passing all tests and quality gates

---

### Frontend Module (3 prompts)

#### F025-Frontend-Implementation-Prompt.md
- **Purpose**: TDD-driven React component implementation
- **Estimated Time**: 4-6 hours
- **TDD Cycle**: Red (write failing component tests) → Green (implement components) → Refactor (optimize)
- **Deliverables**: 3 components, updated episode page, E2E tests, API client updates

#### F025-Frontend-Code-Review-Prompt.md
- **Purpose**: Component and E2E test review
- **Estimated Time**: 2-3 hours
- **Review Areas**: Component implementation, TypeScript types, accessibility, E2E coverage, performance
- **Output**: Code review report with UI/UX issues and fixes

#### F025-Frontend-Code-Fix-Prompt.md
- **Purpose**: Fix frontend implementation issues
- **Estimated Time**: 1-3 hours
- **Common Issues**: TypeScript errors, API integration bugs, accessibility violations, E2E test failures
- **Output**: Fixed components passing tests and accessibility checks

---

## 📊 Implementation Statistics

### Total Documentation

| Type | Count | Total Lines | Purpose |
|------|-------|-------------|---------|
| Design Documents | 4 | ~23,300 | Complete technical specifications |
| Implementation Prompts | 3 | ~5,000 | Step-by-step TDD guides |
| Code Review Prompts | 3 | ~4,500 | Quality assurance checklists |
| Code Fix Prompts | 3 | ~3,500 | Issue resolution guides |
| Summary Document | 1 | ~1,000 | Quick reference |
| **TOTAL** | **14** | **~37,300** | **Complete F025 documentation** |

### Estimated Implementation Time

| Phase | Module | Time | Complexity |
|-------|--------|------|------------|
| Phase 1 | Database | 2-4 hours | Low-Medium |
| Phase 2 | Backend | 6-10 hours | Medium-High |
| Phase 3 | Frontend | 6-10 hours | Medium-High |
| Phase 4 | Integration | 2-3 hours | Medium |
| **TOTAL** | **All Modules** | **16-27 hours** | **2-3.5 days** |

### Test Coverage Requirements

| Module | Unit Tests | Integration Tests | E2E Tests | Coverage Target |
|--------|------------|-------------------|-----------|-----------------|
| Database | Migration validation | Upgrade/downgrade | N/A | N/A (migration testing) |
| Backend | 16+ tests | 3+ tests | N/A | 80%+ |
| Frontend | 13+ tests | N/A | 15+ scenarios | 80%+ |

---

## 🚀 How to Use This Documentation

### For AI Agents (Automated Implementation)

#### Option 1: Sequential Execution

```bash
# Step 1: Database implementation
claude "Read @docs/design/F025-Database-Implementation-Prompt.md and implement the database changes following TDD"

# Step 2: Database code review
claude "Read @docs/design/F025-Database-Code-Review-Prompt.md and review the database implementation"

# Step 3: Fix database issues (if any)
claude "Read @docs/design/F025-Database-Code-Fix-Prompt.md and fix all issues from the code review"

# Step 4: Backend implementation
claude "Read @docs/design/F025-Backend-Implementation-Prompt.md and implement the backend endpoints following TDD"

# Step 5: Backend code review
claude "Read @docs/design/F025-Backend-Code-Review-Prompt.md and review the backend implementation"

# Step 6: Fix backend issues (if any)
claude "Read @docs/design/F025-Backend-Code-Fix-Prompt.md and fix all issues from the code review"

# Step 7: Frontend implementation
claude "Read @docs/design/F025-Frontend-Implementation-Prompt.md and implement the React components following TDD"

# Step 8: Frontend code review
claude "Read @docs/design/F025-Frontend-Code-Review-Prompt.md and review the frontend implementation"

# Step 9: Fix frontend issues (if any)
claude "Read @docs/design/F025-Frontend-Code-Fix-Prompt.md and fix all issues from the code review"
```

#### Option 2: Task Agent Delegation

```bash
# Launch 3 agents in parallel for maximum efficiency
claude "Launch 3 Task agents in parallel:
1. Database Agent: Implement database changes from F025-Database-Implementation-Prompt.md
2. Backend Agent: Implement backend endpoints from F025-Backend-Implementation-Prompt.md (after database complete)
3. Frontend Agent: Implement React components from F025-Frontend-Implementation-Prompt.md (after backend complete)"
```

---

### For Human Developers (Manual Implementation)

#### Step 1: Read Design Documents

1. Start with **DD-F025-Overview.md** for big picture
2. Read module-specific design docs:
   - Database: DD-F025-Database.md
   - Backend: DD-F025-Backend.md
   - Frontend: DD-F025-Frontend.md

#### Step 2: Implement Module by Module

**Database Module**:
```bash
# Open prompt file
open docs/design/F025-Database-Implementation-Prompt.md

# Follow step-by-step instructions
# Copy-paste commands from each step
cd backend
alembic revision -m "add_episode_publishing_fields_for_f025"
# ... etc
```

**Backend Module**:
```bash
# Open prompt file
open docs/design/F025-Backend-Implementation-Prompt.md

# Follow TDD cycle: Red → Green → Refactor
# Copy test code, then implement endpoints
```

**Frontend Module**:
```bash
# Open prompt file
open docs/design/F025-Frontend-Implementation-Prompt.md

# Implement components following React best practices
```

#### Step 3: Code Review

After each module:
1. Open the code review prompt file
2. Go through the checklist systematically
3. Score each section (Architecture, Security, Performance, etc.)
4. Document issues in the review report template
5. If issues found, use the code fix prompt to resolve them

---

## ✅ Quality Gates (Must Pass Before Merge)

### Database Quality Gates

- [ ] Migration upgrade succeeds without errors
- [ ] Migration downgrade succeeds and removes all changes
- [ ] Check constraint prevents invalid states (tested with INSERT statements)
- [ ] Partial indexes created with correct WHERE clauses
- [ ] SQLAlchemy model matches database schema exactly
- [ ] Pydantic schemas have correct types (bool, Optional[datetime])
- [ ] `docs/db_datamodel.md` updated with [F025] markers
- [ ] All existing episodes have `is_public = false` (default applied)

### Backend Quality Gates

- [ ] All 16+ unit tests pass
- [ ] All 3+ integration tests pass
- [ ] Test coverage ≥ 80% (`pytest --cov`)
- [ ] Type checking passes (`mypy app/api/v1/episodes.py`)
- [ ] Linting passes (`ruff check app/api/v1/episodes.py`)
- [ ] TierService integration works (Pro users can publish, Free users cannot)
- [ ] AuditService logs all publish/unpublish actions correctly
- [ ] Error responses match specifications (401, 403, 404, 400)
- [ ] OpenAPI docs generated at `/docs` endpoint
- [ ] Rate limiting configured (10 req/min for publish/unpublish)

### Frontend Quality Gates

- [ ] All 13+ component tests pass
- [ ] All 15+ E2E tests pass (`npm run test`)
- [ ] TypeScript compilation succeeds (`npm run type-check`)
- [ ] ESLint passes (`npm run lint`)
- [ ] Build succeeds (`npm run build`)
- [ ] Accessibility tests pass (WCAG 2.1 AA)
- [ ] PublishButton shows correct state (publish vs unpublish)
- [ ] UpgradePrompt appears for Free users
- [ ] PublicPrivateIndicator shows correct status and date
- [ ] Episode detail page renders without errors

---

## 🎯 Success Criteria

### Technical Success

- ✅ All quality gates pass
- ✅ Test coverage ≥ 80% for backend and frontend
- ✅ No breaking changes to existing functionality
- ✅ API endpoints follow OpenAPI specifications
- ✅ Database migration is reversible
- ✅ Accessibility standards met (WCAG 2.1 AA)

### Business Success (Post-Launch Metrics)

- **Engagement**: % of Pro users who publish ≥ 1 episode (Target: 30% in first month)
- **Discovery**: % of Free users who listen to public episodes (Target: 50%)
- **Conversion**: Pro upgrade rate from Free users engaging with public content (Target: 15%)
- **Content Growth**: New public episodes per week (Target: 100+)

---

## 📅 Rollout Plan

### Development Environment

1. **Database**: Apply migration to dev database
2. **Backend**: Deploy endpoints to dev API server
3. **Frontend**: Deploy UI changes to dev Next.js server
4. **Testing**: Full regression testing + manual QA

### Staging Environment

1. **Database**: Apply migration to staging database
2. **Backend**: Deploy backend changes
3. **Frontend**: Deploy frontend changes
4. **QA**: Full regression testing + edge case validation

### Production Rollout

**Phase 1: Database** (Maintenance window, ~5 minutes)
```bash
# Backup database
pg_dump podforger > backup_before_f025.sql

# Apply migration
alembic upgrade head

# Verify migration
alembic current
```

**Phase 2: Backend** (Zero-downtime deployment)
```bash
# Deploy new backend version with endpoints
# Kubernetes will gradually roll out

# Monitor error rates
kubectl logs -f deployment/podforger-backend
```

**Phase 3: Frontend** (Zero-downtime deployment)
```bash
# Build and deploy frontend
npm run build
# Upload to CDN or deploy to Vercel
```

**Phase 4: Monitoring** (First 24 hours)
- Watch for errors in logs
- Monitor publish success rate (target: >95%)
- Track tier check failures (should be <1%)
- Monitor API latency (publish: <100ms, get: <50ms)

**Rollback Plan**:
- Database: Run `alembic downgrade -1` (data loss: published_at resets)
- Backend: Redeploy previous version
- Frontend: Redeploy previous version

---

## 🔄 Next Steps After F025

### Immediate Follow-ups

**F026: Public Library** (Dependent on F025)
- Browse interface for public episodes
- Search and filtering by topic, date, duration
- Sorting by newest, most popular, trending
- Pagination (20-50 episodes per page)

**Testing F025 in Production**
- Monitor metrics for 1-2 weeks
- Collect user feedback on publish workflow
- Track Free user engagement with public episodes

### Future Enhancements

**Engagement Metrics** (Post-F026)
- View count tracking
- Like/favorite functionality
- Play duration analytics
- Share functionality

**Moderation** (When needed)
- Report episode functionality
- Admin moderation queue
- Content flagging system
- Automated content policy checks

**Discovery Features**
- Recommended episodes based on user interests
- Trending episodes algorithm
- Featured episodes (curated by admins)
- Category/topic browse pages

---

## 📝 Implementation Checklist

### Pre-Implementation

- [ ] All design documents reviewed and approved
- [ ] Dependencies verified (F020 API Integration, F048 Tier Implementation complete)
- [ ] Environment setup verified (database running, migrations up to date)
- [ ] Feature branch created: `feature/f025-public-private-publishing`

### Implementation

- [ ] **Database**: Migration created and tested (2-4 hours)
  - [ ] Alembic migration file created
  - [ ] Columns and constraints added
  - [ ] Indexes created
  - [ ] SQLAlchemy model updated
  - [ ] Pydantic schemas updated
  - [ ] Documentation updated

- [ ] **Backend**: Endpoints implemented and tested (6-10 hours)
  - [ ] POST /episodes/{id}/publish endpoint
  - [ ] POST /episodes/{id}/unpublish endpoint
  - [ ] GET /episodes/{id} access control updated
  - [ ] GET /podcasts/{id}/episodes filtering updated
  - [ ] TierService integration complete
  - [ ] AuditService integration complete
  - [ ] 16+ unit tests passing
  - [ ] 3+ integration tests passing
  - [ ] 80%+ code coverage achieved

- [ ] **Frontend**: Components implemented and tested (6-10 hours)
  - [ ] PublishButton component created
  - [ ] PublicPrivateIndicator component created
  - [ ] UpgradePrompt component created
  - [ ] Episode detail page updated
  - [ ] TypeScript types updated
  - [ ] API client updated
  - [ ] 13+ component tests passing
  - [ ] 15+ E2E tests passing

### Quality Assurance

- [ ] All quality gates passed
- [ ] Code review completed (all modules)
- [ ] Issues fixed and re-reviewed
- [ ] Integration testing complete
- [ ] Accessibility validation complete
- [ ] Performance testing complete

### Deployment

- [ ] Feature branch merged to main
- [ ] Database migration applied to production
- [ ] Backend deployed to production
- [ ] Frontend deployed to production
- [ ] Monitoring configured and alerts set up
- [ ] Rollback plan documented and tested

### Post-Launch

- [ ] Monitor metrics for first 24 hours
- [ ] Track success criteria (engagement, conversion)
- [ ] Collect user feedback
- [ ] Document lessons learned
- [ ] Plan F026 Public Library implementation

---

## 🎉 Conclusion

**F025: Public/Private Episode Publishing Control is READY FOR IMPLEMENTATION.**

All design documents and implementation prompts are complete, comprehensive, and follow PodForger's development standards. The implementation is estimated to take **16-27 hours (2-3.5 days)** with proper TDD practices and quality gates.

**Key Success Factors**:
1. ✅ Complete specifications (~37,300 lines of documentation)
2. ✅ TDD-driven approach with 80%+ coverage requirement
3. ✅ Clear quality gates at each phase
4. ✅ Rollback procedures documented
5. ✅ Post-launch monitoring plan in place

**Ready to proceed with implementation!**

---

**Document Version**: 1.0
**Date**: 2025-11-20
**Status**: ✅ COMPLETE - Ready for Implementation
