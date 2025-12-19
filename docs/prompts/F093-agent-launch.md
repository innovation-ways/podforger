# F093 Agent Launch Sequence

**Feature**: F093 - Episode Segment Enhancement
**Design Document**: `docs/design/DD-F093-Episode-Segment-Enhancement.md`
**Estimated Total Time**: 8-12 hours

---

## Feature Summary

This feature enhances the episode detail page's segment information panel:

1. **Topic Segments**: Display topic title (not "Segment X"), topic description, and research references with relevance filtering
2. **News Segments**: Display RSS articles used in the segment with source links and popovers
3. **Script Enhancement**: Replace "Speaker X:" with actual caster names in bold accent color
4. **Non-Topic Segments**: Show descriptive labels (Introduction, Closing) instead of "Segment X"

---

## Phase Overview

| Phase | Description | Est. Hours | Dependencies |
|-------|-------------|------------|--------------|
| 1 | Backend Implementation | 2-3 | None |
| 2 | Backend Code Review | 1 | Phase 1 |
| 3 | Frontend Implementation | 3-5 | Phase 1 (API available) |
| 4 | Frontend Code Review | 1-2 | Phase 3 |
| 5 | Integration Testing | 1-2 | Phases 2, 4 |

**Parallelization**: After Phase 1 completes and passes review, Phase 3 can begin. Backend and Frontend can be developed by different agents.

---

## Agent Launch Instructions

### Phase 1: Backend Implementation (MUST RUN FIRST)

```
Please implement the backend portion of F093 - Episode Segment Enhancement.

Read and follow the implementation prompt:
docs/prompts/F093-backend-implementation-prompt.md

Key requirements:
- Create seed file for research_min_relevance config (database/seed/018_research_config.sql)
- Add extract_domain_from_url utility function
- Add new Pydantic schemas (TopicInfoResponse, TopicReferenceResponse, NewsArticleResponse)
- Extend episode service with helper methods:
  - _get_topic_info(topic_id)
  - _get_topic_references(topic_id, min_relevance)
  - _get_news_articles(episode_id)
- Modify get_episode_detail to include enhanced segment data
- Ensure public episode endpoint also returns enhanced data
- Test coverage ≥85%
- Follow TDD: Write tests FIRST, then implementation

Create implementation report when done:
docs/reports/F093-backend-implementation-report.md
```

**Verify before proceeding**:
- [ ] Seed data applies successfully
- [ ] Config value readable from database
- [ ] All unit tests pass
- [ ] API endpoint returns enhanced segment data
- [ ] Domain extraction works correctly

---

### Phase 2: Backend Code Review (After Phase 1)

```
Please review the backend implementation of F093 - Episode Segment Enhancement.

Read and follow the review prompt:
docs/prompts/F093-backend-review-prompt.md

Review areas:
- Seed data (idempotent, correct values)
- Domain extraction utility (edge cases)
- Pydantic schemas (field types, optional handling)
- Service methods (N+1 queries, performance)
- Config value usage
- Test coverage and quality
- Security (JSON parsing, URL handling)
- Code quality (linting, types)

Create review report:
docs/reports/F093-backend-code-review-report.md

Decision: PASS (merge to feature branch) or FAIL (require fixes)
```

**Blockers for Phase 3**:
- Any CRITICAL issues must be resolved
- Any HIGH issues should be resolved or have mitigation plan

---

### Phase 3: Frontend Implementation (After Phase 2 PASS)

```
Please implement the frontend portion of F093 - Episode Segment Enhancement.

Read and follow the implementation prompt:
docs/prompts/F093-frontend-implementation-prompt.md

Key requirements:
- Add TypeScript types for TopicInfo, TopicReference, NewsArticle
- Create ReferencePopover component (with accessible popover)
- Create NewsArticlePopover component
- Create ReferencesSection component (hides when empty)
- Create NewsArticlesSection component (hides when empty)
- Create ScriptDisplay component (replaces Speaker X with caster names)
- Update SegmentDetailPanel with all enhancements:
  - Topic title for topic segments
  - Descriptive labels for non-topic segments
  - Topic description section
  - References section
  - News articles section
  - Enhanced script display
- Ensure responsive design
- Ensure accessibility (WCAG 2.1 AA)
- Write unit and E2E tests

Create implementation report when done:
docs/reports/F093-frontend-implementation-report.md
```

**Note**: Ensure backend API is deployed/available before testing integration.

---

### Phase 4: Frontend Code Review (After Phase 3)

```
Please review the frontend implementation of F093 - Episode Segment Enhancement.

Read and follow the review prompt:
docs/prompts/F093-frontend-review-prompt.md

Review areas:
- TypeScript types (match backend schemas)
- Component structure and implementation
- SegmentDetailPanel updates:
  - Header logic (topic title vs descriptive labels)
  - Conditional section rendering
  - Section order
- Popover components:
  - Accessibility (focus, keyboard nav)
  - External link security
  - Date formatting
- ScriptDisplay:
  - Speaker replacement logic
  - Caster name styling
- Responsive design
- Test coverage
- Code quality

Create review report:
docs/reports/F093-frontend-code-review-report.md

Decision: PASS (merge to feature branch) or FAIL (require fixes)
```

---

### Phase 5: Integration Testing (After Phases 2, 4 PASS)

```
Please perform integration testing for F093 - Episode Segment Enhancement.

Test scenarios:
1. Episode detail page loads with enhanced segment data
2. Topic segment shows:
   - Topic title (not "Segment X")
   - Topic description
   - References section with popovers
3. News segment shows:
   - News articles section with popovers
4. Script displays caster names (not Speaker X)
5. Intro/Outro segments show descriptive labels
6. References hidden when empty
7. Popovers work with hover/click
8. External links open in new tab
9. Responsive design works on mobile
10. Public library episode page has same enhancements

Run commands:
cd backend && pytest tests/integration/api/test_episode_detail_f093.py -v
cd frontend && npm run test:e2e -- --grep "Segment Enhancement"

Create integration test report:
docs/reports/F093-integration-test-report.md

Include:
- Test scenarios and results
- Screenshots of enhanced segments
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

- [ ] Design document reviewed and approved: `docs/design/DD-F093-Episode-Segment-Enhancement.md`
- [ ] Feature branch created: `feature/F093-episode-segment-enhancement`
- [ ] Database migrations are up to date (`alembic upgrade head`)
- [ ] Test data exists (episodes with topic segments, news segments, search results)
- [ ] Docker environment is working
- [ ] Backend API accessible at localhost:8000
- [ ] Frontend accessible at localhost:3000

---

## Reference Documents

| Document | Purpose |
|----------|---------|
| `docs/design/DD-F093-Episode-Segment-Enhancement.md` | Full design specification |
| `docs/prompts/F093-backend-implementation-prompt.md` | Backend implementation |
| `docs/prompts/F093-frontend-implementation-prompt.md` | Frontend implementation |
| `docs/prompts/F093-backend-review-prompt.md` | Backend code review |
| `docs/prompts/F093-frontend-review-prompt.md` | Frontend code review |

---

## Reference Source Files

### Backend (To Create/Modify)
- `database/seed/018_research_config.sql` - New seed file
- `backend/app/core/utils.py` - Add domain extraction utility
- `backend/app/schemas/episode.py` - Add new schemas
- `backend/app/services/episode_service.py` - Extend with helper methods
- `backend/app/services/public_podcast_service.py` - Extend for public episodes
- `backend/tests/unit/services/test_episode_service_f093.py` - Unit tests
- `backend/tests/integration/api/test_episode_detail_f093.py` - Integration tests

### Frontend (To Create/Modify)
- `frontend/lib/types/episode.ts` - Add new types
- `frontend/components/episodes/ReferencePopover.tsx` - New component
- `frontend/components/episodes/NewsArticlePopover.tsx` - New component
- `frontend/components/episodes/ReferencesSection.tsx` - New component
- `frontend/components/episodes/NewsArticlesSection.tsx` - New component
- `frontend/components/episodes/ScriptDisplay.tsx` - New component
- `frontend/components/episodes/SegmentDetailPanel.tsx` - Major updates
- `frontend/components/episodes/index.ts` - Export new components
- `frontend/tests/unit/components/episodes/SegmentDetailPanel.test.tsx` - Update tests
- `frontend/tests/e2e/specs/episode-segment-enhancement.spec.ts` - E2E tests

---

## Success Criteria

F093 is complete when:

1. **Config**: `research_min_relevance` config exists in `podforger_config`
2. **API**: Episode detail returns enhanced segment data with:
   - `topicInfo` for topic segments
   - `references` for topic segments (filtered by relevance)
   - `newsArticles` for news segments
3. **Topic Segments**: Show topic title, description, and references
4. **News Segments**: Show articles with source links and popovers
5. **Script**: Displays caster names instead of "Speaker X"
6. **Non-Topic Segments**: Show descriptive labels (not "Segment X")
7. **Popovers**: Show summary and retrieval/publish dates
8. **External Links**: Open in new tab with proper security attributes
9. **Responsive**: Works on mobile devices
10. **Accessible**: Meets WCAG 2.1 AA
11. **Tests**: All unit and E2E tests pass
12. **Coverage**: ≥85% for new code
13. **Code Review**: PASS with no critical/high issues

---

## Rollback Plan

If issues occur during deployment:

1. **Backend**: Revert code changes
   ```bash
   git revert <commit-sha>
   git push origin main
   ```

2. **Seed Data**: Remove config if needed
   ```bash
   psql -d podforger -c "DELETE FROM podforger_config WHERE module='research' AND config_key='research_min_relevance';"
   ```

3. **Frontend**: Deploy previous version
   ```bash
   git checkout main -- frontend/
   npm run build && npm run start
   ```

**Note**: This feature is additive - the API returns additional optional fields that old frontends will simply ignore.

---

## Post-Launch Verification

After deploying to production:

1. **Visual Check**: Navigate to episode detail, verify enhanced segments
2. **Topic Segment**: Click topic segment, verify title/description/references
3. **News Segment**: Click news segment, verify articles display
4. **Script**: Verify caster names appear instead of Speaker X
5. **Popover**: Click reference/article, verify popover content
6. **External Link**: Click source link, verify opens in new tab
7. **Mobile Test**: Check responsive layout on phone
8. **Public Episode**: Verify public library episodes also enhanced

---

## Test Data Requirements

Ensure test database has:

1. **Episode with Topic Segments**:
   - At least one topic segment with `topic_id` set
   - Topic has `topic_title` and `topic_description`
   - Topic has `topic_search_results` with varying `relevance_score`

2. **Episode with News Segment**:
   - News segment linked to episode
   - `episode_articles` records linking to `rss_articles`
   - Articles have summaries and publish dates

3. **Episode with Multiple Casters**:
   - Segments with `participating_casters` array
   - Script text with "Speaker 1:" and "Speaker 2:" prefixes

---

**Document End**
