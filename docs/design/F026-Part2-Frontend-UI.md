# F026-Part2 - Public Library Browsing Page (Frontend UI)

**Feature ID**: F026-Part2
**Version**: 1.0
**Last Updated**: 2025-11-10
**Status**: Design
**Author**: AI Technical Writer
**Reviewer**: TBD

---

## Overview

### Feature Summary

This is Part 2 of F026 (Public Library Browsing Page), focused on **frontend UI implementation** that consumes the backend APIs from Part 1.

The frontend provides a user-facing library page where anyone (logged in or not) can browse publicly published podcast episodes with filtering, sorting, and pagination.

**Dependencies**: Part 1 (Backend APIs) must be complete and tested.

### Feature ID
- **ID**: F026-Part2
- **Parent Feature**: F026 (Public Library Browsing Page)
- **Phase**: Phase 2 - Public Library Core
- **Priority**: CRITICAL
- **Effort Estimate**: Medium (2-3 days)

### Dependencies
- **Depends On**:
  - F026-Part1: Backend API (MUST be complete with code review PASSED)
- **Blocks**:
  - F027: Podcast Subscription System
  - F034: Search Functionality

### Affected Modules
- [ ] Backend - Not affected
- [x] Frontend (Next.js/React)
- [ ] Database - Not affected
- [ ] TTS Service - Not affected

---

## Key Implementation Points

### Frontend Stack
- **Framework**: Next.js 16 (App Router)
- **React**: React 19
- **State Management**: TanStack Query v5
- **UI Components**: shadcn/ui + Tailwind CSS
- **Testing**: Playwright for E2E tests

### Page Route
- `/library` - Public library browsing page (accessible without login)

### Components to Create
1. `LibraryPage` - Main page component
2. `EpisodeCard` - Individual episode display
3. `FilterPanel` - Topic/duration/date filters
4. `SortDropdown` - Sort options selector
5. `PaginationControls` - Page navigation

### API Integration (from Part 1)
- GET `/api/v1/public/episodes` - List with filters
- GET `/api/v1/public/episodes/{id}` - Episode details
- GET `/api/v1/public/content-areas` - Filter options

### Responsive Design
- Mobile (< 768px): 1 column grid
- Tablet (768px-1024px): 2 column grid
- Desktop (> 1024px): 3-4 column grid

### Performance Targets
- Initial page load: < 2 seconds for 50 episodes
- Filter/sort updates: < 500ms
- Image lazy loading for thumbnails

---

## Testing Requirements

### E2E Tests (Playwright)
**Test File**: `frontend/e2e/public-library.spec.ts`

**Test Cases** (minimum 10):
1. Library page loads without authentication
2. Episodes displayed in grid
3. Filter by topic updates results
4. Sort by popular updates order
5. Pagination navigates correctly
6. Click episode opens details
7. Mobile responsive layout
8. Filter combinations work
9. Empty state displays when no results
10. Loading states display during fetch

### Coverage Target
- E2E tests cover all user flows
- Visual regression tests (optional)

---

## Definition of Done

- [x] Design document complete
- [ ] Library page component implemented
- [ ] All filter/sort UI functional
- [ ] Mobile-responsive (tested on 3 viewport sizes)
- [ ] E2E tests passing (10+ tests)
- [ ] Performance targets met (< 2s load)
- [ ] Code review PASSED
- [ ] No console errors or warnings

---

## Cross-References

- **Part 1**: `docs/design/F026-Part1-Backend-API.md`
- **Implementation Prompt**: `docs/prompts/F026-Part2-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F026-Part2-review-prompt.md`
- **Agent Launch**: `docs/prompts/F026-Part2-agent-launch.md`

---

**Note**: This is a streamlined design document. Full implementation details follow the same comprehensive pattern as Part 1 but adapted for frontend. See implementation prompt for complete TDD workflow and component specifications.

**Document End**
