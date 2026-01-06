# Implementation Prompt: F106 - Scheduled Episode Visibility (Frontend)

**Feature ID**: F106
**Design Document**: `docs/design/DD-F106-Scheduled-Episode-Visibility.md`
**Target Agent**: Frontend Implementation Agent
**Created**: 2026-01-06
**Workflow**: Workflow A - Phase 3 (Implementation)

---

## AI Development Strategy Context

**Use Specialized Agent**: `docs/prompts/agents/05_FRONTEND_IMPLEMENTATION_AGENT.md`

**Type Safety Requirements**:
- Auto-generated types from OpenAPI must be used
- Never define types manually that can be generated
- Strict TypeScript mode

---

## Mission

You are implementing the **frontend** portion of F106 - Scheduled Episode Visibility. This is primarily a **field rename** task:

1. Rename `publishedAt` → `publicPublishedDate` in all TypeScript types and components
2. Ensure `publishedDate` is properly typed and handled
3. Update any components that display or use these fields

**Note**: This is a breaking API change. The backend will return `public_published_date` instead of `published_at`.

---

## Required Reading

**BEFORE STARTING, read these documents**:

1. **Design Document**: `docs/design/DD-F106-Scheduled-Episode-Visibility.md`
2. **PodForger Guidelines**: `CLAUDE.md`

---

## Implementation Tasks

### Task 1: Update TypeScript Types

**File**: `frontend/lib/types/episode.ts`

**Changes**:
1. Rename `publishedAt` → `publicPublishedDate`
2. Ensure `publishedDate` is included

**Before**:
```typescript
export interface Episode {
  episodeId: number;
  podcastId: number;
  title: string | null;
  status: EpisodeStatus;
  isPublic: boolean;
  publishedAt: string | null;  // OLD NAME
  createdDate: string;
  completedDate: string | null;
  // ...
}
```

**After**:
```typescript
export interface Episode {
  episodeId: number;
  podcastId: number;
  title: string | null;
  status: EpisodeStatus;
  isPublic: boolean;
  publishedDate: string | null;       // F106: Visibility time
  publicPublishedDate: string | null; // F025: Renamed from publishedAt
  createdDate: string;
  completedDate: string | null;
  // ...
}
```

---

### Task 2: Update Generated Types

**File**: `frontend/src/types/api/episodes.generated.ts`

Search for all occurrences of `publishedAt` or `published_at` and update to `publicPublishedDate` or `public_published_date`.

**Pattern**:
```typescript
// Before
published_at?: string | null;
publishedAt?: string | null;

// After
public_published_date?: string | null;
publicPublishedDate?: string | null;
```

---

### Task 3: Find and Update All Component References

**Search for all usages**:
```bash
# Find all files referencing publishedAt
grep -r "publishedAt\|published_at" frontend/

# Find all files referencing the episode type
grep -r "Episode\." frontend/components/
grep -r "episode\." frontend/components/
```

**Files likely to need updates**:
- `frontend/components/episodes/*.tsx`
- `frontend/components/library/*.tsx`
- `frontend/components/podcasts/*.tsx`
- `frontend/app/(dashboard)/dashboard/episodes/*.tsx`
- `frontend/app/(dashboard)/podcasts/[id]/episodes/*.tsx`

**For each occurrence**:
1. If referencing `publishedAt` for public library features (F025), rename to `publicPublishedDate`
2. If referencing `publishedDate` for visibility, ensure proper handling

---

### Task 4: Update API Response Handlers

**Files to check**:
- `frontend/lib/api/episodes.ts`
- `frontend/lib/api/podcasts.ts`
- `frontend/lib/api/public-podcasts.ts`

If there's any response transformation or field mapping, update:
```typescript
// Before
const episode = {
  ...data,
  publishedAt: data.published_at,
};

// After
const episode = {
  ...data,
  publishedDate: data.published_date,
  publicPublishedDate: data.public_published_date,
};
```

---

### Task 5: Update Display Components

If any components display the publication date for public episodes, update the field reference:

**Before**:
```tsx
<span>{episode.publishedAt ? formatDate(episode.publishedAt) : 'Not published'}</span>
```

**After**:
```tsx
<span>{episode.publicPublishedDate ? formatDate(episode.publicPublishedDate) : 'Not published'}</span>
```

---

### Task 6: Verify No Hardcoded Field Names

Search for any hardcoded API field names:
```bash
grep -r "published_at" frontend/
grep -r "publishedAt" frontend/
```

Update all occurrences to use the new field names.

---

## Test Requirements

### Unit Tests

**Update existing tests** that reference `publishedAt`:

**Files to check**:
- `frontend/tests/unit/components/episodes/*.test.tsx`
- `frontend/tests/unit/components/library/*.test.tsx`

**Changes needed**:
```typescript
// Before
const mockEpisode = {
  episodeId: 1,
  publishedAt: '2025-01-06T10:00:00Z',
  // ...
};

// After
const mockEpisode = {
  episodeId: 1,
  publishedDate: '2025-01-06T09:00:00Z',
  publicPublishedDate: '2025-01-06T10:00:00Z',
  // ...
};
```

### Type Tests

**Verify types compile correctly**:
```bash
cd frontend
npm run type-check
```

---

## Search Commands

Use these commands to find all files needing updates:

```bash
# Find TypeScript files with publishedAt
grep -rl "publishedAt" frontend/ --include="*.ts" --include="*.tsx"

# Find files with published_at (snake_case)
grep -rl "published_at" frontend/ --include="*.ts" --include="*.tsx"

# Count occurrences
grep -c "publishedAt\|published_at" frontend/**/*.{ts,tsx}
```

---

## Critical Requirements Checklist

### Type Updates
- [ ] `frontend/lib/types/episode.ts` updated
- [ ] `frontend/src/types/api/episodes.generated.ts` updated
- [ ] All episode-related types updated

### Component Updates
- [ ] All components using `publishedAt` updated to `publicPublishedDate`
- [ ] All components handle `publishedDate` correctly

### API Updates
- [ ] API response handlers updated
- [ ] No hardcoded `published_at` field names remaining

### Tests
- [ ] All test mocks updated
- [ ] Type check passes: `npm run type-check`
- [ ] Lint passes: `npm run lint`
- [ ] Tests pass: `npm run test`

---

## Verification Steps

After implementation:

```bash
# 1. Type check
cd frontend
npm run type-check

# 2. Lint
npm run lint

# 3. Run tests
npm run test

# 4. Build (catches runtime issues)
npm run build

# 5. Manual verification
# Start dev server and verify episodes display correctly
npm run dev
```

---

## Deliverables

When implementation is complete, provide:

1. **Updated Type Files**
2. **Updated Components** (list all files modified)
3. **Updated Tests**
4. **Verification Results** (type-check, lint, test outputs)

---

## Notes

- This is primarily a **rename** task, not a behavior change
- The backend handles all visibility filtering logic
- Frontend just needs to use the new field names
- Pay attention to both camelCase (`publishedAt`) and snake_case (`published_at`) in different contexts

---

**Implementation Prompt End**
