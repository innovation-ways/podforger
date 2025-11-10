# Design Document: F050-Part3 - Frontend Integration & UI Components

**Feature ID**: F050-Part3
**Feature Name**: Playlist Functionality - Frontend Integration & UI Components
**Status**: Design Phase
**Created**: 2025-11-10
**Last Updated**: 2025-11-10
**Author**: AI Development System

---

## Table of Contents

1. [Overview](#overview)
2. [Dependencies](#dependencies)
3. [Component Architecture](#component-architecture)
4. [Page Components](#page-components)
5. [UI Components](#ui-components)
6. [State Management](#state-management)
7. [API Integration](#api-integration)
8. [User Flows](#user-flows)
9. [Accessibility](#accessibility)
10. [Performance Requirements](#performance-requirements)
11. [Test Requirements](#test-requirements)
12. [Implementation Workflow](#implementation-workflow)
13. [Rollback Plan](#rollback-plan)
14. [Acceptance Criteria](#acceptance-criteria)
15. [Definition of Done](#definition-of-done)

---

## 1. Overview

### 1.1 Purpose

F050-Part3 completes the Playlist Functionality feature by providing a full frontend user interface. This includes:
- Creating and managing playlists through intuitive UI
- Browsing user's playlists with episode counts
- Adding/removing episodes from playlists with drag-and-drop reordering
- Sharing playlists publicly
- Responsive design for mobile and desktop

### 1.2 Scope

**In Scope**:
- 3 Next.js pages (Playlists list, Playlist details, Create/edit playlist)
- 8 React components (PlaylistCard, EpisodeList, AddEpisodeModal, etc.)
- API client for playlist operations
- Form validation with react-hook-form + zod
- Drag-and-drop episode reordering with dnd-kit
- Optimistic UI updates
- Comprehensive component tests (90%+ coverage)

**Out of Scope**:
- Playlist search/filtering (future enhancement)
- Playlist sharing via link (future enhancement)
- Playlist collaborative editing (future enhancement)
- Playlist export (future enhancement)

### 1.3 Architecture Context

```
┌─────────────────────────────────────────────┐
│         Frontend (Next.js 15, React 19)     │  ◄── THIS PART (Part 3)
│                                             │
│  ┌──────────────┐      ┌────────────────┐  │
│  │    Pages     │      │   Components   │  │
│  │              │      │                │  │
│  │ /playlists   │◄────▶│ PlaylistCard   │  │
│  │ /playlists/  │      │ EpisodeList    │  │
│  │  [id]        │      │ AddEpisode     │  │
│  │ /playlists/  │      │ DragDrop       │  │
│  │  create      │      │ Forms          │  │
│  └──────────────┘      └────────────────┘  │
│           │                      │          │
│           ▼                      ▼          │
│  ┌──────────────────────────────────────┐  │
│  │       API Client (Fetch/Axios)       │  │
│  │   playlistsApi.createPlaylist()      │  │
│  │   playlistsApi.addEpisode()          │  │
│  └──────────────────────────────────────┘  │
└─────────────────┬───────────────────────────┘
                  │ HTTP/JSON
                  ▼
┌─────────────────────────────────────────────┐
│          Backend (FastAPI)                  │  (Part 2 - Already implemented)
│   /api/v1/playlists (7 endpoints)           │
└─────────────────────────────────────────────┘
```

### 1.4 User Stories

**As a podcast listener, I want to**:
1. View all my playlists in a grid with episode counts and cover images
2. Create a new playlist with a title, description, and visibility setting
3. Click a playlist to see its episode list with play buttons
4. Add episodes to a playlist from the episode page
5. Remove episodes from a playlist with a single click
6. Reorder episodes in a playlist by dragging and dropping
7. Edit playlist title, description, and visibility
8. Delete a playlist I no longer need
9. See visual feedback when operations succeed or fail
10. Use the interface on mobile and desktop devices

---

## 2. Dependencies

### 2.1 Prerequisites

**Must be completed before starting Part 3**:
- [x] F050-Part1: Database Schema & Backend Models
- [x] F050-Part2: Backend API & Services
  - 7 API endpoints working
  - Authorization checks in place
  - Position reordering implemented

### 2.2 External Dependencies

**Frontend Packages** (to be added to package.json):
- `next` >= 15.0.0 - Next.js framework
- `react` >= 19.0.0 - React library
- `react-hook-form` >= 7.48.0 - Form handling
- `zod` >= 3.22.0 - Schema validation
- `@dnd-kit/core` >= 6.1.0 - Drag and drop
- `@dnd-kit/sortable` >= 8.0.0 - Sortable lists
- `axios` >= 1.6.0 - HTTP client (or native fetch)

**Design System** (assuming Tailwind CSS already in project):
- Tailwind CSS >= 3.4.0
- Headless UI >= 1.7.0 (for modals, dropdowns)

---

## 3. Component Architecture

### 3.1 Component Hierarchy

```
app/
├── playlists/
│   ├── page.tsx                    # Playlists list page
│   ├── [id]/
│   │   └── page.tsx                # Playlist details page
│   └── create/
│       └── page.tsx                # Create playlist page
│
components/
├── playlists/
│   ├── PlaylistCard.tsx            # Playlist card component
│   ├── PlaylistGrid.tsx            # Grid of playlist cards
│   ├── PlaylistForm.tsx            # Create/edit playlist form
│   ├── EpisodeList.tsx             # List of episodes in playlist
│   ├── EpisodeItem.tsx             # Single episode in list (draggable)
│   ├── AddEpisodeModal.tsx         # Modal to add episodes
│   ├── DeletePlaylistDialog.tsx    # Confirmation dialog
│   └── PlaylistEmptyState.tsx      # Empty state UI
│
lib/
├── api/
│   └── playlists.ts                # API client functions
├── hooks/
│   ├── usePlaylists.ts             # Fetch playlists hook
│   ├── usePlaylist.ts              # Fetch single playlist hook
│   └── usePlaylistMutations.ts     # Create/update/delete hooks
└── types/
    └── playlist.ts                 # TypeScript types
```

### 3.2 Component Responsibilities

| Component | Responsibility |
|-----------|---------------|
| `PlaylistCard` | Display playlist summary (title, episode count, cover image) |
| `PlaylistGrid` | Grid layout of PlaylistCard components |
| `PlaylistForm` | Form for creating/editing playlist metadata |
| `EpisodeList` | Sortable list of episodes with drag-and-drop |
| `EpisodeItem` | Single draggable episode with play button and remove action |
| `AddEpisodeModal` | Search and select episodes to add |
| `DeletePlaylistDialog` | Confirmation dialog before deleting |
| `PlaylistEmptyState` | Message when no playlists exist |

---

## 4. Page Components

### 4.1 Playlists List Page

**Route**: `/playlists`

**Purpose**: Display all user's playlists in a grid with actions to create, view, and delete.

**Layout**:
```
┌────────────────────────────────────────────────────────┐
│ Header                                                 │
│ ┌────────────────────┐                                │
│ │ My Playlists    [+ Create Playlist]                 │
│ └────────────────────┘                                │
│                                                        │
│ ┌──────────┐ ┌──────────┐ ┌──────────┐               │
│ │ Cover    │ │ Cover    │ │ Cover    │               │
│ │          │ │          │ │          │               │
│ │ Tech     │ │ History  │ │ Music    │               │
│ │ News     │ │ Favorites│ │ Mix      │               │
│ │          │ │          │ │          │               │
│ │ 5 eps    │ │ 3 eps    │ │ 10 eps   │               │
│ │ 75 min   │ │ 45 min   │ │ 150 min  │               │
│ └──────────┘ └──────────┘ └──────────┘               │
│                                                        │
│ [Load More]                                            │
└────────────────────────────────────────────────────────┘
```

**Features**:
- Grid of PlaylistCard components (responsive: 1 col mobile, 2 cols tablet, 3+ cols desktop)
- "Create Playlist" button (navigates to /playlists/create)
- Click card to navigate to /playlists/[id]
- Pagination (load more button or infinite scroll)
- Empty state if no playlists

**Data Fetching**:
```typescript
const { data, isLoading, error } = usePlaylists({ skip: 0, limit: 20 });
```

**Error Handling**:
- Network error: Show error toast, retry button
- Unauthorized: Redirect to login

---

### 4.2 Playlist Details Page

**Route**: `/playlists/[id]`

**Purpose**: Display playlist metadata and episode list with actions to add, remove, reorder episodes.

**Layout**:
```
┌────────────────────────────────────────────────────────┐
│ Header                                                 │
│ ┌────────────────────────────────────────────────┐    │
│ │ ← Back to Playlists                             │    │
│ └────────────────────────────────────────────────┘    │
│                                                        │
│ ┌────────────────────────────────────────────────┐    │
│ │ Tech News Playlist                 [Edit] [Delete]│ │
│ │ Best episodes about technology                  │    │
│ │ 5 episodes • 75 minutes • Private               │    │
│ │                            [+ Add Episode]      │    │
│ └────────────────────────────────────────────────┘    │
│                                                        │
│ Episodes                                               │
│ ┌────────────────────────────────────────────────┐    │
│ │ 1. ≡ AI Advances in 2025        [Play] [Remove]│    │
│ │     Tech Today • 15 min                         │    │
│ └────────────────────────────────────────────────┘    │
│ ┌────────────────────────────────────────────────┐    │
│ │ 2. ≡ Quantum Computing Basics   [Play] [Remove]│    │
│ │     Science Explained • 20 min                  │    │
│ └────────────────────────────────────────────────┘    │
│ ┌────────────────────────────────────────────────┐    │
│ │ 3. ≡ Web3 Explained             [Play] [Remove]│    │
│ │     Tech Decoded • 18 min                       │    │
│ └────────────────────────────────────────────────┘    │
└────────────────────────────────────────────────────────┘
```

**Features**:
- Playlist metadata (title, description, episode count, duration, visibility)
- "Edit" button (opens PlaylistForm modal)
- "Delete" button (opens DeletePlaylistDialog)
- "Add Episode" button (opens AddEpisodeModal)
- Draggable episode list (drag handle: ≡)
- "Play" button on each episode (integrates with existing player)
- "Remove" button on each episode (optimistic UI update)
- Empty state if no episodes

**Data Fetching**:
```typescript
const { data: playlist, isLoading, error } = usePlaylist(playlistId);
```

**Drag and Drop**:
- Uses `@dnd-kit/sortable` for episode reordering
- Optimistic update: Reorder UI immediately
- API call on drop: Update positions in backend
- Rollback on error: Revert to original order

**Error Handling**:
- Playlist not found: Show 404 page
- Forbidden (private playlist, not owner): Show 403 page
- Network error: Show error toast

---

### 4.3 Create/Edit Playlist Page

**Route**: `/playlists/create` (create) or `/playlists/[id]/edit` (edit)

**Purpose**: Form to create or edit playlist metadata.

**Layout**:
```
┌────────────────────────────────────────────────────────┐
│ Header                                                 │
│ ┌────────────────────────────────────────────────┐    │
│ │ Create Playlist                                 │    │
│ └────────────────────────────────────────────────┘    │
│                                                        │
│ ┌────────────────────────────────────────────────┐    │
│ │ Title *                                         │    │
│ │ ┌──────────────────────────────────────────┐   │    │
│ │ │ My Tech News Playlist                    │   │    │
│ │ └──────────────────────────────────────────┘   │    │
│ │                                                 │    │
│ │ Description (optional)                          │    │
│ │ ┌──────────────────────────────────────────┐   │    │
│ │ │ Best episodes about technology           │   │    │
│ │ │                                          │   │    │
│ │ └──────────────────────────────────────────┘   │    │
│ │                                                 │    │
│ │ ☐ Make this playlist public                     │    │
│ │   (Anyone can view public playlists)            │    │
│ │                                                 │    │
│ │ [Cancel]              [Create Playlist]         │    │
│ └────────────────────────────────────────────────┘    │
└────────────────────────────────────────────────────────┘
```

**Features**:
- Form fields: title (required, max 200 chars), description (optional, max 5000 chars), is_public (checkbox)
- Client-side validation with react-hook-form + zod
- Real-time validation feedback (red border, error message)
- "Create Playlist" button (disabled if form invalid)
- "Cancel" button (navigates back)
- Success: Redirect to /playlists/[id] (new playlist)
- Error: Show error message above form

**Form Validation**:
```typescript
const schema = z.object({
  title: z.string().min(1, "Title is required").max(200, "Title too long"),
  description: z.string().max(5000, "Description too long").optional(),
  is_public: z.boolean()
});
```

**Data Submission**:
```typescript
const { mutate: createPlaylist, isLoading } = useCreatePlaylist();

const onSubmit = (data) => {
  createPlaylist(data, {
    onSuccess: (playlist) => router.push(`/playlists/${playlist.playlist_id}`),
    onError: (error) => showErrorToast(error.message)
  });
};
```

---

## 5. UI Components

### 5.1 PlaylistCard Component

**File**: `components/playlists/PlaylistCard.tsx`

**Props**:
```typescript
interface PlaylistCardProps {
  playlist: {
    playlist_id: number;
    title: string;
    description?: string;
    episode_count: number;
    total_duration_minutes: number;
    is_public: boolean;
  };
  onDelete?: (playlistId: number) => void;
}
```

**Appearance**:
```
┌──────────────────────┐
│ Cover Image          │
│ (or placeholder)     │
│                      │
│ Tech News            │
│ Best episodes about..│
│                      │
│ 5 episodes • 75 min  │
│ 🔒 Private           │
└──────────────────────┘
```

**Features**:
- Cover image (placeholder if none)
- Title (truncate if > 50 chars)
- Description (truncate if > 100 chars)
- Episode count and total duration
- Visibility badge (🔒 Private or 🌐 Public)
- Hover effect (shadow, scale)
- Click to navigate to /playlists/[id]
- Optional delete button (kebab menu)

**Accessibility**:
- Keyboard navigable (tab, enter)
- ARIA labels for screen readers
- Focus visible

---

### 5.2 EpisodeList Component

**File**: `components/playlists/EpisodeList.tsx`

**Props**:
```typescript
interface EpisodeListProps {
  episodes: Array<{
    playlist_episode_id: number;
    episode_id: number;
    position: number;
    episode: {
      title: string;
      podcast_title: string;
      duration_minutes: number;
    };
  }>;
  onReorder: (episodes: typeof episodes) => void;
  onRemove: (episodeId: number) => void;
  onPlay: (episodeId: number) => void;
}
```

**Features**:
- Sortable list with @dnd-kit
- Drag handle on each item (≡ icon)
- Play button (integrates with existing player)
- Remove button (confirmation optional)
- Optimistic reordering (instant UI update)
- Empty state if no episodes

**Drag and Drop Implementation**:
```typescript
import { DndContext, closestCenter } from '@dnd-kit/core';
import { SortableContext, verticalListSortingStrategy } from '@dnd-kit/sortable';

function EpisodeList({ episodes, onReorder }) {
  const handleDragEnd = (event) => {
    const { active, over } = event;
    if (active.id !== over.id) {
      const oldIndex = episodes.findIndex(e => e.playlist_episode_id === active.id);
      const newIndex = episodes.findIndex(e => e.playlist_episode_id === over.id);
      
      const reordered = arrayMove(episodes, oldIndex, newIndex);
      onReorder(reordered); // Optimistic update + API call
    }
  };

  return (
    <DndContext onDragEnd={handleDragEnd} collisionDetection={closestCenter}>
      <SortableContext items={episodes.map(e => e.playlist_episode_id)} strategy={verticalListSortingStrategy}>
        {episodes.map((episode, index) => (
          <EpisodeItem key={episode.playlist_episode_id} episode={episode} position={index + 1} />
        ))}
      </SortableContext>
    </DndContext>
  );
}
```

---

### 5.3 AddEpisodeModal Component

**File**: `components/playlists/AddEpisodeModal.tsx`

**Props**:
```typescript
interface AddEpisodeModalProps {
  isOpen: boolean;
  onClose: () => void;
  playlistId: number;
  onAdd: (episodeId: number) => void;
}
```

**Appearance**:
```
┌─────────────────────────────────────┐
│ Add Episode to Playlist         [X] │
├─────────────────────────────────────┤
│ Search episodes...                  │
│ ┌─────────────────────────────────┐ │
│ │ AI Advances                     │ │
│ └─────────────────────────────────┘ │
│                                     │
│ Recent Episodes                     │
│ ┌─────────────────────────────────┐ │
│ │ AI Advances in 2025    [Add]    │ │
│ │ Tech Today • 15 min             │ │
│ └─────────────────────────────────┘ │
│ ┌─────────────────────────────────┐ │
│ │ Quantum Computing      [Add]    │ │
│ │ Science Explained • 20 min      │ │
│ └─────────────────────────────────┘ │
│                                     │
│ [Cancel]                            │
└─────────────────────────────────────┘
```

**Features**:
- Search input (filters episodes by title)
- List of available episodes (not already in playlist)
- "Add" button for each episode
- Optimistic UI (disable button immediately on click)
- Success: Close modal, update episode list
- Error: Show error message in modal

**Data Fetching**:
```typescript
const { data: availableEpisodes } = useAvailableEpisodes(playlistId, searchQuery);
```

---

### 5.4 DeletePlaylistDialog Component

**File**: `components/playlists/DeletePlaylistDialog.tsx`

**Props**:
```typescript
interface DeletePlaylistDialogProps {
  isOpen: boolean;
  onClose: () => void;
  playlistTitle: string;
  onConfirm: () => void;
}
```

**Appearance**:
```
┌────────────────────────────────────┐
│ Delete Playlist?                   │
├────────────────────────────────────┤
│ Are you sure you want to delete    │
│ "Tech News Playlist"?              │
│                                    │
│ This action cannot be undone.      │
│                                    │
│ [Cancel]         [Delete]          │
└────────────────────────────────────┘
```

**Features**:
- Confirmation message with playlist title
- "Cancel" button (closes dialog, no action)
- "Delete" button (red, calls onConfirm)
- Success: Close dialog, redirect to /playlists
- Error: Show error toast

---

## 6. State Management

### 6.1 Client State

**Approach**: React Query (TanStack Query) for server state, React hooks for local UI state

**Why React Query**:
- Automatic caching
- Automatic refetching
- Optimistic updates
- Error handling
- Loading states

### 6.2 API Client Hooks

**File**: `lib/hooks/usePlaylists.ts`

```typescript
import { useQuery } from '@tanstack/react-query';
import { playlistsApi } from '@/lib/api/playlists';

export function usePlaylists({ skip = 0, limit = 20 }) {
  return useQuery({
    queryKey: ['playlists', skip, limit],
    queryFn: () => playlistsApi.listPlaylists({ skip, limit }),
    staleTime: 1000 * 60 * 5, // 5 minutes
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

**File**: `lib/hooks/usePlaylistMutations.ts`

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

export function useUpdatePlaylist() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ playlistId, data }) => playlistsApi.updatePlaylist(playlistId, data),
    onSuccess: (_, { playlistId }) => {
      queryClient.invalidateQueries({ queryKey: ['playlists', playlistId] });
      queryClient.invalidateQueries({ queryKey: ['playlists'] });
    },
  });
}

export function useDeletePlaylist() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: playlistsApi.deletePlaylist,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['playlists'] });
    },
  });
}

export function useAddEpisode() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ playlistId, episodeId }) => playlistsApi.addEpisode(playlistId, episodeId),
    onMutate: async ({ playlistId, episodeId }) => {
      // Optimistic update
      await queryClient.cancelQueries({ queryKey: ['playlists', playlistId] });
      const previousPlaylist = queryClient.getQueryData(['playlists', playlistId]);
      // Add episode to cache optimistically
      return { previousPlaylist };
    },
    onError: (err, variables, context) => {
      // Rollback on error
      queryClient.setQueryData(['playlists', variables.playlistId], context.previousPlaylist);
    },
    onSettled: (_, __, { playlistId }) => {
      queryClient.invalidateQueries({ queryKey: ['playlists', playlistId] });
    },
  });
}

export function useRemoveEpisode() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ playlistId, episodeId }) => playlistsApi.removeEpisode(playlistId, episodeId),
    onMutate: async ({ playlistId, episodeId }) => {
      // Optimistic update
      await queryClient.cancelQueries({ queryKey: ['playlists', playlistId] });
      const previousPlaylist = queryClient.getQueryData(['playlists', playlistId]);
      // Remove episode from cache optimistically
      return { previousPlaylist };
    },
    onError: (err, variables, context) => {
      // Rollback on error
      queryClient.setQueryData(['playlists', variables.playlistId], context.previousPlaylist);
    },
    onSettled: (_, __, { playlistId }) => {
      queryClient.invalidateQueries({ queryKey: ['playlists', playlistId] });
    },
  });
}
```

---

## 7. API Integration

### 7.1 API Client

**File**: `lib/api/playlists.ts`

```typescript
import axios from 'axios';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000';

const apiClient = axios.create({
  baseURL: `${API_BASE_URL}/api/v1`,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add JWT token to requests
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('auth_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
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

### 7.2 Error Handling

**Approach**: Centralized error handling with axios interceptor

```typescript
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response) {
      // Server responded with error
      if (error.response.status === 401) {
        // Redirect to login
        window.location.href = '/login';
      } else if (error.response.status === 403) {
        // Show "Not authorized" message
        throw new Error('You are not authorized to perform this action');
      } else if (error.response.status === 404) {
        // Show "Not found" message
        throw new Error('Playlist not found');
      } else if (error.response.status === 409) {
        // Conflict (duplicate episode)
        throw new Error('Episode is already in this playlist');
      } else {
        // Generic error
        throw new Error(error.response.data.detail || 'An error occurred');
      }
    } else {
      // Network error
      throw new Error('Network error. Please check your connection.');
    }
  }
);
```

---

## 8. User Flows

### 8.1 Create Playlist Flow

```
User starts: /playlists page
  ↓
Click "Create Playlist" button
  ↓
Navigate to: /playlists/create
  ↓
Fill form: title, description, visibility
  ↓
Click "Create Playlist"
  ↓
[Client-side validation]
  ↓ (valid)
API call: POST /api/v1/playlists
  ↓ (success)
Navigate to: /playlists/[id] (new playlist)
  ↓
Show success toast: "Playlist created!"
```

**Error Paths**:
- Form validation fails → Show error messages inline
- API call fails (network) → Show error toast, stay on form
- API call fails (401) → Redirect to login

---

### 8.2 Add Episode to Playlist Flow

```
User starts: /playlists/[id] page
  ↓
Click "Add Episode" button
  ↓
Open AddEpisodeModal
  ↓
[Optional: Search episodes]
  ↓
Click "Add" button for an episode
  ↓
[Optimistic update: Add episode to list immediately]
  ↓
API call: POST /api/v1/playlists/[id]/episodes
  ↓ (success)
Close modal
  ↓
Show success toast: "Episode added!"
  ↓
[React Query refetches playlist data]
```

**Error Paths**:
- Episode already in playlist (409) → Show error message in modal
- Network error → Rollback optimistic update, show error toast

---

### 8.3 Reorder Episodes Flow

```
User starts: /playlists/[id] page with 3+ episodes
  ↓
Click and drag episode by handle (≡)
  ↓
[Optimistic update: Reorder episodes immediately]
  ↓
Drop episode in new position
  ↓
Calculate new position numbers
  ↓
API call: Multiple PATCH requests to update positions
  ↓ (success)
Show success toast: "Episodes reordered!"
  ↓
[React Query refetches playlist data]
```

**Error Paths**:
- API call fails → Rollback optimistic update, show error toast

**Note**: Backend currently doesn't have a "reorder" endpoint. This will require multiple API calls (remove + re-add at new position) or a future enhancement to add a bulk update endpoint.

---

## 9. Accessibility

### 9.1 Keyboard Navigation

**Requirements**:
- Tab order follows visual layout
- All interactive elements keyboard accessible
- Enter/Space activate buttons
- Escape closes modals
- Arrow keys navigate lists (nice to have)

**Implementation**:
```typescript
// Example: Close modal on Escape
useEffect(() => {
  const handleEscape = (e: KeyboardEvent) => {
    if (e.key === 'Escape') onClose();
  };
  if (isOpen) {
    document.addEventListener('keydown', handleEscape);
    return () => document.removeEventListener('keydown', handleEscape);
  }
}, [isOpen, onClose]);
```

### 9.2 Screen Reader Support

**Requirements**:
- ARIA labels on all interactive elements
- ARIA live regions for dynamic content (toasts, optimistic updates)
- Semantic HTML (nav, main, article, button)
- Alt text for images

**Implementation**:
```tsx
<button
  aria-label="Delete playlist"
  onClick={onDelete}
>
  <TrashIcon />
</button>

<div role="alert" aria-live="polite">
  {successMessage}
</div>
```

### 9.3 Focus Management

**Requirements**:
- Focus visible on all focusable elements
- Focus trapped in modals (Tab cycles within modal)
- Focus returns to trigger element when modal closes

**Implementation**:
```typescript
import { Dialog } from '@headlessui/react';

function AddEpisodeModal({ isOpen, onClose, initialFocusRef }) {
  return (
    <Dialog open={isOpen} onClose={onClose} initialFocus={initialFocusRef}>
      {/* Modal content */}
    </Dialog>
  );
}
```

---

## 10. Performance Requirements

### 10.1 Response Time Targets

| Interaction | Target | Rationale |
|-------------|--------|-----------|
| Page load (/playlists) | < 1s | Initial data fetch + render |
| Page load (/playlists/[id]) | < 1.5s | Larger dataset (episodes) |
| Create playlist | < 500ms | Single API call |
| Add episode | < 300ms | Optimistic update + API |
| Remove episode | < 300ms | Optimistic update + API |
| Reorder episodes | < 500ms | Multiple updates |

### 10.2 Optimization Strategies

**Code Splitting**:
- Lazy load AddEpisodeModal (only when opened)
- Lazy load DeletePlaylistDialog (only when opened)

**Caching**:
- React Query automatic caching (5 minute stale time)
- Cache playlists list and details separately

**Optimistic Updates**:
- Add episode: Show in list immediately, confirm with API
- Remove episode: Remove from list immediately, confirm with API
- Reorder: Reorder list immediately, sync with API

**Image Optimization**:
- Use Next.js Image component for cover images
- Lazy load images (only load when scrolled into view)
- Use placeholders (blur or skeleton)

---

## 11. Test Requirements

### 11.1 Test Coverage Target

**Minimum**: 90% code coverage for:
- `components/playlists/*.tsx` (all components)
- `lib/api/playlists.ts` (API client)
- `lib/hooks/*.ts` (custom hooks)

### 11.2 Component Tests

**Testing Library**: React Testing Library + Jest

**PlaylistCard Tests** (`tests/components/PlaylistCard.test.tsx`):
Minimum 5 tests:
1. `test_renders_playlist_card_with_data` - Renders title, episode count, duration
2. `test_renders_private_badge` - Shows 🔒 Private badge
3. `test_renders_public_badge` - Shows 🌐 Public badge
4. `test_navigates_on_click` - Clicks card, navigates to /playlists/[id]
5. `test_calls_onDelete_when_delete_clicked` - Clicks delete, calls callback

**EpisodeList Tests** (`tests/components/EpisodeList.test.tsx`):
Minimum 6 tests:
1. `test_renders_episode_list` - Renders all episodes
2. `test_drag_and_drop_reorders` - Drags episode, calls onReorder
3. `test_play_button_calls_onPlay` - Clicks play, calls callback
4. `test_remove_button_calls_onRemove` - Clicks remove, calls callback
5. `test_renders_empty_state` - No episodes, shows empty message
6. `test_keyboard_navigation` - Tab through list, Enter activates buttons

**PlaylistForm Tests** (`tests/components/PlaylistForm.test.tsx`):
Minimum 8 tests:
1. `test_renders_form_fields` - Renders title, description, is_public inputs
2. `test_validates_title_required` - Empty title, shows error
3. `test_validates_title_max_length` - Title > 200 chars, shows error
4. `test_validates_description_max_length` - Description > 5000 chars, shows error
5. `test_submits_valid_form` - Valid data, calls onSubmit
6. `test_disables_submit_while_submitting` - Clicking submit disables button
7. `test_shows_api_error` - API returns error, displays error message
8. `test_cancels_form` - Clicks cancel, calls onCancel

**AddEpisodeModal Tests** (`tests/components/AddEpisodeModal.test.tsx`):
Minimum 6 tests:
1. `test_renders_modal_when_open` - isOpen=true, modal visible
2. `test_does_not_render_when_closed` - isOpen=false, modal hidden
3. `test_searches_episodes` - Types in search, filters results
4. `test_adds_episode` - Clicks add, calls onAdd
5. `test_closes_modal_on_escape` - Presses Escape, calls onClose
6. `test_closes_modal_on_cancel` - Clicks cancel, calls onClose

### 11.3 Integration Tests

**Page Tests** (`tests/pages/playlists.test.tsx`):
Minimum 10 tests:
1. `test_renders_playlists_list_page` - Renders page with playlists
2. `test_navigates_to_create_page` - Clicks "Create Playlist", navigates
3. `test_navigates_to_playlist_details` - Clicks playlist card, navigates
4. `test_shows_loading_state` - While fetching, shows spinner
5. `test_shows_error_state` - API error, shows error message
6. `test_shows_empty_state` - No playlists, shows empty message
7. `test_loads_more_playlists` - Clicks "Load More", fetches next page
8. `test_renders_playlist_details_page` - Renders page with episodes
9. `test_adds_episode_to_playlist` - Clicks "Add Episode", modal opens, adds episode
10. `test_removes_episode_from_playlist` - Clicks "Remove", episode removed

### 11.4 API Client Tests

**Tests** (`tests/lib/api/playlists.test.ts`):
Minimum 7 tests:
1. `test_listPlaylists_calls_correct_endpoint` - Calls GET /playlists
2. `test_getPlaylist_calls_correct_endpoint` - Calls GET /playlists/{id}
3. `test_createPlaylist_calls_correct_endpoint` - Calls POST /playlists
4. `test_updatePlaylist_calls_correct_endpoint` - Calls PATCH /playlists/{id}
5. `test_deletePlaylist_calls_correct_endpoint` - Calls DELETE /playlists/{id}
6. `test_addEpisode_calls_correct_endpoint` - Calls POST /playlists/{id}/episodes
7. `test_removeEpisode_calls_correct_endpoint` - Calls DELETE /playlists/{id}/episodes/{eid}

**Mocking**: Use MSW (Mock Service Worker) for API mocking

---

## 12. Implementation Workflow

### 12.1 TDD Workflow (RED-GREEN-REFACTOR)

**Phase 1: API Client** (TDD)
1. RED: Write API client tests (mock responses)
2. GREEN: Implement API client functions
3. REFACTOR: Extract common logic, add error handling

**Phase 2: Custom Hooks** (TDD)
1. RED: Write hook tests (mock API client)
2. GREEN: Implement hooks with React Query
3. REFACTOR: Add optimistic updates, error handling

**Phase 3: Components** (TDD)
1. RED: Write component tests (mock hooks)
2. GREEN: Implement components
3. REFACTOR: Extract sub-components, improve styling

**Phase 4: Pages** (TDD)
1. RED: Write page tests (mock hooks)
2. GREEN: Implement pages
3. REFACTOR: Optimize data fetching, add loading states

**Phase 5: Integration** (E2E)
1. RED: Write E2E tests (Playwright)
2. GREEN: Ensure all flows work end-to-end
3. REFACTOR: Fix bugs, optimize performance

### 12.2 File Creation Order

1. `lib/types/playlist.ts` - TypeScript types
2. `lib/api/playlists.ts` - API client
3. `tests/lib/api/playlists.test.ts` - API client tests
4. `lib/hooks/usePlaylists.ts` - Custom hooks
5. `tests/lib/hooks/usePlaylists.test.ts` - Hook tests
6. `components/playlists/PlaylistCard.tsx` - PlaylistCard component
7. `tests/components/PlaylistCard.test.tsx` - PlaylistCard tests
8. `components/playlists/PlaylistGrid.tsx` - PlaylistGrid component
9. `components/playlists/EpisodeItem.tsx` - EpisodeItem component
10. `components/playlists/EpisodeList.tsx` - EpisodeList component
11. `tests/components/EpisodeList.test.tsx` - EpisodeList tests
12. `components/playlists/PlaylistForm.tsx` - PlaylistForm component
13. `tests/components/PlaylistForm.test.tsx` - PlaylistForm tests
14. `components/playlists/AddEpisodeModal.tsx` - AddEpisodeModal component
15. `tests/components/AddEpisodeModal.test.tsx` - AddEpisodeModal tests
16. `components/playlists/DeletePlaylistDialog.tsx` - DeletePlaylistDialog component
17. `app/playlists/page.tsx` - Playlists list page
18. `app/playlists/[id]/page.tsx` - Playlist details page
19. `app/playlists/create/page.tsx` - Create playlist page
20. `tests/pages/playlists.test.tsx` - Page tests

### 12.3 Estimated Effort

- API Client: 2 hours (200 lines + 7 tests)
- Custom Hooks: 3 hours (250 lines + hook tests)
- Components: 8 hours (600 lines + 25 tests)
- Pages: 4 hours (300 lines + 10 tests)
- Integration & E2E: 3 hours
- Documentation: 1 hour
- **Total**: ~21 hours

---

## 13. Rollback Plan

### 13.1 Rollback Procedure

If Part 3 needs to be rolled back:

1. **Remove page routes**:
   ```bash
   rm -rf frontend/app/playlists
   ```

2. **Delete components**:
   ```bash
   rm -rf frontend/components/playlists
   ```

3. **Delete API client**:
   ```bash
   rm frontend/lib/api/playlists.ts
   rm frontend/lib/hooks/usePlaylists.ts
   rm frontend/lib/hooks/usePlaylistMutations.ts
   rm frontend/lib/types/playlist.ts
   ```

4. **Delete tests**:
   ```bash
   rm -rf frontend/tests/components/playlists
   rm -rf frontend/tests/lib/api/playlists.test.ts
   rm -rf frontend/tests/pages/playlists.test.tsx
   ```

5. **Remove navigation links** (if added to header/sidebar)

**Note**: Part 1 (database) and Part 2 (backend API) remain intact. Part 3 rollback does not affect backend.

### 13.2 Rollback Safety

- **Safe**: Frontend routes removed, no backend changes
- **No data loss**: Database and API unchanged
- **No downtime**: Backend remains functional

---

## 14. Acceptance Criteria

### 14.1 Functional Criteria

- [ ] Users can view their playlists in a responsive grid
- [ ] Users can create new playlists with title, description, visibility
- [ ] Users can view playlist details with episode list
- [ ] Users can add episodes to playlists (no duplicates allowed)
- [ ] Users can remove episodes from playlists
- [ ] Users can reorder episodes by drag and drop
- [ ] Users can edit playlist title, description, visibility
- [ ] Users can delete playlists with confirmation
- [ ] Public playlists are viewable by anyone (future: discovery page)
- [ ] Private playlists are only accessible by owner
- [ ] Optimistic UI updates for add/remove/reorder
- [ ] Error messages shown for failed operations
- [ ] Success toasts shown for successful operations

### 14.2 Technical Criteria

- [ ] 3 Next.js pages implemented
- [ ] 8+ React components implemented
- [ ] API client with 7 functions implemented
- [ ] Custom hooks with React Query implemented
- [ ] Form validation with react-hook-form + zod
- [ ] Drag and drop with @dnd-kit
- [ ] 90%+ test coverage for components, hooks, API client
- [ ] 42+ tests total (5+6+8+6+10+7 = 42)
- [ ] All tests passing
- [ ] Linting passes (ESLint)
- [ ] Type checking passes (TypeScript)
- [ ] Accessibility requirements met (WCAG 2.1 AA)

### 14.3 Quality Criteria

- [ ] No TODOs or placeholders in code
- [ ] Responsive design (mobile, tablet, desktop)
- [ ] Loading states for async operations
- [ ] Error boundaries for unexpected errors
- [ ] SEO meta tags for pages
- [ ] Performance targets met (<1.5s page load)
- [ ] Implementation report complete

---

## 15. Definition of Done

F050-Part3 is considered **DONE** when:

### 15.1 Code Complete

✅ All 3 pages implemented
✅ All 8+ components implemented
✅ API client implemented
✅ Custom hooks implemented
✅ No TODOs, no placeholders, no commented-out code

### 15.2 Tests Complete

✅ 42+ tests written and passing
✅ 90%+ test coverage achieved
✅ All test categories covered (unit, integration)

### 15.3 Quality Gates Passed

✅ ESLint passes (no linting errors)
✅ TypeScript passes (no type errors)
✅ Accessibility audit passes (Lighthouse >= 90)
✅ All tests pass

### 15.4 Integration Complete

✅ Frontend connects to backend API
✅ All API endpoints working (tested manually)
✅ Optimistic updates working
✅ Error handling working

### 15.5 Documentation Complete

✅ Implementation report created
✅ Storybook stories created (nice to have)

### 15.6 Review Approved

✅ Code review passed (7-stage review process)
✅ All critical issues resolved
✅ Reviewer gave PASS verdict

---

**End of Design Document**
