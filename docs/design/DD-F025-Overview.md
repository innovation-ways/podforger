# DD-F025: Public/Private Episode Publishing Control - Overview

**Status**: Draft
**Version**: 1.0
**Last Updated**: 2025-11-20
**Feature ID**: F025
**Dependencies**: F020 (API Integration), F048 (Tier Implementation)
**Blocks**: F026 (Public Library), F036 (RSS Feeds)

---

## 1. Executive Summary

### Purpose
Enable Pro-tier users to publish podcast episodes publicly, allowing Free-tier users to discover and listen to high-quality content created by the community. This feature is critical for launching the public library (F026) and establishing PodForger as a content platform, not just a content creation tool.

### Business Value
- **User Growth**: Public episodes provide value to Free users, increasing conversion to Pro
- **Content Discovery**: Creates a library of public content that attracts new users
- **Platform Network Effects**: More public content → more listeners → more creators → more content
- **Pre-Launch Critical**: Required before launch to differentiate from competitors

### User Stories

**As a Pro User**, I want to:
- Publish my podcast episodes publicly so others can discover my content
- Control which episodes are public vs private for different audiences
- Track engagement metrics on my published episodes (future: views, likes)
- Unpublish episodes if I change my mind

**As a Free User**, I want to:
- Browse public episodes created by other users
- Listen to full public episodes without restrictions
- See episode details (title, description, topics, casters)
- Download public episode audio files
- Understand what features require Pro upgrade

**As an Admin**, I want to:
- Unpublish episodes that violate terms of service
- Monitor publishing activity through audit logs
- View metrics on public vs private episode ratios

### Success Metrics
- **Pro User Engagement**: % of Pro users who publish at least 1 episode publicly
- **Free User Engagement**: % of Free users who listen to public episodes
- **Conversion Impact**: Pro upgrade rate for Free users who engage with public content
- **Content Growth**: Number of new public episodes per week

---

## 2. Architecture Overview

### System Components

```
┌─────────────────────────────────────────────────────────────────┐
│                         Frontend (Next.js)                       │
├─────────────────────────────────────────────────────────────────┤
│  • Episode Detail Page (Publish Button, Status Indicator)       │
│  • Public Library Browse (Future: F026)                          │
│  • Upgrade Prompt for Free Users                                 │
│  • Public/Private Indicators                                     │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ HTTPS/REST API
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Backend (FastAPI)                           │
├─────────────────────────────────────────────────────────────────┤
│  • Episode Publishing Endpoints (Publish/Unpublish)             │
│  • Tier Access Control (TierService)                            │
│  • Audit Logging (AuditService)                                 │
│  • Public Episode Filtering (Updated List Endpoint)             │
│  • Access Control (Episode Ownership + Tier Check)              │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ SQLAlchemy (async)
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Database (PostgreSQL)                         │
├─────────────────────────────────────────────────────────────────┤
│  episodes table:                                                 │
│    • is_public BOOLEAN (NEW)                                    │
│    • published_at TIMESTAMP (NEW)                               │
│                                                                  │
│  tier_configurations table:                                     │
│    • can_publish_publicly BOOLEAN (EXISTING)                   │
│                                                                  │
│  audit_logs table:                                              │
│    • action_type: 'episode_published', 'episode_unpublished'   │
└─────────────────────────────────────────────────────────────────┘
```

### Data Flow

**Publishing Flow**:
1. Pro user clicks "Publish" button on episode detail page
2. Frontend sends `POST /api/v1/episodes/{id}/publish` request
3. Backend validates:
   - User owns the episode's podcast
   - User has Pro tier with `can_publish_publicly` = true
   - Episode status is `completed`
4. Backend updates `episodes.is_public = true` and `published_at = now()`
5. Backend logs action to `audit_logs` table
6. Backend returns updated episode data
7. Frontend updates UI to show "Public" status

**Unpublishing Flow**:
1. Pro user (or admin) clicks "Unpublish" button
2. Frontend sends `POST /api/v1/episodes/{id}/unpublish` request
3. Backend validates ownership (or admin role)
4. Backend updates `episodes.is_public = false`
5. Backend logs action to `audit_logs` table
6. Backend returns updated episode data
7. Frontend updates UI to show "Private" status

**Public Episode Discovery Flow** (Free User):
1. Free user navigates to episode detail page via shared link (future: browse library)
2. Frontend sends `GET /api/v1/episodes/{id}` request
3. Backend checks:
   - If `is_public = true`: Allow access
   - If `is_public = false`: Require ownership (403 for Free user)
4. Backend returns episode data
5. Frontend renders episode with audio player and details

---

## 3. Technical Design Summary

### Database Changes
- **Migration**: Add `is_public BOOLEAN DEFAULT false` and `published_at TIMESTAMP NULL` to `episodes` table
- **Index**: Add index on `(is_public, published_at)` for efficient public episode queries
- **Constraints**: `published_at` should be set only when `is_public = true`
- **Details**: See `DD-F025-Database.md`

### Backend Changes
- **New Endpoints**:
  - `POST /api/v1/episodes/{id}/publish` - Publish episode (Pro only)
  - `POST /api/v1/episodes/{id}/unpublish` - Unpublish episode
- **Updated Endpoints**:
  - `GET /api/v1/episodes/{id}` - Allow access if `is_public = true`
  - `GET /api/v1/podcasts/{podcast_id}/episodes` - Add `is_public` filter
- **Services**:
  - Integrate `TierService.check_feature_access()` for Pro tier validation
  - Integrate `AuditService.log_action()` for publish/unpublish tracking
- **Access Control**:
  - Episode owner can publish/unpublish their own episodes
  - Admin can unpublish any episode
  - Free users can view/listen to public episodes
- **Details**: See `DD-F025-Backend.md`

### Frontend Changes
- **Episode Detail Page** (`/podcasts/{id}/episodes/{episode_id}`):
  - Add publish/unpublish button (Pro users only)
  - Show public/private status indicator
  - Show published date when public
  - Add placeholders for view count and likes (UI only, no backend yet)
- **Upgrade Prompt**:
  - Show modal when Free user tries to publish
  - Link to pricing page
- **UI Components**:
  - `PublishButton` component
  - `PublicPrivateIndicator` component
  - `UpgradePrompt` modal component
- **Details**: See `DD-F025-Frontend.md`

---

## 4. Security & Access Control

### Authentication & Authorization

**Pro User Publishing**:
- **Check 1**: User must be authenticated
- **Check 2**: User must own the podcast containing the episode
- **Check 3**: User must have active Pro tier subscription
- **Check 4**: `tier_configurations.can_publish_publicly = true` for user's tier
- **Check 5**: Episode status must be `completed`

**Free User Access to Public Episodes**:
- **Check 1**: User must be authenticated (no guest access yet)
- **Check 2**: Episode must have `is_public = true`
- **Check 3**: No ownership check required (public content)

**Unpublishing**:
- **Owner**: Can unpublish their own episodes
- **Admin**: Can unpublish any episode (for moderation)

### Rate Limiting
- **Publish/Unpublish**: Max 10 requests per minute per user (prevent abuse)
- **Public Episode Access**: Standard API rate limits (100 requests/min)

### Audit Trail
All publishing actions logged to `audit_logs` table:
- `action_type`: `episode_published`, `episode_unpublished`
- `resource_type`: `episode`
- `resource_id`: `{episode_id}`
- `action_details`: `{"podcast_id": X, "tier": "pro", "admin_action": false}`

---

## 5. Implementation Plan (Workflow A)

### Phase 0: Task Analysis & Scope Confirmation
- **Duration**: 30 minutes
- **Output**: Confirmed design documents and implementation prompts

### Phase 1: Database Design & Migration
- **Duration**: 1-2 hours
- **Agent**: Database Implementation Agent
- **Tasks**:
  - Create Alembic migration for `is_public` and `published_at` fields
  - Add index on `(is_public, published_at)`
  - Update `docs/db_datamodel.md` with new fields
  - Test migration up/down
- **Deliverable**: Migration file + updated schema documentation

### Phase 2: Backend Implementation (TDD)
- **Duration**: 4-6 hours
- **Agent**: Backend Implementation Agent
- **Tasks**:
  - Write tests for publish/unpublish endpoints
  - Implement `POST /api/v1/episodes/{id}/publish`
  - Implement `POST /api/v1/episodes/{id}/unpublish`
  - Update `GET /api/v1/episodes/{id}` access control
  - Update `GET /api/v1/podcasts/{podcast_id}/episodes` filtering
  - Integrate TierService and AuditService
  - Achieve 80%+ test coverage
- **Deliverable**: Backend endpoints + tests

### Phase 3: Frontend Implementation (TDD)
- **Duration**: 4-6 hours
- **Agent**: Frontend Implementation Agent
- **Tasks**:
  - Create `PublishButton` component with tier check
  - Create `PublicPrivateIndicator` component
  - Create `UpgradePrompt` modal
  - Update episode detail page with new components
  - Add E2E tests for publish workflow
  - Test Free user access to public episodes
- **Deliverable**: Frontend UI + E2E tests

### Phase 4: Code Review
- **Duration**: 2 hours
- **Tasks**:
  - Architecture review (contract compliance, SOLID principles)
  - Security review (access control, rate limiting, SQL injection)
  - Performance review (query optimization, N+1 prevention)
  - Test coverage verification (80%+ requirement)
- **Deliverable**: Code review report with required fixes

### Phase 5: Test Impact Analysis
- **Duration**: 1-2 hours
- **Tasks**:
  - Identify affected tests
  - Update failing tests
  - Verify coverage impact
- **Deliverable**: Test impact report

### Phase 6: Integration Validation
- **Duration**: 1 hour
- **Tasks**:
  - Full test suite execution
  - Type checking (mypy + tsc)
  - Linting (ruff + eslint)
  - Security scan
- **Deliverable**: Validation summary (automated gate)

### Phase 7: E2E Testing & Auto-Fix
- **Duration**: 2 hours
- **Tasks**:
  - Playwright E2E tests for publish workflow
  - Test Free user access scenarios
  - Auto-fix integration issues (max 2 attempts)
- **Deliverable**: E2E test results

### Phase 8: Human Approval & Merge
- **Duration**: 30 minutes - 1 hour
- **Tasks**:
  - Review GitHub PR with comprehensive summary
  - Human decision: Approve/Request Changes/Reject
  - Merge to main branch
- **Deliverable**: Merged feature

**Total Estimated Effort**: 15-20 hours (2-3 days)

---

## 6. Testing Strategy

### Unit Tests (Backend)
- **TierService Integration**:
  - Test `check_feature_access('can_publish_publicly')` for Free vs Pro users
  - Test expired subscription handling
- **Publish Endpoint**:
  - Test successful publish (Pro user, completed episode)
  - Test rejection (Free user, non-owner, incomplete episode)
  - Test idempotency (publishing already-public episode)
- **Unpublish Endpoint**:
  - Test owner unpublishing
  - Test admin unpublishing
  - Test non-owner rejection
- **Access Control**:
  - Test Free user can access public episodes
  - Test Free user cannot access private episodes
  - Test owner can access their private episodes

### Integration Tests (Backend)
- **Database Transactions**:
  - Test `is_public` and `published_at` updates
  - Test audit log creation
- **TierService Integration**:
  - Test real subscription lookups
  - Test tier configuration checks
- **AuditService Integration**:
  - Test audit entries with correct metadata

### E2E Tests (Frontend)
- **Pro User Workflow**:
  1. Login as Pro user
  2. Navigate to episode detail page
  3. Click "Publish" button
  4. Verify status changes to "Public"
  5. Click "Unpublish" button
  6. Verify status changes to "Private"
- **Free User Workflow**:
  1. Login as Free user
  2. Navigate to public episode detail page
  3. Verify can see episode details
  4. Verify can play audio
  5. Verify can download episode
  6. Try to publish (should show upgrade prompt)
- **Access Control**:
  1. Login as Free user
  2. Try to access private episode via direct URL
  3. Verify 403 Forbidden response

**Coverage Target**: 80%+ for all modules

---

## 7. Rollout Plan

### Development Environment
- **Database**: Apply migration to dev database
- **Backend**: Deploy endpoints to dev API server
- **Frontend**: Deploy UI changes to dev Next.js server
- **Testing**: Run full test suite + manual QA

### Staging Environment
- **Database**: Apply migration to staging database
- **Backend**: Deploy backend changes
- **Frontend**: Deploy frontend changes
- **QA**: Full regression testing + edge case validation

### Production Rollout
- **Phase 1**: Database migration during maintenance window
- **Phase 2**: Backend deployment (zero-downtime)
- **Phase 3**: Frontend deployment (zero-downtime)
- **Monitoring**: Watch for errors, performance issues, tier check failures
- **Rollback Plan**: Database migration rollback + code revert if critical issues

### Post-Launch Monitoring
- **Metrics**:
  - Publish success rate
  - Tier check failures
  - Free user access to public episodes
  - API latency for publish/unpublish
- **Alerts**:
  - Publish endpoint error rate > 5%
  - Tier check failures > 1%
  - Audit log creation failures

---

## 8. Future Enhancements (Out of Scope for F025)

### F026: Public Library
- Browse interface for public episodes
- Search and filtering (topic, caster, date range, duration)
- Sorting (newest, most popular, trending)
- Pagination (20-50 per page)

### Engagement Metrics
- View count tracking
- Like/favorite functionality
- Play duration analytics
- Share functionality

### Moderation
- Report episode functionality
- Admin moderation queue
- Content flagging system
- Automated content policy checks

### Discovery Features
- Recommended episodes based on user interests
- Trending episodes algorithm
- Featured episodes (curated by admins)
- Category/topic browse pages

---

## 9. Open Questions & Decisions

### Resolved
✅ **Scope**: F025 only (not F026 Public Library)
✅ **Free User Access**: Can listen, download, see details (full access to public episodes)
✅ **Guest Access**: No guest access (except future "features of the day")
✅ **Publishing Workflow**: Immediate (no moderation queue)
✅ **Audit Logging**: Use existing AuditService and audit_logs table
✅ **API Design**: Update existing endpoints with filters (no separate /public endpoints)
✅ **Pagination**: 20-50 episodes per page with basic filters
✅ **Free User Publishing**: Show upgrade prompt linking to pricing page
✅ **Episode Detail Page**: Add public/private indicator, publish button, placeholder metrics

### Deferred to F026
- Public library browse interface
- Search and advanced filtering
- Engagement metrics tracking (view count, likes)
- Trending/recommended algorithms

---

## 10. References

### Design Documents
- **Database**: `DD-F025-Database.md`
- **Backend**: `DD-F025-Backend.md`
- **Frontend**: `DD-F025-Frontend.md`

### Implementation Prompts
- **Database**: `F025-Database-Implementation-Prompt.md`, `F025-Database-Code-Review-Prompt.md`, `F025-Database-Code-Fix-Prompt.md`
- **Backend**: `F025-Backend-Implementation-Prompt.md`, `F025-Backend-Code-Review-Prompt.md`, `F025-Backend-Code-Fix-Prompt.md`
- **Frontend**: `F025-Frontend-Implementation-Prompt.md`, `F025-Frontend-Code-Review-Prompt.md`, `F025-Frontend-Code-Fix-Prompt.md`

### Existing Documentation
- `docs/AI_DEVELOPMENT_STRATEGY.md` - Workflow A/B details
- `docs/AI_DEVELOPMENT_GUIDELINE.md` - TDD requirements, agent prompts
- `docs/db_datamodel.md` - Database schema (18 tables)
- `docs/LAUNCH_CRITICAL_PATH.md` - F025 requirements and dependencies
- `docs/FEATURES_ROADMAP.md` - Feature priorities and phases

### Related Features
- **F020**: API Integration (dependency)
- **F048**: Tier Implementation (dependency)
- **F026**: Public Library (blocked by F025)
- **F036**: RSS Feeds (blocked by F025)

---

**Document Version**: 1.0
**Approved By**: [Pending]
**Date**: 2025-11-20
