# F091 Agent Launch Sequence

**Feature**: F091 - Landing Page Enhancement
**Design Document**: `docs/design/DD-F091-Landing-Page-Enhancement.md`
**Estimated Total Time**: 12-18 hours

---

## Phase Overview

| Phase | Description | Est. Hours | Dependencies |
|-------|-------------|------------|--------------|
| 1 | Backend Implementation | 3-4 | None |
| 2 | Backend Code Review | 1-2 | Phase 1 |
| 3 | Frontend Implementation | 6-8 | Phase 1 (API available) |
| 4 | Frontend Code Review | 2-3 | Phase 3 |
| 5 | Integration Testing | 1-2 | Phases 2, 4 |

**Parallelization**: After Phase 1 completes and passes review, Phase 3 can begin. Backend and Frontend can be developed by different agents.

---

## Agent Launch Instructions

### Phase 1: Backend Implementation (MUST RUN FIRST)

```
Please implement the backend portion of F091 - Landing Page Enhancement.

Read and follow the implementation prompt:
docs/prompts/F091-backend-implementation-prompt.md

Key requirements:
- Create 2 Alembic migrations (landing_page_eligible, remove tier constraint)
- Update Podcast model with new column
- Update Billing model (remove CheckConstraint)
- Add LandingPage schemas to podcast.py
- Add GET /api/v1/public/podcasts/landing-page endpoint
- Implement service method with efficient query
- Test coverage ≥85%
- Follow TDD: Write tests FIRST, then implementation

Create implementation report when done:
docs/reports/F091-backend-implementation-report.md
```

**Verify before proceeding**:
- [ ] Migrations apply and rollback successfully
- [ ] All tests pass
- [ ] API endpoint returns correct response

---

### Phase 2: Backend Code Review (After Phase 1)

```
Please review the backend implementation of F091 - Landing Page Enhancement.

Read and follow the review prompt:
docs/prompts/F091-backend-review-prompt.md

Review areas:
- Database migrations (upgrade + downgrade)
- Model updates
- API endpoint implementation
- Service method (N+1 queries, index usage)
- Test coverage and quality
- Security (SQL injection, data exposure)
- Code quality (linting, types)

Create review report:
docs/reports/F091-backend-code-review-report.md

Decision: PASS (merge to feature branch) or FAIL (require fixes)
```

**Blockers for Phase 3**:
- Any CRITICAL issues must be resolved
- Any HIGH issues should be resolved or have mitigation plan

---

### Phase 3: Frontend Implementation (After Phase 2 PASS)

```
Please implement the frontend portion of F091 - Landing Page Enhancement.

Read and follow the implementation prompt:
docs/prompts/F091-frontend-implementation-prompt.md

Key requirements:
- Update PublicHeader with transparent/blur scroll behavior
- Update HeroSection (subtitle, audio preview, value props)
- Create HowItWorksSection (3 steps)
- Update FeatureCardsSection (5 benefit-focused features)
- Create PersonasSection (3 persona cards)
- Convert SamplePodcastsSection to horizontal carousel
- Update PricingSection (remove Enterprise, remove Trusted By)
- Create CreatorModeBanner (email capture)
- Update landing page to include all sections
- Write E2E and unit tests

Create implementation report when done:
docs/reports/F091-frontend-implementation-report.md
```

**Note**: Ensure backend API is deployed/available before testing integration.

---

### Phase 4: Frontend Code Review (After Phase 3)

```
Please review the frontend implementation of F091 - Landing Page Enhancement.

Read and follow the review prompt:
docs/prompts/F091-frontend-review-prompt.md

Review areas:
- Component structure and implementation
- Landing page section order
- Header scroll behavior
- Hero updates (subtitle, audio, value props)
- How It Works section
- Features section content
- Personas section
- Sample Podcasts carousel
- Pricing removals (Enterprise, Trusted By)
- Creator Mode email capture
- API integration
- Test coverage
- Accessibility (WCAG 2.1 AA)
- Performance (bundle size, lazy loading)
- Code quality

Create review report:
docs/reports/F091-frontend-code-review-report.md

Decision: PASS (merge to feature branch) or FAIL (require fixes)
```

---

### Phase 5: Integration Testing (After Phases 2, 4 PASS)

```
Please perform integration testing for F091 - Landing Page Enhancement.

Test scenarios:
1. Landing page loads correctly with all sections
2. Header transitions from transparent to blur on scroll
3. Audio preview plays sample podcast
4. Carousel navigates correctly (arrows and swipe)
5. Landing page podcasts fetch from API
6. Creator Mode email capture submits to feedback API
7. Pricing shows dynamic tiers without Enterprise
8. All sections responsive on mobile
9. Accessibility audit passes

Run commands:
cd frontend && npm run test:e2e -- --grep "landing"
cd frontend && npm run test:a11y

Create integration test report:
docs/reports/F091-integration-test-report.md

Include:
- Test scenarios and results
- Screenshots of key sections
- Accessibility audit results
- Performance metrics (LCP, CLS, FID)
- Any issues found
```

---

## Execution Order

### Sequential Execution (Safest)

```
Phase 1 → Phase 2 → Phase 3 → Phase 4 → Phase 5
```

### Parallel Execution (Faster - requires coordination)

```
Phase 1 → Phase 2 ─┐
                   ├→ Phase 5
Phase 3 → Phase 4 ─┘
```

**Note**: Phase 3 can start after Phase 1 completes (API available), but should wait for Phase 2 PASS before merging.

---

## Pre-Launch Checklist

Before launching implementation agents:

- [ ] Design document reviewed and approved: `docs/design/DD-F091-Landing-Page-Enhancement.md`
- [ ] Feature branch created: `feature/F091-landing-page-enhancement`
- [ ] `docs/db_datamodel.md` updated with new column
- [ ] `docs/api-design.md` updated with new endpoint
- [ ] Database migrations are up to date (`alembic upgrade head`)
- [ ] Docker environment is working
- [ ] Sample podcast audio file ready: `frontend/public/assets/sample-podcast.mp3`

---

## Reference Documents

| Document | Purpose |
|----------|---------|
| `docs/design/DD-F091-Landing-Page-Enhancement.md` | Full design specification |
| `docs/prompts/F091-backend-implementation-prompt.md` | Backend implementation |
| `docs/prompts/F091-frontend-implementation-prompt.md` | Frontend implementation |
| `docs/prompts/F091-backend-review-prompt.md` | Backend code review |
| `docs/prompts/F091-frontend-review-prompt.md` | Frontend code review |

---

## Reference Source Files

### Backend (To Modify)
- `backend/alembic/versions/` - New migrations
- `backend/app/models/podcast.py` - Add landing_page_eligible
- `backend/app/models/billing.py` - Remove tier constraint
- `backend/app/schemas/podcast.py` - Add LandingPage schemas
- `backend/app/api/v1/public_podcasts.py` - Add endpoint
- `backend/app/services/public_podcast_service.py` - Add service method

### Frontend (To Modify)
- `frontend/components/layout/PublicHeader.tsx` - Scroll behavior
- `frontend/components/landing/HeroSection.tsx` - New content
- `frontend/components/landing/HowItWorksSection.tsx` - New component
- `frontend/components/landing/FeatureCardsSection.tsx` - Updated content
- `frontend/components/landing/PersonasSection.tsx` - New component
- `frontend/components/landing/SamplePodcastsSection.tsx` - Carousel
- `frontend/components/landing/PricingSection.tsx` - Remove Enterprise
- `frontend/components/landing/CreatorModeBanner.tsx` - New component
- `frontend/app/page.tsx` - Add new sections

### Frontend Assets (To Add)
- `frontend/public/assets/sample-podcast.mp3` - Audio preview file

---

## Success Criteria

F091 is complete when:

1. **Database** has `landing_page_eligible` column on podcasts table
2. **Database** has tier constraint removed from subscriptions table
3. **API** returns landing page podcasts at `/api/v1/public/podcasts/landing-page`
4. **Header** transitions from transparent to blur on scroll
5. **Hero** shows new subtitle, audio preview, and value props (no fake stats)
6. **How It Works** section displays 3-step flow
7. **Features** section shows 5 benefit-focused features
8. **Personas** section shows 3 persona cards
9. **Sample Podcasts** displays as horizontal carousel with API data
10. **Pricing** shows dynamic tiers without Enterprise card or Trusted By
11. **Creator Mode** banner captures emails to feedback API
12. **All tests** pass with required coverage
13. **Accessibility** audit passes WCAG 2.1 AA
14. **Code review** passes with no critical/major issues

---

## Rollback Plan

If issues occur during deployment:

1. **Database**: Migrations have proper `downgrade()` functions
   ```bash
   alembic downgrade -2  # Rollback both F091 migrations
   ```

2. **Backend**: Revert code changes, keep database as-is (backward compatible)

3. **Frontend**: Deploy previous version from git
   ```bash
   git checkout main -- frontend/
   npm run build && npm run start
   ```

4. **Feature Flag** (optional): Add `FEATURE_F091_ENABLED` env var to gate new sections

---

## Post-Launch Verification

After deploying to production:

1. **Visual Check**: Browse landing page, verify all sections render
2. **Scroll Test**: Verify header blur transition
3. **Audio Test**: Play sample podcast preview
4. **Carousel Test**: Navigate sample podcasts
5. **Email Test**: Submit Creator Mode email, verify in feedback table
6. **Mobile Test**: Check responsive layout on phone
7. **Performance**: Run Lighthouse audit (target: Performance > 90)

---

**Document End**
