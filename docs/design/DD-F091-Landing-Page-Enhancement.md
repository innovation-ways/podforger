# F091 - Landing Page Enhancement

**Feature ID**: F091
**Version**: 1.0
**Last Updated**: 2025-12-18
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: Human
**Workflow**: Workflow A - Full Pipeline (database schema changes + new API endpoint + multi-component frontend)

---

## AI Development Strategy References

This document follows the **AI Development Strategy** (docs/AI_DEVELOPMENT_STRATEGY.md):
- **Workflow Type**: Workflow A - Full Pipeline
- **Agent Responsible**: Design Architect Agent (Phase 1)
- **Contract-First Development**: OpenAPI contracts defined BEFORE implementation
- **Expected Outputs**:
  - This design document
  - Alembic migrations (2 migrations)
  - Updated `docs/db_datamodel.md`
  - Updated `docs/api-design.md`

**Reference Documents**:
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow A Specification: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md`
- Agent Prompts: `docs/prompts/agents/`

---

## Table of Contents

1. [Overview](#1-overview)
2. [Database Changes](#2-database-changes)
3. [API Changes](#3-api-changes)
4. [Seed Data / Configuration](#4-seed-data--configuration)
5. [Test Requirements](#5-test-requirements)
6. [Security Considerations](#6-security-considerations)
7. [Performance Requirements](#7-performance-requirements)
8. [Implementation Details](#8-implementation-details)
9. [Rollback Plan](#9-rollback-plan)
10. [Acceptance Criteria](#10-acceptance-criteria)
11. [Definition of Done](#11-definition-of-done)

---

## 1. Overview

### Feature Summary

Comprehensive redesign of the PodForger landing page to improve first impressions, clarify value proposition, and modernize the user experience. This enhancement includes:

1. **Transparent header** with blur-on-scroll effect
2. **Updated hero section** with new value proposition subtitle, audio preview button, and value props replacing fake statistics
3. **New "How It Works" section** explaining the 3-step process
4. **Enhanced Features section** with benefit-focused copy (5 features)
5. **New Use Case Personas section** targeting commuters, professionals, and curious minds
6. **Horizontal carousel** for Sample Podcasts (Minority Report style)
7. **Simplified pricing** (remove hardcoded Enterprise card, remove "Trusted by" section)
8. **Creator Mode banner** with email capture for future feature notification
9. **Database flag** (`landing_page_eligible`) to control which podcasts appear on landing page
10. **Flexible tier system** by removing restrictive database constraint

### Feature ID
- **ID**: F091
- **Phase**: Phase 5 (Polish)
- **Priority**: HIGH
- **Effort Estimate**: Medium (2-4 days)

### Dependencies
- **Depends On**: None (all dependencies already exist)
- **Blocks**: None

### Affected Modules
Check all that apply:
- [x] Backend (Python/FastAPI)
- [x] Frontend (Next.js/React)
- [x] Database (PostgreSQL)
- [ ] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Functional Requirements**: User discussion (landing page improvements)
- **API Design**: `docs/api-design.md` (new endpoint to add)
- **Database Schema**: `docs/db_datamodel.md` (podcasts table update)

---

## 2. Database Changes

### Schema Changes Required
- [x] **YES** - Database schema will be modified (complete sections below)

---

### 2.1 Migration Details

#### Migration 1: Add `landing_page_eligible` to podcasts table

**File Name**: `2025_12_18_XXXX_f091_add_landing_page_eligible.py`
**Location**: `backend/alembic/versions/`

**Migration Description**:
Add a boolean column `landing_page_eligible` to the `podcasts` table to control which podcasts appear on the public landing page. This allows admins to curate featured podcasts for visitors.

**Migration SQL (upgrade)**:
```sql
-- Add landing_page_eligible column with default FALSE
ALTER TABLE podcasts ADD COLUMN landing_page_eligible BOOLEAN NOT NULL DEFAULT FALSE;

-- Create partial index for efficient queries (only index TRUE values)
CREATE INDEX idx_podcasts_landing_eligible ON podcasts(landing_page_eligible)
WHERE landing_page_eligible = TRUE;
```

**Migration SQL (downgrade)**:
```sql
-- Remove index
DROP INDEX IF EXISTS idx_podcasts_landing_eligible;

-- Remove column
ALTER TABLE podcasts DROP COLUMN landing_page_eligible;
```

#### Migration 2: Remove tier constraint from subscriptions table

**File Name**: `2025_12_18_XXXX_f091_remove_tier_constraint.py`
**Location**: `backend/alembic/versions/`

**Migration Description**:
Remove the `valid_tier` CHECK constraint from the `subscriptions` table to allow flexible tier management via database only. This enables adding new tiers (e.g., "pro_plus", "enterprise") without code changes.

**Migration SQL (upgrade)**:
```sql
-- Drop the restrictive tier constraint
ALTER TABLE subscriptions DROP CONSTRAINT IF EXISTS valid_tier;
```

**Migration SQL (downgrade)**:
```sql
-- Restore the original constraint (NOTE: may fail if non-conforming data exists)
ALTER TABLE subscriptions ADD CONSTRAINT valid_tier CHECK (tier IN ('free', 'pro'));
```

#### Migration Testing Checklist
- [ ] Migration created in correct directory
- [ ] `upgrade()` function complete and tested
- [ ] `downgrade()` function complete and tested
- [ ] Migration tested: `alembic upgrade head` (no errors)
- [ ] Rollback tested: `alembic downgrade -1` (successful)
- [ ] Database state verified after migration

---

### 2.2 Schema Documentation

#### Table Modified: `podcasts`

**Action**: [x] Modified Existing

**New Field**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| landing_page_eligible | BOOLEAN | NO | FALSE | Whether podcast appears on public landing page |

**New Index**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| idx_podcasts_landing_eligible | landing_page_eligible | BTREE (partial) | Fast query for landing page podcasts (WHERE landing_page_eligible = TRUE) |

#### Table Modified: `subscriptions`

**Action**: [x] Modified Existing (constraint removal)

**Constraint Removed**:
| Constraint Name | Type | Definition |
|----------------|------|------------|
| valid_tier | CHECK | tier IN ('free', 'pro') - REMOVED |

---

### 2.3 docs/db_datamodel.md Update

**Sections to Update**:
- [x] Modified table section (podcasts)
- [x] Indexes section (new partial index)
- [x] Note about removed constraint (subscriptions)

**Documentation Snippet** (add to podcasts table):
```markdown
| landing_page_eligible | BOOLEAN | NO | FALSE | Whether podcast appears on public landing page (F091) |

**Indexes**:
- INDEX: `idx_podcasts_landing_eligible` on (landing_page_eligible) WHERE landing_page_eligible = TRUE **[F091]**
```

---

### 2.4 Test Database Update

#### conftest.py Changes
- [ ] Test fixtures updated to include new column
- [ ] Default value (FALSE) works in tests

#### Test Database Schema Validation
- [ ] Tests run successfully against new schema
- [ ] Test data creation works with new field

---

## 3. API Changes

### API Changes Required
- [x] **YES** - API endpoint will be added (complete sections below)

---

### 3.1 Endpoints Added

**Endpoint 1**: Get Landing Page Podcasts

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/public/podcasts/landing-page` |
| **Frontend URL** | `/api/v1/public/podcasts/landing-page` |
| **Authentication** | None (public endpoint) |
| **Authorization** | Public |

**Request Schema**: None (GET request with no parameters)

**Response Schema (Success - 200 OK)**:
```json
{
  "podcasts": [
    {
      "podcast_id": 123,
      "title": "Tech Daily Digest",
      "description": "Your daily tech news briefing",
      "cover_image_url": "/api/podcasts/123/cover",
      "subscriber_count": 150,
      "total_play_count": 2500,
      "latest_episode": {
        "episode_id": 456,
        "title": "AI Trends in 2025",
        "description": "Exploring the latest AI developments",
        "duration_seconds": 900,
        "audio_url": "/api/episodes/456/audio",
        "published_at": "2025-12-18T08:00:00Z"
      }
    }
  ],
  "total": 5
}
```

**Response Schema (Error)**:
```json
{
  "detail": "Error message describing what went wrong"
}
```

**Status Codes**:
- `200 OK` - Success (returns list, may be empty)
- `500 Internal Server Error` - Server error

**Business Logic**:
1. Query podcasts where `landing_page_eligible = TRUE` and `is_public = TRUE` and `status = 'active'`
2. For each podcast, fetch the most recent episode with `status = 'completed'`
3. Order by most recently updated podcast (or by subscriber_count DESC)
4. Limit to 10 podcasts maximum
5. Return podcast details with latest episode info

---

### 3.2 Frontend/Backend URL Alignment Verification

**Verification Checklist**:
- [x] Backend URL matches frontend URL exactly
- [x] No path parameters needed
- [x] Response schema documented

**URL Comparison Table**:
| Backend URL | Frontend URL | Match? |
|-------------|--------------|--------|
| /api/v1/public/podcasts/landing-page | /api/v1/public/podcasts/landing-page | ✅ YES |

---

### 3.3 docs/api-design.md Update

**Sections to Update**:
- [x] Endpoint list (add new endpoint)
- [x] Endpoint documentation (full details)
- [x] Request/response examples

**Documentation Snippet** (add to api-design.md):
```markdown
### GET /api/v1/public/podcasts/landing-page

**Description**: Get podcasts featured on the landing page with their latest episodes

**Authentication**: None (public endpoint)

**Authorization**: Public

**Response (200 OK)**:
```json
{
  "podcasts": [
    {
      "podcast_id": 123,
      "title": "Tech Daily Digest",
      "description": "Your daily tech news briefing",
      "cover_image_url": "/api/podcasts/123/cover",
      "subscriber_count": 150,
      "total_play_count": 2500,
      "latest_episode": {
        "episode_id": 456,
        "title": "AI Trends in 2025",
        "duration_seconds": 900,
        "audio_url": "/api/episodes/456/audio",
        "published_at": "2025-12-18T08:00:00Z"
      }
    }
  ],
  "total": 5
}
```

**Errors**:
- 500: Internal server error
```

---

## 4. Seed Data / Configuration

### Seed Data Required
- [ ] **NO** - No seed data required

**Note**: The `landing_page_eligible` field defaults to FALSE. Admins will manually set this flag for curated podcasts via the admin panel. No seed data is needed.

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test File**: `backend/tests/unit/api/test_public_podcasts_landing.py`

**Test Cases Required**:

```python
def test_get_landing_page_podcasts_empty():
    """Test returns empty list when no eligible podcasts exist"""
    # Returns 200 with empty podcasts list

def test_get_landing_page_podcasts_with_data():
    """Test returns eligible podcasts with latest episodes"""
    # Setup: Create podcast with landing_page_eligible=True
    # Assert: Returns podcast with latest episode info

def test_get_landing_page_podcasts_excludes_ineligible():
    """Test excludes podcasts with landing_page_eligible=False"""
    # Setup: Create mix of eligible and ineligible podcasts
    # Assert: Only eligible podcasts returned

def test_get_landing_page_podcasts_excludes_private():
    """Test excludes private podcasts even if landing_page_eligible"""
    # Setup: Create eligible but private podcast
    # Assert: Not included in results

def test_get_landing_page_podcasts_excludes_archived():
    """Test excludes archived/deleted podcasts"""
    # Setup: Create eligible but archived podcast
    # Assert: Not included in results

def test_get_landing_page_podcasts_latest_episode_only():
    """Test returns only the most recent completed episode"""
    # Setup: Create podcast with multiple episodes
    # Assert: Only latest completed episode included

def test_get_landing_page_podcasts_limit():
    """Test limits results to maximum 10 podcasts"""
    # Setup: Create 15 eligible podcasts
    # Assert: Returns only 10
```

---

### 5.2 Integration Tests

**Test File**: `backend/tests/integration/api/test_public_podcasts_landing_api.py`

**Test Cases Required**:
- [x] Test API endpoint returns 200 with correct schema
- [x] Test endpoint is publicly accessible (no auth required)
- [x] Test with real database data
- [x] Test cover image URLs are correctly formatted
- [x] Test audio URLs are correctly formatted

---

### 5.3 Frontend Tests

**Test File**: `frontend/tests/unit/components/landing/*.test.tsx`

**Test Cases Required**:
- [x] HowItWorksSection renders 3 steps correctly
- [x] PersonasSection renders 3 persona cards
- [x] CreatorModeBanner renders and handles email submission
- [x] SamplePodcastsSection carousel navigation works
- [x] PublicHeader transitions on scroll
- [x] HeroSection displays new value props

---

### 5.4 E2E Tests

**Test File**: `frontend/tests/e2e/specs/landing-page-enhancement.spec.ts`

**User Flows to Test**:
1. User visits landing page → sees transparent header
2. User scrolls down → header becomes blurred/solid
3. User clicks "Listen to a Sample" → audio plays
4. User views carousel → can navigate left/right
5. User clicks "Notify Me" on Creator Mode → enters email → sees success toast
6. Pricing section shows only dynamic tiers (no Enterprise)

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: No (public landing page)
- [ ] **Authorization Required**: N/A
- [x] **Input Validation**: Email validation on Creator Mode form
- [x] **Output Sanitization**: All podcast content escaped in frontend

---

### 6.1 Input Validation

**Fields to Validate**:
| Field | Validation Rules |
|-------|------------------|
| Creator Mode email | Valid email format, max 255 chars, sanitized |

**Validation Implementation**:
- Frontend: React form validation with email regex
- Backend: Uses existing `/api/v1/feedback` endpoint which has input validation
- Feedback type: `creator_alert` (new feedback type)

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: Uses SQLAlchemy ORM
- [x] **XSS Prevention**: React escapes all output by default
- [x] **CSRF Prevention**: N/A (public GET endpoint, existing POST uses CSRF)
- [x] **Authentication**: N/A (public endpoint)
- [x] **Authorization**: N/A (public endpoint)
- [x] **Secrets Management**: No new secrets required
- [x] **Rate Limiting**: Uses existing API rate limiting
- [x] **HTTPS Only**: Enforced in production

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Landing page load time | < 2s | Lighthouse |
| API Response Time (p95) | < 200ms | API monitoring |
| Database Query Time | < 50ms | Query EXPLAIN |
| Audio preview load time | < 500ms | Network timing |

---

### 7.1 Database Performance

**Query Optimization**:
- [x] Partial index on `landing_page_eligible = TRUE` for fast filtering
- [x] Use JOIN to fetch latest episode (avoid N+1)
- [x] Limit to 10 podcasts maximum
- [x] Use eager loading for episode relationship

**Example Optimized Query**:
```sql
-- Single query with join for landing page podcasts
SELECT p.*, e.*
FROM podcasts p
LEFT JOIN LATERAL (
    SELECT *
    FROM episodes
    WHERE podcast_id = p.podcast_id
    AND status = 'completed'
    ORDER BY published_at DESC
    LIMIT 1
) e ON true
WHERE p.landing_page_eligible = TRUE
AND p.is_public = TRUE
AND p.status = 'active'
ORDER BY p.updated_at DESC
LIMIT 10;
```

---

### 7.2 Caching Strategy

**Caching Needed**: [x] Yes

| Data | Cache Type | TTL | Invalidation Strategy |
|------|------------|-----|----------------------|
| Landing page podcasts | In-memory (optional) | 5 min | On podcast publish or flag change |

**Note**: Initial implementation can skip caching. Add if performance issues arise.

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create/Modify**:
- `backend/alembic/versions/2025_12_18_XXXX_f091_add_landing_page_eligible.py` - Migration 1
- `backend/alembic/versions/2025_12_18_XXXX_f091_remove_tier_constraint.py` - Migration 2
- `backend/app/models/podcast.py` - Add `landing_page_eligible` column
- `backend/app/models/billing.py` - Remove CheckConstraint (line ~164)
- `backend/app/api/v1/public_podcasts.py` - Add new endpoint
- `backend/app/schemas/podcast.py` - Add field to schemas
- `backend/app/services/public_podcast_service.py` - Add service method

**Key Functions**:

```python
# In public_podcast_service.py
async def get_landing_page_podcasts(db: AsyncSession) -> list[LandingPagePodcast]:
    """
    Get podcasts marked for landing page display with their latest episode.

    Returns:
        List of LandingPagePodcast objects with latest episode info
    """
    # Query implementation
```

---

### 8.2 Frontend Implementation

**Files to Create**:
- `frontend/components/landing/HowItWorksSection.tsx` - New component (3 steps)
- `frontend/components/landing/PersonasSection.tsx` - New component (3 personas)
- `frontend/components/landing/CreatorModeBanner.tsx` - New component (email capture)

**Files to Modify**:
- `frontend/components/layout/PublicHeader.tsx` - Transparent → blur on scroll
- `frontend/components/landing/HeroSection.tsx` - New subtitle, audio preview, value props
- `frontend/components/landing/FeatureCardsSection.tsx` - New 5 features with copy
- `frontend/components/landing/SamplePodcastsSection.tsx` - Horizontal carousel
- `frontend/components/landing/PricingSection.tsx` - Remove Enterprise, remove Trusted By
- `frontend/app/page.tsx` - Add new sections to page structure
- `frontend/lib/api/public-podcasts.ts` - Add API function
- `frontend/lib/hooks/usePublicPodcasts.ts` - Add hook

**Key Components**:

```typescript
// HowItWorksSection.tsx
export function HowItWorksSection() {
  // 3 steps: Choose Topics → We Gather & Curate → Listen Anywhere
}

// PersonasSection.tsx
export function PersonasSection() {
  // 3 personas: Commuter, Busy Professional, Curious Mind
}

// CreatorModeBanner.tsx
export function CreatorModeBanner() {
  // Email capture form using existing feedback API
}
```

---

### 8.3 Page Structure (Final)

```
1. HEADER (transparent → blur on scroll)
2. HERO (new subtitle + audio preview + value props)
3. HOW IT WORKS (new section - 3 steps)
4. PODCAST OF THE DAY (uses landing_page_eligible podcasts)
5. FEATURES (5 cards, new benefit-focused copy)
6. USE CASE PERSONAS (new section - 3 personas)
7. SAMPLE PODCASTS (horizontal carousel with play)
8. PRICING (dynamic tiers only, no Enterprise, no Trusted By)
9. CREATOR MODE BANNER (new - email capture)
10. FOOTER
```

---

### 8.4 Content Updates

#### Hero Section Value Props (Replace Stats)

| Headline (Green) | Description (Grey) |
|------------------|-------------------|
| Personalized to your interests | Topics and news curated just for you |
| Scheduled delivery, your time | Listen when and where you want |
| Fresh content, always current | New stories every day |

#### New Features (5 Total)

| Title | Description |
|-------|-------------|
| News that matters to you | We find and curate stories based on your interests |
| Conversations, not monotone | Multiple AI voices create engaging dialogue |
| Wake up to your podcast | New episodes ready when you are |
| Your podcast, your rules | Choose how long, what topics, what news |
| Verify any story | Every fact links to original sources |

#### Personas (3 Total)

| Persona | Tagline | Description |
|---------|---------|-------------|
| The Commuter | "Catch up on the drive" | Tech news during your commute |
| The Busy Professional | "Stay informed, save time" | Key updates without endless reading |
| The Curious Mind | "Explore new topics" | Discover stories you'd never have time to read |

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [x] Deployment causes production errors
- [x] Database migration fails
- [x] Performance degrades significantly
- [x] Landing page broken

---

### 9.1 Rollback Steps

**Step 1: Revert Code**
```bash
git revert <commit-sha>
git push origin main
```

**Step 2: Rollback Database Migration**
```bash
# Rollback both migrations (in reverse order)
alembic downgrade -2

# Verify rollback
alembic current
```

**Step 3: Verify Application**
```bash
# Check application health
curl http://localhost:8000/health

# Verify landing page loads
curl http://localhost:3000/
```

---

### 9.2 Rollback Testing
- [ ] Rollback procedure documented above
- [ ] Rollback tested in staging environment
- [ ] Team notified of rollback procedure

---

## 10. Acceptance Criteria

All criteria must be met for feature to be considered complete:

### Functional Criteria
- [ ] Header transitions from transparent to blurred on scroll
- [ ] Hero section shows new subtitle and value props (no fake stats)
- [ ] "Listen to a Sample" button plays audio preview
- [ ] "How It Works" section displays 3 steps
- [ ] Features section shows 5 benefit-focused cards
- [ ] Personas section shows 3 user personas
- [ ] Sample podcasts carousel scrolls horizontally
- [ ] Pricing shows only database-driven tiers (no Enterprise card)
- [ ] "Trusted by" section removed
- [ ] Creator Mode banner captures email via feedback API
- [ ] Library hint text appears in hero or how it works
- [ ] Landing page works on mobile and desktop

### Technical Criteria
- [ ] New API endpoint returns correct data
- [ ] Database migration applied successfully
- [ ] Rollback migration works
- [ ] No console errors or warnings
- [ ] Performance targets met (< 2s load time)

### Testing Criteria
- [ ] All unit tests pass
- [ ] All integration tests pass
- [ ] All E2E tests pass
- [ ] Test coverage >= 85%

---

## 11. Definition of Done

All items must be checked before feature is considered DONE:

### Code Quality
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage >= 85%
- [ ] No linting errors (`ruff check` passes)
- [ ] No type errors (`mypy` passes)
- [ ] No security vulnerabilities (`bandit` scan clean)

### Documentation
- [ ] This design document complete
- [ ] API changes documented in `docs/api-design.md`
- [ ] DB changes documented in `docs/db_datamodel.md`
- [ ] Code comments added for complex logic

### Database
- [ ] Both Alembic migrations created and tested
- [ ] Migration rollbacks (`downgrade`) tested
- [ ] `docs/db_datamodel.md` updated with new schema

### API Alignment
- [ ] Backend endpoint matches frontend call
- [ ] `docs/api-design.md` documents new endpoint
- [ ] Response schema matches implementation

### Code Review
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)

### Deployment Ready
- [ ] Feature works locally
- [ ] Rollback procedure documented and tested
- [ ] Performance requirements met

---

## Cross-References

### Related Documents
- **Implementation Prompt (Backend)**: `docs/prompts/F091-backend-implementation-prompt.md`
- **Implementation Prompt (Frontend)**: `docs/prompts/F091-frontend-implementation-prompt.md`
- **Review Prompt (Backend)**: `docs/prompts/F091-backend-review-prompt.md`
- **Review Prompt (Frontend)**: `docs/prompts/F091-frontend-review-prompt.md`
- **Agent Launch**: `docs/prompts/F091-agent-launch.md`
- **Implementation Report**: `docs/reports/F091-implementation-report.md` (to be created)
- **Code Review Report**: `docs/reports/F091-code-review-report.md` (to be created)

### Related Features
- **Related**: F080 (Feedback system - used for Creator Mode email capture)
- **Related**: F082/F083/F084 (Billing - flexible tier system)

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `feature/F091-landing-page-enhancement`

---

**Document End**
