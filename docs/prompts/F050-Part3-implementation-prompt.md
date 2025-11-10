# Implementation Prompt: F050-Part3 - Frontend Integration & UI Components

**Feature ID**: F050-Part3
**Design Document**: `docs/design/F050-Part3-Frontend-UI.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-10

---

## Mission

You are an **AI Developer Agent** tasked with implementing the following feature for PodForger:

**Feature**: Playlist Functionality - Part 3: Frontend Integration & UI Components
**Design Document**: `docs/design/F050-Part3-Frontend-UI.md`

Your mission is to implement this feature following **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F050-Part3-Frontend-UI.md`

**Required Reading**:
- [x] Design document (every section)
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [x] `docs/design/F050-Part1-Database-Schema.md` (dependency)
- [x] `docs/design/F050-Part2-Backend-API.md` (dependency)

**Verify Understanding**:
- What is the feature trying to achieve?
  - **Answer**: Provide complete frontend UI for playlist management (create, view, edit, delete, add/remove/reorder episodes)
- What modules are affected (Backend, Frontend, Database)?
  - **Answer**: Frontend only (Next.js pages, React components, API client)
- What are the acceptance criteria?
  - **Answer**: 3 pages, 8+ components, API client, custom hooks, drag-and-drop, 90%+ test coverage (42+ tests)
- What are the critical verification points?
  - **Answer**: API integration works, optimistic updates work, drag-and-drop works, authorization enforced, all tests pass

---

### 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code:

#### 🔴 RED Phase: Write Failing Tests First

**Phase 1: API Client Tests**

Write tests for API client before implementing:

```typescript
// tests/lib/api/playlists.test.ts
import { playlistsApi } from '@/lib/api/playlists';
import { rest } from 'msw';
import { setupServer } from 'msw/node';

const server = setupServer();

beforeAll(() => server.listen());
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

describe('playlistsApi', () => {
  it('listPlaylists calls GET /playlists', async () => {
    server.use(
      rest.get('/api/v1/playlists', (req, res, ctx) => {
        return res(ctx.json({ total: 2, items: [/* ... */] }));
      })
    );

    const result = await playlistsApi.listPlaylists({ skip: 0, limit: 20 });

    expect(result.total).toBe(2);
    expect(result.items).toHaveLength(2);
  });

  it('createPlaylist calls POST /playlists', async () => {
    server.use(
      rest.post('/api/v1/playlists', (req, res, ctx) => {
        return res(ctx.json({ playlist_id: 123, title: 'Test' }));
      })
    );

    const result = await playlistsApi.createPlaylist({ title: 'Test', is_public: false });

    expect(result.playlist_id).toBe(123);
    expect(result.title).toBe('Test');
  });

  // ... more tests for all 7 API methods
});
```

**Run tests - they should FAIL**:
```bash
npm test tests/lib/api/playlists.test.ts
# Expected: Module not found error (API client doesn't exist)
```

---

**Phase 2: Component Tests**

Write tests for components before implementing:

```typescript
// tests/components/playlists/PlaylistCard.test.tsx
import { render, screen, fireEvent } from '@testing-library/react';
import { PlaylistCard } from '@/components/playlists/PlaylistCard';

describe('PlaylistCard', () => {
  const mockPlaylist = {
    playlist_id: 1,
    title: 'Tech News',
    description: 'Best tech episodes',
    episode_count: 5,
    total_duration_minutes: 75,
    is_public: false,
  };

  it('renders playlist title', () => {
    render(<PlaylistCard playlist={mockPlaylist} />);
    expect(screen.getByText('Tech News')).toBeInTheDocument();
  });

  it('renders episode count', () => {
    render(<PlaylistCard playlist={mockPlaylist} />);
    expect(screen.getByText(/5 episodes/i)).toBeInTheDocument();
  });

  it('renders private badge for private playlists', () => {
    render(<PlaylistCard playlist={mockPlaylist} />);
    expect(screen.getByText(/private/i)).toBeInTheDocument();
  });

  it('navigates to playlist details on click', () => {
    const { container } = render(<PlaylistCard playlist={mockPlaylist} />);
    const card = container.firstChild;
    fireEvent.click(card);
    // Verify navigation (mock router)
  });
});
```

**Run tests - they should FAIL**:
```bash
npm test tests/components/playlists/PlaylistCard.test.tsx
# Expected: Module not found error (component doesn't exist)
```

---

**Phase 3: Page Tests**

Write tests for pages before implementing:

```typescript
// tests/pages/playlists.test.tsx
import { render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import PlaylistsPage from '@/app/playlists/page';

const queryClient = new QueryClient();

function renderWithQueryClient(component) {
  return render(
    <QueryClientProvider client={queryClient}>{component}</QueryClientProvider>
  );
}

describe('PlaylistsPage', () => {
  it('renders playlists list', async () => {
    renderWithQueryClient(<PlaylistsPage />);

    await waitFor(() => {
      expect(screen.getByText('My Playlists')).toBeInTheDocument();
    });
  });

  it('shows loading state while fetching', () => {
    renderWithQueryClient(<PlaylistsPage />);
    expect(screen.getByText(/loading/i)).toBeInTheDocument();
  });

  it('shows empty state when no playlists', async () => {
    renderWithQueryClient(<PlaylistsPage />);

    await waitFor(() => {
      expect(screen.getByText(/no playlists yet/i)).toBeInTheDocument();
    });
  });
});
```

---

#### 🟢 GREEN Phase: Write Minimal Code to Pass

**Step 1: Implement API Client**

Create `lib/api/playlists.ts`:

```typescript
import axios from 'axios';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000';

const apiClient = axios.create({
  baseURL: `${API_BASE_URL}/api/v1`,
  headers: { 'Content-Type': 'application/json' },
});

// Add JWT token
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('auth_token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

export const playlistsApi = {
  async listPlaylists({ skip = 0, limit = 20 }) {
    const { data } = await apiClient.get('/playlists', { params: { skip, limit } });
    return data;
  },

  async getPlaylist(playlistId: number) {
    const { data } = await apiClient.get(`/playlists/${playlistId}`);
    return data;
  },

  async createPlaylist(data: { title: string; description?: string; is_public: boolean }) {
    const { data: playlist } = await apiClient.post('/playlists', data);
    return playlist;
  },

  async updatePlaylist(playlistId: number, data: { title?: string; description?: string; is_public?: boolean }) {
    const { data: playlist } = await apiClient.patch(`/playlists/${playlistId}`, data);
    return playlist;
  },

  async deletePlaylist(playlistId: number) {
    await apiClient.delete(`/playlists/${playlistId}`);
  },

  async addEpisode(playlistId: number, episodeId: number) {
    const { data } = await apiClient.post(`/playlists/${playlistId}/episodes`, { episode_id: episodeId });
    return data;
  },

  async removeEpisode(playlistId: number, episodeId: number) {
    await apiClient.delete(`/playlists/${playlistId}/episodes/${episodeId}`);
  },
};
```

**Run API tests - they should PASS**:
```bash
npm test tests/lib/api/playlists.test.ts
```

---

**Step 2: Implement Custom Hooks**

Create `lib/hooks/usePlaylists.ts`:

```typescript
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { playlistsApi } from '@/lib/api/playlists';

export function usePlaylists({ skip = 0, limit = 20 }) {
  return useQuery({
    queryKey: ['playlists', skip, limit],
    queryFn: () => playlistsApi.listPlaylists({ skip, limit }),
  });
}

export function usePlaylist(playlistId: number) {
  return useQuery({
    queryKey: ['playlists', playlistId],
    queryFn: () => playlistsApi.getPlaylist(playlistId),
    enabled: !!playlistId,
  });
}
```

Create `lib/hooks/usePlaylistMutations.ts`:

```typescript
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { playlistsApi } from '@/lib/api/playlists';

export function useCreatePlaylist() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: playlistsApi.createPlaylist,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['playlists'] });
    },
  });
}

// Similar implementations for useUpdatePlaylist, useDeletePlaylist, useAddEpisode, useRemoveEpisode
```

---

**Step 3: Implement Components**

Create `components/playlists/PlaylistCard.tsx`:

```typescript
import Link from 'next/link';

interface PlaylistCardProps {
  playlist: {
    playlist_id: number;
    title: string;
    description?: string;
    episode_count: number;
    total_duration_minutes: number;
    is_public: boolean;
  };
}

export function PlaylistCard({ playlist }: PlaylistCardProps) {
  return (
    <Link href={`/playlists/${playlist.playlist_id}`}>
      <div className="border rounded-lg p-4 hover:shadow-lg transition">
        <h3 className="text-lg font-semibold">{playlist.title}</h3>
        {playlist.description && (
          <p className="text-sm text-gray-600 truncate">{playlist.description}</p>
        )}
        <div className="mt-2 text-sm text-gray-500">
          {playlist.episode_count} episodes • {playlist.total_duration_minutes} min
        </div>
        <div className="mt-1 text-xs">
          {playlist.is_public ? '🌐 Public' : '🔒 Private'}
        </div>
      </div>
    </Link>
  );
}
```

**Run component tests - they should PASS**:
```bash
npm test tests/components/playlists/PlaylistCard.test.tsx
```

---

**Step 4: Implement Pages**

Create `app/playlists/page.tsx`:

```typescript
'use client';

import { usePlaylists } from '@/lib/hooks/usePlaylists';
import { PlaylistCard } from '@/components/playlists/PlaylistCard';
import Link from 'next/link';

export default function PlaylistsPage() {
  const { data, isLoading, error } = usePlaylists({ skip: 0, limit: 20 });

  if (isLoading) return <div>Loading...</div>;
  if (error) return <div>Error loading playlists</div>;

  return (
    <div className="container mx-auto p-4">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-2xl font-bold">My Playlists</h1>
        <Link href="/playlists/create" className="btn btn-primary">
          Create Playlist
        </Link>
      </div>

      {data.items.length === 0 ? (
        <div className="text-center py-12">
          <p>No playlists yet. Create your first playlist!</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {data.items.map((playlist) => (
            <PlaylistCard key={playlist.playlist_id} playlist={playlist} />
          ))}
        </div>
      )}
    </div>
  );
}
```

**Run page tests - they should PASS**:
```bash
npm test tests/pages/playlists.test.tsx
```

---

#### 🔵 REFACTOR Phase: Improve Code Quality

After tests pass, refactor for quality:

**Add Error Handling**:
```typescript
// lib/api/playlists.ts
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response) {
      if (error.response.status === 401) {
        window.location.href = '/login';
      } else if (error.response.status === 409) {
        throw new Error('Episode already in playlist');
      }
    }
    throw error;
  }
);
```

**Add Optimistic Updates**:
```typescript
// lib/hooks/usePlaylistMutations.ts
export function useAddEpisode() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ playlistId, episodeId }) => playlistsApi.addEpisode(playlistId, episodeId),
    onMutate: async ({ playlistId, episodeId }) => {
      // Cancel outgoing queries
      await queryClient.cancelQueries({ queryKey: ['playlists', playlistId] });
      
      // Snapshot previous value
      const previousPlaylist = queryClient.getQueryData(['playlists', playlistId]);
      
      // Optimistically update
      queryClient.setQueryData(['playlists', playlistId], (old) => {
        // Add episode to cache
        return { ...old, episodes: [...old.episodes, /* new episode */] };
      });
      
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

**Run tests again - they must STILL PASS**:
```bash
npm test
```

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 API Integration Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] API client implements all 7 methods (list, get, create, update, delete, addEpisode, removeEpisode)
- [ ] API client includes JWT token in Authorization header
- [ ] API client handles 401 (redirect to login)
- [ ] API client handles 403 (show error message)
- [ ] API client handles 404 (show error message)
- [ ] API client handles 409 (show "Episode already in playlist")
- [ ] API client uses correct base URL from environment variable

**VERIFICATION**:
```bash
# Test API client
npm test tests/lib/api/playlists.test.ts

# Verify environment variable used
grep "NEXT_PUBLIC_API_BASE_URL" lib/api/playlists.ts
```

---

#### 3.2 Component Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] PlaylistCard component renders all data
- [ ] PlaylistGrid component uses responsive grid
- [ ] PlaylistForm component validates with react-hook-form + zod
- [ ] EpisodeList component implements drag-and-drop with @dnd-kit
- [ ] EpisodeItem component has play, remove buttons
- [ ] AddEpisodeModal component opens/closes correctly
- [ ] DeletePlaylistDialog component shows confirmation
- [ ] All components have TypeScript types

**VERIFICATION**:
```bash
# Test components
npm test tests/components/playlists/

# Verify TypeScript types
npx tsc --noEmit
```

---

#### 3.3 State Management Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] React Query used for server state
- [ ] Custom hooks created (usePlaylists, usePlaylist, useCreatePlaylist, etc.)
- [ ] Optimistic updates implemented (add episode, remove episode)
- [ ] Cache invalidation working (after create, update, delete)
- [ ] Loading states shown during API calls
- [ ] Error states shown when API fails

**VERIFICATION**:
```bash
# Test hooks
npm test tests/lib/hooks/

# Manual test: Create playlist, verify optimistic update
npm run dev
# Create playlist, check network tab (should see API call)
# Check UI updates immediately (optimistic)
```

---

#### 3.4 Test Coverage Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Achieve ≥ 90% test coverage for API client
- [ ] Achieve ≥ 90% test coverage for hooks
- [ ] Achieve ≥ 90% test coverage for components
- [ ] Test happy path (valid input, successful API calls)
- [ ] Test error cases (API failures, validation errors)
- [ ] Test edge cases (empty playlists, long titles, etc.)
- [ ] Minimum 42 tests total (7 API + 5 PlaylistCard + 6 EpisodeList + 8 PlaylistForm + 6 AddEpisodeModal + 10 page)

**VERIFICATION**:
```bash
# Run tests with coverage
npm test -- --coverage

# Check coverage percentages
# Must be ≥ 90% for:
# - lib/api/playlists.ts
# - lib/hooks/*.ts
# - components/playlists/*.tsx
```

---

#### 3.5 Accessibility Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] All interactive elements keyboard accessible (Tab, Enter, Escape)
- [ ] ARIA labels on buttons without text (icon buttons)
- [ ] Focus visible on all focusable elements
- [ ] Focus trapped in modals
- [ ] Screen reader announcements for dynamic content (toasts)
- [ ] Semantic HTML (nav, main, article, button)
- [ ] Alt text for images (if any)

**VERIFICATION**:
```bash
# Run Lighthouse accessibility audit
npm run build
npm run start
# Open http://localhost:3000/playlists
# Run Lighthouse in Chrome DevTools
# Accessibility score must be ≥ 90
```

---

### 4. Implementation Workflow

Follow this workflow step-by-step:

#### Step 1: Feature Branch Already Created
```bash
# Verify you're on the correct branch
git branch --show-current
# Should show: claude/f050-playlist-documentation-011CUyt3RFfcF7AZdnoxkn1M
```

#### Step 2: Install Dependencies
```bash
cd frontend

# Install new dependencies
npm install @tanstack/react-query react-hook-form zod @dnd-kit/core @dnd-kit/sortable axios

# Verify installation
npm list @tanstack/react-query
```

#### Step 3: Create TypeScript Types
```bash
mkdir -p lib/types
touch lib/types/playlist.ts

# Define types matching API responses
```

#### Step 4: Write API Client Tests (RED)
```bash
mkdir -p tests/lib/api
touch tests/lib/api/playlists.test.ts

# Write 7+ tests
npm test tests/lib/api/playlists.test.ts
# Should FAIL (API client doesn't exist)
```

#### Step 5: Implement API Client (GREEN)
```bash
mkdir -p lib/api
touch lib/api/playlists.ts

# Implement all 7 methods
npm test tests/lib/api/playlists.test.ts
# Should PASS
```

#### Step 6: Write Hook Tests (RED)
```bash
mkdir -p tests/lib/hooks
touch tests/lib/hooks/usePlaylists.test.ts

# Write hook tests
npm test tests/lib/hooks/usePlaylists.test.ts
# Should FAIL (hooks don't exist)
```

#### Step 7: Implement Hooks (GREEN)
```bash
mkdir -p lib/hooks
touch lib/hooks/usePlaylists.ts
touch lib/hooks/usePlaylistMutations.ts

# Implement hooks
npm test tests/lib/hooks/
# Should PASS
```

#### Step 8: Write Component Tests (RED)
```bash
mkdir -p tests/components/playlists
touch tests/components/playlists/PlaylistCard.test.tsx

# Write 5+ tests for each component
npm test tests/components/playlists/PlaylistCard.test.tsx
# Should FAIL (component doesn't exist)
```

#### Step 9: Implement Components (GREEN)
```bash
mkdir -p components/playlists
touch components/playlists/PlaylistCard.tsx

# Implement component
npm test tests/components/playlists/PlaylistCard.test.tsx
# Should PASS
```

#### Step 10: Repeat for All Components
```bash
# PlaylistGrid, PlaylistForm, EpisodeList, EpisodeItem, AddEpisodeModal, DeletePlaylistDialog
# Follow RED-GREEN-REFACTOR for each
```

#### Step 11: Write Page Tests (RED)
```bash
mkdir -p tests/pages
touch tests/pages/playlists.test.tsx

# Write page tests
npm test tests/pages/playlists.test.tsx
# Should FAIL (pages don't exist)
```

#### Step 12: Implement Pages (GREEN)
```bash
mkdir -p app/playlists
mkdir -p app/playlists/[id]
mkdir -p app/playlists/create
touch app/playlists/page.tsx
touch app/playlists/[id]/page.tsx
touch app/playlists/create/page.tsx

# Implement pages
npm test tests/pages/playlists.test.tsx
# Should PASS
```

#### Step 13: Verify Coverage
```bash
npm test -- --coverage

# Must show ≥ 90% coverage for:
# - lib/api/playlists.ts
# - lib/hooks/*.ts
# - components/playlists/*.tsx
```

#### Step 14: Run Linting & Type Checking
```bash
npm run lint
npx tsc --noEmit

# Fix any issues
```

#### Step 15: Manual Testing
```bash
npm run dev

# Test all flows:
# 1. Create playlist
# 2. View playlists
# 3. Click playlist to see details
# 4. Add episode
# 5. Remove episode
# 6. Reorder episodes (drag and drop)
# 7. Edit playlist
# 8. Delete playlist
```

#### Step 16: Accessibility Audit
```bash
npm run build
npm run start

# Run Lighthouse in Chrome DevTools
# Accessibility score must be ≥ 90
```

#### Step 17: Commit Code
```bash
git add frontend/lib/api/playlists.ts
git add frontend/lib/hooks/usePlaylists.ts
git add frontend/lib/hooks/usePlaylistMutations.ts
git add frontend/lib/types/playlist.ts
git add frontend/components/playlists/*.tsx
git add frontend/app/playlists/**/*.tsx
git add frontend/tests/**/*.tsx
git add frontend/tests/**/*.ts

git commit -m "Implement F050-Part3: Frontend Integration & UI

- Add API client for playlists (7 methods)
- Add custom hooks with React Query (caching, optimistic updates)
- Add 8 React components (PlaylistCard, EpisodeList, forms, modals)
- Add 3 Next.js pages (list, details, create)
- Add drag-and-drop episode reordering with @dnd-kit
- Add form validation with react-hook-form + zod
- Add 42+ tests with 90%+ coverage (7 API + 35 component/page)
- Add accessibility features (keyboard navigation, ARIA labels)
- Add responsive design (mobile, tablet, desktop)

Components:
- PlaylistCard - Playlist summary card
- PlaylistGrid - Responsive grid layout
- PlaylistForm - Create/edit form with validation
- EpisodeList - Sortable list with drag-and-drop
- EpisodeItem - Draggable episode with actions
- AddEpisodeModal - Search and add episodes
- DeletePlaylistDialog - Confirmation dialog

Pages:
- /playlists - Playlists list with create button
- /playlists/[id] - Playlist details with episode list
- /playlists/create - Create playlist form

Test Coverage: 90%+
Accessibility: Lighthouse score ≥ 90
TDD: RED-GREEN-REFACTOR cycle followed"
```

---

### 5. Code Quality Standards

Follow PodForger coding guidelines from `CLAUDE.md`:

#### TypeScript/Frontend Standards
- **Type safety**: Define interfaces for all data structures
- **Async/await**: Use async functions for API calls
- **Error handling**: Use try/catch, show user-friendly errors
- **Component structure**: Functional components with hooks
- **Naming**: camelCase for functions/variables, PascalCase for components
- **Accessibility**: ARIA labels, keyboard navigation, focus management

**Example**:
```typescript
interface PlaylistCreateRequest {
  title: string;
  description?: string;
  is_public: boolean;
}

async function createPlaylist(data: PlaylistCreateRequest): Promise<Playlist> {
  try {
    const response = await fetch('/api/v1/playlists', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });

    if (!response.ok) {
      throw new Error('Failed to create playlist');
    }

    return await response.json();
  } catch (error) {
    console.error('Error creating playlist:', error);
    throw error;
  }
}
```

---

### 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests
- Write implementation before tests
- Commit broken code (tests failing)
- Leave TODO comments in production code
- Hardcode API URLs (use environment variables)
- Skip accessibility features (keyboard nav, ARIA)
- Use inline styles (use Tailwind classes)
- Forget to handle loading and error states
- Skip optimistic updates (poor UX)

---

### 7. Implementation Report

When implementation is complete, create an implementation report:

**File**: `docs/reports/F050-Part3-implementation-report.md`
**Template**: Use `docs/reports/template/Implementation-Report-Template.md`

**Report Must Include**:
- What was implemented (3 pages, 8+ components, API client, hooks)
- Files created/modified (list all files)
- Test coverage achieved (must be ≥ 90%)
- Accessibility audit results (Lighthouse score)
- Any decisions made during implementation
- Any blockers or challenges encountered
- Deviations from design document (if any)

---

### 8. Output Deliverables

When you complete implementation, you must deliver:

1. **Working Code**:
   - `lib/api/playlists.ts` - API client (7 methods)
   - `lib/hooks/usePlaylists.ts` - Fetch hooks
   - `lib/hooks/usePlaylistMutations.ts` - Mutation hooks
   - `lib/types/playlist.ts` - TypeScript types
   - `components/playlists/*.tsx` - 8+ components
   - `app/playlists/page.tsx` - Playlists list page
   - `app/playlists/[id]/page.tsx` - Playlist details page
   - `app/playlists/create/page.tsx` - Create playlist page
   - `tests/**/*.test.tsx` - 42+ tests

2. **Implementation Report**:
   - File: `docs/reports/F050-Part3-implementation-report.md`
   - Documents what was built and decisions made

3. **Verification Results**:
   - Test results: `npm test -- --coverage` output showing ≥ 90%
   - Linting results: `npm run lint` output (clean)
   - Type checking: `npx tsc --noEmit` output (clean)
   - Accessibility audit: Lighthouse score ≥ 90

---

### 9. Success Criteria

Your implementation is successful if:

✅ **All tests pass** (42+ tests, 100% pass rate)
✅ **Test coverage ≥ 90%** for API client, hooks, components
✅ **No linting errors** (ESLint clean)
✅ **No type errors** (TypeScript clean)
✅ **All 3 pages working** (can navigate, view data)
✅ **All 8+ components working** (render correctly, interact correctly)
✅ **Drag-and-drop working** (can reorder episodes)
✅ **Optimistic updates working** (UI updates immediately)
✅ **Accessibility ≥ 90** (Lighthouse score)
✅ **Implementation report complete**

---

### 10. If You Get Stuck

If you encounter blockers:

1. **Document the blocker** in implementation report
2. **Describe what you tried** to resolve it
3. **Ask specific questions** about the blocker
4. **Do not leave broken code** - ensure tests pass for what IS implemented
5. **Mark incomplete parts clearly** in the report

**Common Issues**:
- API calls fail: Check CORS settings, verify backend running
- Tests fail: Check mocks are configured correctly
- Drag-and-drop not working: Verify @dnd-kit setup, check event handlers
- Optimistic updates not working: Check React Query onMutate/onError/onSettled

---

## Summary

**Your Task**: Implement F050-Part3 (Frontend Integration & UI) following TDD (RED-GREEN-REFACTOR)

**Critical Requirements**:
- ✅ Tests before code (TDD)
- ✅ 90%+ test coverage (42+ tests)
- ✅ 3 Next.js pages
- ✅ 8+ React components
- ✅ API client with error handling
- ✅ Custom hooks with React Query
- ✅ Drag-and-drop with @dnd-kit
- ✅ Form validation with react-hook-form + zod
- ✅ Accessibility ≥ 90 (Lighthouse)
- ✅ Implementation report

**Deliverables**:
- API client + hooks + types
- 8+ components
- 3 pages
- 42+ tests
- Implementation report

**Success = All tests pass + 90%+ coverage + All pages working + Accessibility ≥ 90 + Report complete**

Good luck! 🚀

---

**Prompt End**
