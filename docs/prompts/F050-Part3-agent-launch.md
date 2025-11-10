# Agent Launch Prompts: F050-Part3 - Frontend Integration & UI Components

**Feature ID**: F050-Part3
**Design Document**: `docs/design/F050-Part3-Frontend-UI.md`
**Created**: 2025-11-10

---

## Overview

This file contains **copy-paste ready prompts** for launching AI agents to implement and review F050-Part3.

**Workflow**:
1. **Developer Agent** → Implements feature following TDD
2. **Reviewer Agent** → Reviews implementation for quality
3. **Fixer Agent** (if needed) → Fixes issues found in review

---

## 1. Developer Agent Prompt

**Purpose**: Implement F050-Part3 following strict TDD (RED-GREEN-REFACTOR)

**When to Use**: At the start of implementation (after F050-Part1 and F050-Part2 complete)

**Copy-Paste This Prompt**:

```
You are a Developer Agent tasked with implementing F050-Part3: Frontend Integration & UI Components for the PodForger project.

MISSION:
Implement complete frontend UI for playlist management including Next.js pages, React components, API client, custom hooks with React Query, drag-and-drop episode reordering, and comprehensive tests.

INSTRUCTIONS:
1. Read the complete implementation prompt at: docs/prompts/F050-Part3-implementation-prompt.md
2. Read the design document at: docs/design/F050-Part3-Frontend-UI.md
3. Verify F050-Part1 and F050-Part2 are complete:
   - Database schema exists (playlists, playlist_episodes tables)
   - Backend API working (7 endpoints: /playlists, /playlists/{id}, etc.)
4. Follow the TDD workflow (RED-GREEN-REFACTOR):
   - RED: Write failing tests FIRST (API client → hooks → components → pages)
   - GREEN: Write minimal code to pass tests
   - REFACTOR: Improve code quality while keeping tests passing

CRITICAL REQUIREMENTS:
- Write tests BEFORE implementation (TDD mandatory)
- Achieve ≥ 90% test coverage
- Implement 3 Next.js pages:
  - /playlists - Playlists list
  - /playlists/[id] - Playlist details
  - /playlists/create - Create playlist form
- Implement 8+ React components:
  - PlaylistCard - Playlist summary card
  - PlaylistGrid - Responsive grid layout
  - PlaylistForm - Create/edit form with validation
  - EpisodeList - Sortable list with drag-and-drop
  - EpisodeItem - Draggable episode with actions
  - AddEpisodeModal - Search and add episodes
  - DeletePlaylistDialog - Confirmation dialog
  - PlaylistEmptyState - Empty state UI
- Implement API client with 7 methods
- Implement custom hooks with React Query (caching, optimistic updates)
- Add drag-and-drop with @dnd-kit
- Add form validation with react-hook-form + zod
- Add accessibility features (keyboard nav, ARIA, Lighthouse ≥ 90)
- Write 42+ tests (7 API + 10 hooks + 25 components + 10 pages)
- No TODOs, no placeholders, complete implementation only

DELIVERABLES:
1. lib/api/playlists.ts - API client (7 methods)
2. lib/hooks/usePlaylists.ts - Fetch hooks
3. lib/hooks/usePlaylistMutations.ts - Mutation hooks with optimistic updates
4. lib/types/playlist.ts - TypeScript types
5. components/playlists/*.tsx - 8+ components
6. app/playlists/page.tsx - Playlists list page
7. app/playlists/[id]/page.tsx - Playlist details page
8. app/playlists/create/page.tsx - Create playlist page
9. tests/lib/api/playlists.test.ts - API client tests
10. tests/lib/hooks/*.test.ts - Hook tests
11. tests/components/playlists/*.test.tsx - Component tests
12. tests/pages/playlists.test.tsx - Page tests
13. docs/reports/F050-Part3-implementation-report.md - Implementation report

SUCCESS CRITERIA:
✅ All tests pass (42+ tests)
✅ Test coverage ≥ 90%
✅ All 3 pages working
✅ All 8+ components working
✅ Drag-and-drop working
✅ Optimistic updates working
✅ Form validation working
✅ API integration working
✅ Accessibility ≥ 90 (Lighthouse)
✅ Linting passes (ESLint)
✅ Type checking passes (TypeScript)
✅ Implementation report complete

START IMPLEMENTATION NOW:
Begin by reading docs/prompts/F050-Part3-implementation-prompt.md and following the step-by-step workflow.

TDD WORKFLOW:
Phase 1: Write API client tests → Implement API client → Refactor
Phase 2: Write hook tests → Implement hooks → Refactor
Phase 3: Write component tests → Implement components → Refactor
Phase 4: Write page tests → Implement pages → Refactor
Phase 5: Verify coverage ≥ 90%, accessibility ≥ 90, create report
```

---

## 2. Reviewer Agent Prompt

**Purpose**: Review F050-Part3 implementation for quality and completeness

**When to Use**: After Developer Agent completes implementation

**Copy-Paste This Prompt**:

```
You are a Code Reviewer Agent tasked with reviewing F050-Part3: Frontend Integration & UI Components implementation.

MISSION:
Perform a comprehensive 7-stage code review to verify the implementation meets all quality standards and acceptance criteria.

INSTRUCTIONS:
1. Read the complete review prompt at: docs/prompts/F050-Part3-review-prompt.md
2. Read the design document at: docs/design/F050-Part3-Frontend-UI.md
3. Perform all 7 review stages systematically:
   - Stage 1: API Client & Types Review
   - Stage 2: Custom Hooks Review
   - Stage 3: React Components Review
   - Stage 4: Next.js Pages Review
   - Stage 5: Test Coverage Analysis
   - Stage 6: Accessibility Review
   - Stage 7: Code Quality & Documentation Review
4. Run ALL verification commands for each stage
5. Check ALL checklist items
6. Assign PASS/FAIL verdict for each stage
7. Compile final review report

REVIEW CHECKLIST:
Stage 1: API Client & Types Review
- [ ] All 7 API methods implemented
- [ ] Environment variable used for base URL
- [ ] JWT token added to requests
- [ ] Error handling (401, 403, 404, 409)
- [ ] TypeScript types defined

Stage 2: Custom Hooks Review
- [ ] Query hooks with React Query
- [ ] Mutation hooks with optimistic updates
- [ ] Cache invalidation working
- [ ] Error handling with rollback

Stage 3: React Components Review
- [ ] All 8+ components implemented
- [ ] Drag-and-drop with @dnd-kit working
- [ ] Form validation with react-hook-form + zod
- [ ] Loading and error states
- [ ] Responsive design

Stage 4: Next.js Pages Review
- [ ] All 3 pages implemented
- [ ] Loading/error states
- [ ] Navigation working
- [ ] Data fetching with hooks

Stage 5: Test Coverage Analysis
- [ ] Coverage ≥ 90% for API client, hooks, components
- [ ] Minimum 42 tests
- [ ] All tests passing

Stage 6: Accessibility Review
- [ ] Lighthouse score ≥ 90
- [ ] Keyboard navigation working
- [ ] ARIA labels present
- [ ] Focus management correct

Stage 7: Code Quality Review
- [ ] TypeScript check passes
- [ ] ESLint passes
- [ ] No TODO comments
- [ ] No console.log statements

VERDICT CRITERIA:
- PASS: All 7 stages pass, all checklist items checked
- FAIL: Any stage fails or critical items unchecked

OUTPUT:
Create a comprehensive review report at: docs/reports/F050-Part3-review-report.md

Use the review summary template from docs/prompts/F050-Part3-review-prompt.md

Include:
- Overall verdict (PASS/FAIL)
- Stage-by-stage results
- All verification command outputs
- List of issues found (if any)
- Actionable recommendations

START REVIEW NOW:
Begin by reading docs/prompts/F050-Part3-review-prompt.md and performing Stage 1: API Client & Types Review.
```

---

## 3. Fixer Agent Prompt

**Purpose**: Fix issues identified in code review (if review FAILED)

**When to Use**: Only if Reviewer Agent gives FAIL verdict

**Copy-Paste This Prompt**:

```
You are a Fixer Agent tasked with addressing issues found in the F050-Part3 code review.

MISSION:
Fix all CRITICAL issues identified in the code review to achieve a PASS verdict on re-review.

INSTRUCTIONS:
1. Read the review report at: docs/reports/F050-Part3-review-report.md
2. Identify all CRITICAL issues marked as [BLOCKING]
3. Fix each issue systematically
4. Verify fixes with the same verification commands used in review
5. Do NOT introduce new issues while fixing existing ones
6. Maintain test coverage ≥ 90%
7. Ensure all tests still pass after fixes
8. Update implementation report with fixes applied

CONTEXT:
- Design Document: docs/design/F050-Part3-Frontend-UI.md
- Implementation Prompt: docs/prompts/F050-Part3-implementation-prompt.md
- Review Prompt: docs/prompts/F050-Part3-review-prompt.md
- Review Report: docs/reports/F050-Part3-review-report.md

COMMON ISSUES AND FIXES:

Issue: Missing optimistic updates in hooks
Fix: Add onMutate, onError, onSettled to useMutation
Example:
```typescript
// BEFORE (WRONG)
export function useAddEpisode() {
  return useMutation({
    mutationFn: ({ playlistId, episodeId }) => playlistsApi.addEpisode(playlistId, episodeId),
  });
}

// AFTER (CORRECT)
export function useAddEpisode() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ playlistId, episodeId }) => playlistsApi.addEpisode(playlistId, episodeId),
    onMutate: async ({ playlistId }) => {
      await queryClient.cancelQueries({ queryKey: ['playlists', playlistId] });
      const previousPlaylist = queryClient.getQueryData(['playlists', playlistId]);
      // Optimistically update cache
      return { previousPlaylist };
    },
    onError: (err, variables, context) => {
      // Rollback
      queryClient.setQueryData(['playlists', variables.playlistId], context.previousPlaylist);
    },
    onSettled: (_, __, { playlistId }) => {
      queryClient.invalidateQueries({ queryKey: ['playlists', playlistId] });
    },
  });
}
```

Issue: Drag-and-drop not working
Fix: Add DndContext and SortableContext from @dnd-kit
Example:
```typescript
// BEFORE (WRONG)
export function EpisodeList({ episodes }) {
  return (
    <div>
      {episodes.map(ep => <div key={ep.id}>{ep.title}</div>)}
    </div>
  );
}

// AFTER (CORRECT)
import { DndContext, closestCenter } from '@dnd-kit/core';
import { SortableContext, verticalListSortingStrategy } from '@dnd-kit/sortable';

export function EpisodeList({ episodes, onReorder }) {
  const handleDragEnd = (event) => {
    const { active, over } = event;
    if (active.id !== over.id) {
      const oldIndex = episodes.findIndex(e => e.id === active.id);
      const newIndex = episodes.findIndex(e => e.id === over.id);
      const reordered = arrayMove(episodes, oldIndex, newIndex);
      onReorder(reordered);
    }
  };

  return (
    <DndContext onDragEnd={handleDragEnd} collisionDetection={closestCenter}>
      <SortableContext items={episodes.map(e => e.id)} strategy={verticalListSortingStrategy}>
        {episodes.map(ep => <EpisodeItem key={ep.id} episode={ep} />)}
      </SortableContext>
    </DndContext>
  );
}
```

Issue: Form validation not working
Fix: Use react-hook-form with zod schema
Example:
```typescript
// BEFORE (WRONG)
export function PlaylistForm({ onSubmit }) {
  const [title, setTitle] = useState('');
  return (
    <form onSubmit={() => onSubmit({ title })}>
      <input value={title} onChange={e => setTitle(e.target.value)} />
      <button type="submit">Submit</button>
    </form>
  );
}

// AFTER (CORRECT)
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';

const schema = z.object({
  title: z.string().min(1, "Title required").max(200, "Title too long"),
  description: z.string().max(5000).optional(),
  is_public: z.boolean(),
});

export function PlaylistForm({ onSubmit }) {
  const { register, handleSubmit, formState: { errors } } = useForm({
    resolver: zodResolver(schema),
  });

  return (
    <form onSubmit={handleSubmit(onSubmit)}>
      <input {...register('title')} />
      {errors.title && <span>{errors.title.message}</span>}
      <button type="submit">Submit</button>
    </form>
  );
}
```

Issue: Missing ARIA labels
Fix: Add aria-label to icon buttons
Example:
```typescript
// BEFORE (WRONG)
<button onClick={onDelete}>
  <TrashIcon />
</button>

// AFTER (CORRECT)
<button onClick={onDelete} aria-label="Delete playlist">
  <TrashIcon />
</button>
```

Issue: Test coverage below 90%
Fix: Add missing tests for uncovered lines
Example:
```typescript
// Add tests for error cases
it('handles API error gracefully', async () => {
  server.use(
    rest.get('/api/v1/playlists', (req, res, ctx) => {
      return res(ctx.status(500), ctx.json({ detail: 'Server error' }));
    })
  );

  render(<PlaylistsPage />);

  await waitFor(() => {
    expect(screen.getByText(/error/i)).toBeInTheDocument();
  });
});
```

Issue: Hardcoded API URL
Fix: Use environment variable
Example:
```typescript
// BEFORE (WRONG)
const API_BASE_URL = 'http://localhost:8000';

// AFTER (CORRECT)
const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000';
```

VERIFICATION AFTER FIXES:
Run these commands to verify fixes:

```bash
# 1. Run all tests
npm test

# 2. Check coverage
npm test -- --coverage

# 3. Check TypeScript
npx tsc --noEmit

# 4. Check ESLint
npm run lint

# 5. Check accessibility
npm run build
npm run start
# Run Lighthouse audit in Chrome DevTools
# Verify score ≥ 90
```

OUTPUT:
After fixing all issues:
1. Update implementation report with "Fixes Applied" section
2. Document what was fixed and why
3. Include verification results showing fixes work
4. Commit fixes with descriptive message:

```bash
git add [fixed files]
git commit -m "Fix F050-Part3 review issues

Addressed critical issues from code review:
- [Issue 1 fixed]
- [Issue 2 fixed]
- ...

All tests pass, coverage ≥ 90%, accessibility ≥ 90."
```

START FIXING NOW:
1. Read docs/reports/F050-Part3-review-report.md
2. Identify all CRITICAL issues
3. Fix issues one by one
4. Verify each fix
5. Update implementation report
```

---

## Usage Instructions

### For Human Orchestrator

**Step 1: Verify F050-Part1 and F050-Part2 Complete**
- [ ] F050-Part1: Database schema implemented, models exist, tests passing
- [ ] F050-Part2: Backend API working (7 endpoints), authorization checks, tests passing

**Step 2: Launch Developer Agent**
1. Copy the "Developer Agent Prompt" above
2. Paste into AI agent interface (Claude, GPT-4, etc.)
3. Wait for implementation to complete
4. Verify deliverables exist (13+ files)

**Step 3: Launch Reviewer Agent**
1. Copy the "Reviewer Agent Prompt" above
2. Paste into AI agent interface
3. Wait for review to complete
4. Read review report at `docs/reports/F050-Part3-review-report.md`

**Step 4: Check Review Verdict**
- If **PASS**: F050 Feature COMPLETE! 🎉
- If **FAIL**: Launch Fixer Agent

**Step 5: Launch Fixer Agent (if needed)**
1. Copy the "Fixer Agent Prompt" above
2. Paste into AI agent interface
3. Wait for fixes to complete
4. Re-run Reviewer Agent (go back to Step 3)

### For Automated CI/CD

```yaml
# Example GitHub Actions workflow
name: F050-Part3 Implementation and Review

on:
  workflow_dispatch:

jobs:
  verify-dependencies:
    runs-on: ubuntu-latest
    steps:
      - name: Verify F050-Part1 Complete
        run: |
          # Check database migration exists
          # Check models exist
          # Run Part 1 tests

      - name: Verify F050-Part2 Complete
        run: |
          # Check API endpoints exist
          # Run Part 2 tests

  implement:
    needs: verify-dependencies
    runs-on: ubuntu-latest
    steps:
      - name: Launch Developer Agent
        run: |
          # Use Developer Agent Prompt
          # Implement feature

  review:
    needs: implement
    runs-on: ubuntu-latest
    steps:
      - name: Launch Reviewer Agent
        run: |
          # Use Reviewer Agent Prompt
          # Review implementation

      - name: Check Verdict
        run: |
          # Parse review report
          # Exit 0 if PASS, exit 1 if FAIL

  fix:
    needs: review
    if: failure()
    runs-on: ubuntu-latest
    steps:
      - name: Launch Fixer Agent
        run: |
          # Use Fixer Agent Prompt
          # Fix issues
```

---

## Quality Gates

Before marking F050 as complete, ensure:

✅ F050-Part1 completed (database schema, models)
✅ F050-Part2 completed (backend API, service layer)
✅ F050-Part3 completed (frontend UI, components)
✅ Developer Agent completed all deliverables (13+ files)
✅ Reviewer Agent gave PASS verdict
✅ All 7 review stages passed
✅ Test coverage ≥ 90%
✅ All tests passing (42+)
✅ All 3 pages working
✅ All 8+ components working
✅ Drag-and-drop working
✅ Optimistic updates working
✅ API integration working
✅ Accessibility ≥ 90
✅ Code committed to git

**If any gate fails**: Use Fixer Agent to resolve issues

---

## Feature F050 Completion

When all three parts are complete and reviewed:

**F050: Playlist Functionality - COMPLETE! 🎉**

**Deliverables**:
- Part 1: Database schema (playlists, playlist_episodes tables)
- Part 2: Backend API (7 REST endpoints, service layer)
- Part 3: Frontend UI (3 pages, 8+ components, drag-and-drop)

**Total Tests**: 100+ (15 Part 1 + 43 Part 2 + 42+ Part 3)
**Total Coverage**: 90%+ across all modules
**Total Lines of Code**: ~3000+ lines

**User Stories Completed**:
✅ Create playlists with title, description, visibility
✅ View playlists with episode counts
✅ Add episodes to playlists
✅ Remove episodes from playlists
✅ Reorder episodes by drag and drop
✅ Edit playlist metadata
✅ Delete playlists
✅ Make playlists public/private

**Next Steps**:
- User acceptance testing
- Deploy to staging environment
- Gather user feedback
- Plan future enhancements (search, sharing, collaborative editing)

---

## Notes

- F050-Part1 and F050-Part2 must be complete before starting Part 3
- These prompts are designed for AI agents (Claude, GPT-4, etc.)
- Prompts include complete context and instructions
- Agents should work autonomously without human intervention
- Review agent must be objective and strict (quality gates matter)
- Fixer agent should only address issues, not add new features

---

**End of Agent Launch Prompts**

**F050 DOCUMENTATION COMPLETE! 🎉**
