# AI Agent Prompt: Update Frontend for Episodes API Contract Enforcement

**Contract**: `api-contracts/v1/episodes-api.yaml`
**Generated Types**: `frontend/src/types/api/episodes.generated.ts` (created by type-gen script)
**Reference**: `docs/reports/contract-extraction/episodes-frontend-mismatches.md`
**Backend Updates**: `docs/prompts/contract-enforcement/backend/episodes-backend-update.md`

---

## ⚠️ PREREQUISITES - READ THIS FIRST

**CRITICAL**: Before starting this task:

1. ✅ **Backend Changes MUST Be Deployed First**
   - All Pydantic models updated with `Field(alias="camelCase")`
   - All response schemas have `serialization_alias="camelCase"`
   - Backend accepts BOTH snake_case AND camelCase during transition
   - See: `docs/prompts/contract-enforcement/backend/episodes-backend-update.md`

2. ✅ **TypeScript Types Generated**
   - Run type-gen script: `bash docs/prompts/contract-enforcement/commands/episodes-type-gen.sh`
   - Verify: `frontend/src/types/api/episodes.generated.ts` exists
   - 27 TypeScript interfaces generated from contract

3. ✅ **Backward Compatibility Strategy**
   - Backend supports BOTH naming conventions during migration
   - Frontend can switch to camelCase immediately after backend deployment
   - No runtime errors during transition period

**If any prerequisite is NOT met, STOP and complete prerequisites first.**

---

## Executive Summary

**Objective**: Update frontend Episodes TypeScript types and components to use camelCase field names matching the OpenAPI contract.

**Scope**:
- **29 files to update** across frontend codebase
- **110+ field name changes** from snake_case to camelCase
- **Largest API** in PodForger with 27 schemas
- **Critical functionality** - episode generation, status tracking, playback

**Impact**:
- 🔴 **CRITICAL**: Episode generation flow (dashboard, podcast detail)
- 🔴 **CRITICAL**: Episode status polling and progress tracking
- 🟠 **HIGH**: Admin episode management (React-Admin)
- 🟠 **HIGH**: Episode list and detail views
- 🟡 **MEDIUM**: E2E tests (Playwright specs)

**Estimated Effort**: 2-3 hours
**Testing Required**: Full E2E test suite + manual testing

---

## Critical Field Name Changes Reference

### Episode Core Fields (Most Common - 15 fields)

```typescript
// 🔴 CRITICAL - Used in 15+ files
episode_id → episodeId
podcast_id → podcastId
episode_number → episodeNumber

// 🔴 CRITICAL - Date/time fields (10+ files)
created_date → createdDate
updated_date → updatedDate
completed_date → completedDate
published_date → publishedDate
target_date → targetDate

// 🔴 CRITICAL - Audio metadata (8+ files)
audio_file_path → audioFilePath
audio_file_size → audioFileSize
audio_duration_seconds → audioDurationSeconds
duration_seconds → durationSeconds
duration_minutes → durationMinutes

// 🔴 CRITICAL - Status tracking (12+ files)
current_stage → currentStage
error_message → errorMessage
```

### Episode Segment Fields (8 fields)

```typescript
// 🟠 HIGH - Used in 6+ files
segment_id → segmentId
segment_type → segmentType
segment_order → segmentOrder
script_text → scriptText
participating_casters → participatingCasters
llm_config_id → llmConfigId
llm_cost → llmCost
```

### Episode List/Statistics Fields (10 fields)

```typescript
// 🟠 HIGH - List views (4+ files)
per_page → perPage
total_cost_usd → totalCostUsd
podcast_title → podcastTitle
podcast_cover_url → podcastCoverUrl
display_status → displayStatus
status_icon → statusIcon
status_color → statusColor

// 🟡 MEDIUM - Statistics (3+ files)
total_segments → totalSegments
completed_segments → completedSegments
progress_percent → progressPercent
total_duration_seconds → totalDurationSeconds
```

### Request Schema Fields (4 fields)

```typescript
// 🔴 CRITICAL - Generation requests (3+ files)
podcast_id → podcastId
regenerate_topics → regenerateTopics
regenerate_scripts → regenerateScripts
regenerate_audio → regenerateAudio
```

### Admin API Fields (8 fields)

```typescript
// 🟡 MEDIUM - Admin panel only
episode_number → episodeNumber
file_size_bytes → fileSizeBytes
script_content → scriptContent
new_state → newState
episode_ids → episodeIds
previous_state → previousState
transition_reason → transitionReason
affected_count → affectedCount
```

### Legacy API Fields (6 fields)

```typescript
// 🟢 LOW - Legacy endpoints (if used)
script_generated_at → scriptGeneratedAt
audio_generated_at → audioGeneratedAt
```

---

## Files to Update (29 files)

### Phase 1: Core Types (1 file) - HIGHEST PRIORITY

**File 1: `frontend/lib/types/episode.ts` (209 lines)**
- **Impact**: 🔴 CRITICAL - Imported by 20+ files
- **Changes**: Replace ALL manual types with generated types
- **Estimated Time**: 20 minutes

### Phase 2: API Hooks (1 file) - CRITICAL

**File 2: `frontend/lib/hooks/useEpisodes.ts` (~150 lines)**
- **Impact**: 🔴 CRITICAL - All episode data fetching
- **Changes**: Update type imports, fix field references
- **Estimated Time**: 15 minutes

### Phase 3: Dashboard Components (5 files) - HIGH PRIORITY

**File 3: `frontend/components/dashboard/RecentEpisodesSection.tsx`**
- **Changes**: Field names in episode rendering
- **Impact**: 🔴 CRITICAL - User-facing dashboard

**File 4: `frontend/components/dashboard/EpisodeRow.tsx`**
- **Changes**: Episode list item field references
- **Impact**: 🔴 CRITICAL - Dashboard episode display

**File 5: `frontend/components/dashboard/NoEpisodesEmptyState.tsx`**
- **Changes**: Type imports only
- **Impact**: 🟡 MEDIUM - Empty state component

**File 6: `frontend/components/dashboard/NoScheduledEpisodeEmptyState.tsx`**
- **Changes**: Type imports only
- **Impact**: 🟡 MEDIUM - Empty state component

**File 7: `frontend/lib/hooks/useDashboardData.ts`**
- **Changes**: RecentEpisode type definition, field mappings
- **Impact**: 🔴 CRITICAL - Dashboard data aggregation

### Phase 4: Episode Components (13 files) - HIGH PRIORITY

**File 8: `frontend/components/episodes/EpisodeCard.tsx`**
- **Changes**: EpisodeListItem field references
- **Impact**: 🟠 HIGH - Episode grid/list display

**File 9: `frontend/components/episodes/EpisodeDetailHeader.tsx`**
- **Changes**: EpisodeDetail field references
- **Impact**: 🟠 HIGH - Episode detail view header

**File 10: `frontend/components/episodes/EpisodeDetailDrawer.tsx`**
- **Changes**: EpisodeDetail field references, segment rendering
- **Impact**: 🟠 HIGH - Episode detail drawer

**File 11: `frontend/components/episodes/EpisodeAudioPlayer.tsx`**
- **Changes**: audio_url → audioFilePath
- **Impact**: 🟠 HIGH - Audio playback component

**File 12: `frontend/components/episodes/EpisodeStatusBadge.tsx`**
- **Changes**: Type import from generated types
- **Impact**: 🟡 MEDIUM - Status badge component

**File 13: `frontend/components/episodes/EpisodeGenerationProgress.tsx`**
- **Changes**: current_stage → currentStage, progress tracking fields
- **Impact**: 🔴 CRITICAL - Progress bar component

**File 14: `frontend/components/episodes/EpisodeListHeader.tsx`**
- **Changes**: Filter field names
- **Impact**: 🟡 MEDIUM - List header

**File 15: `frontend/components/episodes/EpisodeListFilters.tsx`**
- **Changes**: Filter type updates
- **Impact**: 🟡 MEDIUM - Filter component

**File 16: `frontend/components/episodes/EpisodeTimeline.tsx`**
- **Changes**: Segment field references
- **Impact**: 🟠 HIGH - Segment timeline view

**File 17: `frontend/components/episodes/EpisodesEmptyState.tsx`**
- **Changes**: Type imports only
- **Impact**: 🟡 MEDIUM - Empty state component

**File 18: `frontend/components/episodes/EpisodeCreationDialog.tsx`**
- **Changes**: podcast_id → podcastId in request
- **Impact**: 🔴 CRITICAL - Episode creation form

**File 19: `frontend/components/podcasts/EpisodesList.tsx`**
- **Changes**: EpisodeListItem field references
- **Impact**: 🟠 HIGH - Podcast detail episode list

**File 20: `frontend/components/podcasts/EpisodeStatistics.tsx`**
- **Changes**: Statistics field references
- **Impact**: 🟡 MEDIUM - Stats display

### Phase 5: Admin Panel Components (4 files) - MEDIUM PRIORITY

**File 21: `frontend/src/admin/resources/episodes/EpisodeList.tsx`**
- **Changes**: AdminEpisodeListItem field references
- **Impact**: 🟠 HIGH - Admin episode list

**File 22: `frontend/src/admin/resources/episodes/EpisodeShow.tsx`**
- **Changes**: AdminEpisodeDetailResponse field references
- **Impact**: 🟠 HIGH - Admin episode detail

**File 23: `frontend/src/admin/resources/episodes/EpisodeEdit.tsx`**
- **Changes**: AdminEpisodeUpdateRequest field names
- **Impact**: 🟡 MEDIUM - Admin edit form

**File 24: `frontend/src/admin/resources/episodes/EpisodeCreate.tsx`**
- **Changes**: AdminEpisodeCreateRequest field names
- **Impact**: 🟡 MEDIUM - Admin create form

### Phase 6: Wizard Components (2 files) - MEDIUM PRIORITY

**File 25: `frontend/components/wizard/Step4EpisodeConfig.tsx`**
- **Changes**: Episode config field references
- **Impact**: 🟡 MEDIUM - Podcast wizard

**File 26: `frontend/components/podcasts/wizard/EpisodeConfigStep.tsx`**
- **Changes**: Episode config field references
- **Impact**: 🟡 MEDIUM - Podcast wizard (alternative)

### Phase 7: Mock Data (1 file) - LOW PRIORITY

**File 27: `frontend/lib/mock-data/episodes.ts`**
- **Changes**: Update all mock data to camelCase
- **Impact**: 🟢 LOW - Development/testing only

### Phase 8: E2E Tests (2 files) - TESTING

**File 28: `frontend/tests/e2e/specs/episodes-list.spec.ts`**
- **Changes**: Field assertions in tests
- **Impact**: 🟡 MEDIUM - E2E test coverage

**File 29: `frontend/tests/e2e/specs/episode-detail.spec.ts`**
- **Changes**: Field assertions in tests
- **Impact**: 🟡 MEDIUM - E2E test coverage

---

## Detailed Implementation Guide

### File 1: `frontend/lib/types/episode.ts` (CRITICAL)

**Current State**: 209 lines with manual type definitions using snake_case
**Target State**: Import and re-export generated types
**Why**: This file is imported by 20+ components. Updating it fixes cascade of issues.

**Complete File Replacement**:

```typescript
/**
 * Episode Management Types
 * TypeScript type definitions for episode management module
 *
 * ✅ UPDATED: Using generated types from OpenAPI contract
 * Contract: api-contracts/v1/episodes-api.yaml
 * Generated: frontend/src/types/api/episodes.generated.ts
 */

// ========================================
// Import Generated Types from Contract
// ========================================

import type { components } from '@/types/api/episodes.generated';

// Main API Types
export type EpisodeGenerationRequest = components['schemas']['EpisodeGenerationRequest'];
export type EpisodeGenerationResponse = components['schemas']['EpisodeGenerationResponse'];
export type EpisodeRegenerateRequest = components['schemas']['EpisodeRegenerateRequest'];

export type EpisodeListItem = components['schemas']['EpisodeListItem'];
export type EpisodeListResponse = components['schemas']['EpisodeListResponse'];
export type EpisodeDetailResponse = components['schemas']['EpisodeDetailResponse'];
export type EpisodeSegmentResponse = components['schemas']['EpisodeSegmentResponse'];
export type EpisodeArticleResponse = components['schemas']['EpisodeArticleResponse'];
export type EpisodeStatusResponse = components['schemas']['EpisodeStatusResponse'];
export type EpisodeRetryResponse = components['schemas']['EpisodeRetryResponse'];
export type EpisodeStatisticsResponse = components['schemas']['EpisodeStatisticsResponse'];

export type RecentEpisodeItem = components['schemas']['RecentEpisodeItem'];
export type RecentEpisodesResponse = components['schemas']['RecentEpisodesResponse'];
export type EpisodeFilteredListResponse = components['schemas']['EpisodeFilteredListResponse'];

// Admin API Types
export type AdminEpisodeCreateRequest = components['schemas']['AdminEpisodeCreateRequest'];
export type AdminEpisodeUpdateRequest = components['schemas']['AdminEpisodeUpdateRequest'];
export type StateTransitionRequest = components['schemas']['StateTransitionRequest'];
export type BulkStateUpdateRequest = components['schemas']['BulkStateUpdateRequest'];
export type BulkDeleteRequest = components['schemas']['BulkDeleteRequest'];

export type AdminEpisodeResponse = components['schemas']['AdminEpisodeResponse'];
export type AdminEpisodeListItem = components['schemas']['AdminEpisodeListItem'];
export type AdminEpisodeDetailResponse = components['schemas']['AdminEpisodeDetailResponse'];
export type StateTransitionResponse = components['schemas']['StateTransitionResponse'];
export type BulkOperationResponse = components['schemas']['BulkOperationResponse'];

// Legacy API Types
export type LegacyEpisodeGenerateRequest = components['schemas']['LegacyEpisodeGenerateRequest'];
export type LegacyEpisodeResponse = components['schemas']['LegacyEpisodeResponse'];

// Error Types
export type ErrorResponse = components['schemas']['ErrorResponse'];

// ========================================
// Type Aliases for Backward Compatibility
// ========================================

/**
 * @deprecated Use EpisodeListItem instead
 * Kept for backward compatibility during migration
 */
export type EpisodeListItemLegacy = EpisodeListItem;

/**
 * @deprecated Use EpisodeDetailResponse instead
 * Kept for backward compatibility during migration
 */
export type EpisodeDetail = EpisodeDetailResponse;

/**
 * @deprecated Use EpisodeSegmentResponse instead
 * Kept for backward compatibility during migration
 */
export type EpisodeSegment = EpisodeSegmentResponse;

// ========================================
// Episode Status and Segment Type Enums
// ========================================

/**
 * Episode Status Enum (11 states)
 * Matches contract enum values
 */
export type EpisodeStatus =
  | 'pending'
  | 'generating_content'
  | 'generating_topics'
  | 'writing_script'
  | 'generating_audio'
  | 'processing_audio'
  | 'concatenating_audio'
  | 'completed'
  | 'failed'
  | 'cancelled'
  | 'archived';

/**
 * Segment Type Enum (6 types)
 * Matches contract enum values
 */
export type SegmentType =
  | 'intro'
  | 'news'
  | 'main_transition'
  | 'topic'
  | 'quick_transition'
  | 'outro';

// ========================================
// Filter Types for List Views
// ========================================

/**
 * Episode filters for list views
 */
export interface EpisodeFilters {
  status?: EpisodeStatus | 'all';
  sortBy?: 'date_desc' | 'date_asc';
  podcastId?: number;
  dateFrom?: string; // YYYY-MM-DD
  dateTo?: string;   // YYYY-MM-DD
}

// ========================================
// Utility Functions
// ========================================

/**
 * Utility function to format episode status for display
 */
export function formatEpisodeStatus(status: EpisodeStatus): string {
  const statusMap: Record<EpisodeStatus, string> = {
    pending: 'Pending',
    generating_content: 'Fetching Content',
    generating_topics: 'Generating Topics',
    writing_script: 'Writing Script',
    generating_audio: 'Generating Audio',
    processing_audio: 'Processing Audio',
    concatenating_audio: 'Finalizing',
    completed: 'Completed',
    failed: 'Failed',
    cancelled: 'Cancelled',
    archived: 'Archived',
  };

  return statusMap[status] || status;
}

/**
 * Utility function to format duration in MM:SS format
 */
export function formatDuration(seconds: number | null | undefined): string {
  if (seconds === null || seconds === undefined) {
    return '--:--';
  }

  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = seconds % 60;
  return `${minutes}:${remainingSeconds.toString().padStart(2, '0')}`;
}

/**
 * Utility function to get episode status color
 */
export function getEpisodeStatusColor(status: EpisodeStatus): string {
  const colorMap: Record<EpisodeStatus, string> = {
    pending: 'gray',
    generating_content: 'blue',
    generating_topics: 'blue',
    writing_script: 'blue',
    generating_audio: 'blue',
    processing_audio: 'blue',
    concatenating_audio: 'blue',
    completed: 'green',
    failed: 'red',
    cancelled: 'orange',
    archived: 'gray',
  };

  return colorMap[status] || 'gray';
}

/**
 * Utility function to check if episode is in progress
 */
export function isEpisodeInProgress(status: EpisodeStatus): boolean {
  return [
    'pending',
    'generating_content',
    'generating_topics',
    'writing_script',
    'generating_audio',
    'processing_audio',
    'concatenating_audio',
  ].includes(status);
}

/**
 * Utility function to get segment type label
 */
export function formatSegmentType(type: SegmentType): string {
  const typeMap: Record<SegmentType, string> = {
    intro: 'Intro',
    news: 'News',
    main_transition: 'Transition',
    topic: 'Topic',
    quick_transition: 'Quick Transition',
    outro: 'Outro',
  };

  return typeMap[type] || type;
}

/**
 * Utility function to get segment type icon
 */
export function getSegmentTypeIcon(type: SegmentType): string {
  const iconMap: Record<SegmentType, string> = {
    intro: '🎙️',
    news: '📰',
    main_transition: '🔀',
    topic: '💡',
    quick_transition: '➡️',
    outro: '👋',
  };

  return iconMap[type] || '🎯';
}
```

**Critical Notes**:
- ✅ **All types now use camelCase** (episodeId, podcastId, etc.)
- ✅ **Deprecated aliases** for backward compatibility during transition
- ✅ **Status and SegmentType enums** updated with cancelled/archived states
- ✅ **Utility functions preserved** with null-safe handling
- ✅ **New filter types** matching contract query parameters

---

### File 2: `frontend/lib/hooks/useEpisodes.ts` (CRITICAL)

**Current Issues**:
- Line 72: `episode_id` → `episodeId`
- Line 72: `progress_percentage` → `progressPercent`
- Line 97: `podcast_id` → `podcastId`
- Lines 10-17: Import generated types instead of manual types

**Changes Required**:

**Lines 10-17 - Update Type Imports**:

```typescript
// ❌ OLD - Manual types with snake_case
import {
  EpisodeListItem,
  EpisodeDetail,
  EpisodeGenerateRequest,
  EpisodeGenerateResponse,
  EpisodeRetryResponse,
  EpisodeFilters,
} from '@/lib/types/episode';

// ✅ NEW - Generated types with camelCase
import {
  EpisodeListItem,
  EpisodeDetailResponse,
  EpisodeGenerationRequest,
  EpisodeGenerationResponse,
  EpisodeRetryResponse,
  EpisodeStatusResponse,
  EpisodeFilters,
} from '@/lib/types/episode';
```

**Lines 50-61 - Update useEpisode Return Type**:

```typescript
// ❌ OLD
export function useEpisode(episodeId: number | undefined) {
  return useQuery({
    queryKey: ['episodes', episodeId],
    queryFn: async () => {
      if (!episodeId) return null;

      return apiClient<EpisodeDetail>(EPISODE_ENDPOINTS.DETAIL(episodeId));
    },
    enabled: !!episodeId,
    staleTime: 1000 * 30,
  });
}

// ✅ NEW - Use EpisodeDetailResponse
export function useEpisode(episodeId: number | undefined) {
  return useQuery({
    queryKey: ['episodes', episodeId],
    queryFn: async () => {
      if (!episodeId) return null;

      return apiClient<EpisodeDetailResponse>(EPISODE_ENDPOINTS.DETAIL(episodeId));
    },
    enabled: !!episodeId,
    staleTime: 1000 * 30,
  });
}
```

**Lines 66-80 - Fix Episode Status Hook (CRITICAL)**:

```typescript
// ❌ OLD - snake_case fields
export function useEpisodeStatus(episodeId: number | undefined) {
  return useQuery({
    queryKey: ['episodes', episodeId, 'status'],
    queryFn: async () => {
      if (!episodeId) return null;

      return apiClient<{ episode_id: number; status: string; progress_percentage: number }>(
        EPISODE_ENDPOINTS.STATUS(episodeId)
      );
    },
    enabled: !!episodeId,
    refetchInterval: 5000, // Poll every 5 seconds
    staleTime: 0, // Always refetch for status
  });
}

// ✅ NEW - Use generated EpisodeStatusResponse type
export function useEpisodeStatus(episodeId: number | undefined) {
  return useQuery({
    queryKey: ['episodes', episodeId, 'status'],
    queryFn: async () => {
      if (!episodeId) return null;

      return apiClient<EpisodeStatusResponse>(EPISODE_ENDPOINTS.STATUS(episodeId));
    },
    enabled: !!episodeId,
    refetchInterval: 5000, // Poll every 5 seconds
    staleTime: 0, // Always refetch for status
  });
}
```

**Lines 85-115 - Fix Generate Episode Mutation (CRITICAL)**:

```typescript
// ❌ OLD - snake_case field in request and invalidation
export function useGenerateEpisode() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: EpisodeGenerateRequest) => {
      return apiClient<EpisodeGenerateResponse>(EPISODE_ENDPOINTS.GENERATE, {
        method: 'POST',
        body: JSON.stringify(data),
      });
    },
    onSuccess: (response, variables) => {
      // Invalidate episodes list for this podcast
      queryClient.invalidateQueries({ queryKey: ['episodes', variables.podcast_id] });

      toast.success('Episode generation started!', {
        description: 'The episode is being generated in the background.',
      });
    },
    onError: (error) => {
      toast.error('Failed to generate episode', {
        description: error instanceof Error ? error.message : 'Unknown error occurred',
      });
    },
  });
}

// ✅ NEW - Use camelCase podcastId
export function useGenerateEpisode() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: EpisodeGenerationRequest) => {
      return apiClient<EpisodeGenerationResponse>(EPISODE_ENDPOINTS.GENERATE, {
        method: 'POST',
        body: JSON.stringify(data), // ✅ Backend accepts camelCase after updates
      });
    },
    onSuccess: (response, variables) => {
      // ✅ Use camelCase field
      queryClient.invalidateQueries({ queryKey: ['episodes', variables.podcastId] });

      toast.success('Episode generation started!', {
        description: 'The episode is being generated in the background.',
      });
    },
    onError: (error) => {
      toast.error('Failed to generate episode', {
        description: error instanceof Error ? error.message : 'Unknown error occurred',
      });
    },
  });
}
```

---

### File 3: `frontend/components/dashboard/RecentEpisodesSection.tsx` (CRITICAL)

**Location**: Dashboard recent episodes widget
**Impact**: 🔴 CRITICAL - Primary user dashboard component

**Changes Required**:

**Update Type Import**:
```typescript
// ❌ OLD
import { EpisodeListItem } from '@/lib/types/episode';

// ✅ NEW
import { RecentEpisodeItem } from '@/lib/types/episode';
```

**Update Field References**:
```typescript
// ❌ OLD - snake_case
<div className="episode-card">
  <h3>{episode.title || `Episode ${episode.episode_number}`}</h3>
  <p className="podcast-title">{episode.podcast_title}</p>
  <Badge variant={getStatusVariant(episode.status)}>
    {episode.display_status}
  </Badge>
  <div className="episode-meta">
    <span>{formatDate(episode.created_date)}</span>
    {episode.duration_seconds && (
      <span>{formatDuration(episode.duration_seconds)}</span>
    )}
  </div>
  {episode.audio_url && (
    <Button onClick={() => playEpisode(episode.audio_url)}>
      Play
    </Button>
  )}
</div>

// ✅ NEW - camelCase
<div className="episode-card">
  <h3>{episode.title || `Episode ${episode.episodeNumber}`}</h3>
  <p className="podcast-title">{episode.podcastTitle}</p>
  <Badge variant={getStatusVariant(episode.status)}>
    {episode.displayStatus}
  </Badge>
  <div className="episode-meta">
    <span>{formatDate(episode.createdDate)}</span>
    {episode.audioDurationSeconds && (
      <span>{formatDuration(episode.audioDurationSeconds)}</span>
    )}
  </div>
  {episode.audioFilePath && (
    <Button onClick={() => playEpisode(episode.audioFilePath)}>
      Play
    </Button>
  )}
</div>
```

---

### File 7: `frontend/lib/hooks/useDashboardData.ts` (CRITICAL)

**Current Issue**: Manual RecentEpisode type definition with snake_case
**Impact**: 🔴 CRITICAL - Dashboard data aggregation

**Lines 4-22 - Remove Manual Type, Use Generated Type**:

```typescript
// ❌ OLD - Manual type definition
export interface RecentEpisode {
  episode_id: number;
  podcast_id: number;
  podcast_title: string;
  podcast_cover_url: string | null;
  episode_number: number;
  title: string;
  description: string;
  status: string;
  display_status: string;
  status_icon: string | null;
  status_color: string | null;
  audio_url: string | null;
  duration_seconds: number | null;
  total_cost: number;
  created_date: string;
  completed_date: string | null;
  published_date: string | null;
}

// ✅ NEW - Import generated type
import { RecentEpisodeItem } from '@/lib/types/episode';

// ✅ Use generated type in hook
export function useDashboardData() {
  return useQuery({
    queryKey: ['dashboard'],
    queryFn: async () => {
      const data = await apiClient<{
        recentEpisodes: RecentEpisodeItem[];
        statistics: DashboardStatistics;
      }>(DASHBOARD_ENDPOINTS.DATA);

      return data;
    },
    staleTime: 1000 * 60, // 1 minute
  });
}
```

---

### File 18: `frontend/components/episodes/EpisodeCreationDialog.tsx` (CRITICAL)

**Impact**: 🔴 CRITICAL - Episode generation form
**Current Issue**: Request body uses podcast_id instead of podcastId

**Fix Request Body**:

```typescript
// ❌ OLD - snake_case
const handleGenerate = async () => {
  const response = await fetch('/api/v1/episodes/generate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      podcast_id: selectedPodcastId,  // ❌ snake_case
    }),
  });
};

// ✅ NEW - camelCase
import { EpisodeGenerationRequest } from '@/lib/types/episode';

const handleGenerate = async () => {
  const requestBody: EpisodeGenerationRequest = {
    podcastId: selectedPodcastId,  // ✅ camelCase
  };

  const response = await fetch('/api/v1/episodes/generate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(requestBody),
  });
};
```

---

### Files 21-24: Admin Panel Components (React-Admin)

**Pattern**: React-Admin uses `source` prop for field binding

**File 21: `frontend/src/admin/resources/episodes/EpisodeList.tsx`**:

```typescript
// ❌ OLD - snake_case source props
<Datagrid rowClick="show">
  <TextField source="id" label="ID" />
  <TextField source="episode_number" label="Episode #" />
  <TextField source="title" label="Title" />
  <TextField source="status" label="Status" />
  <DateField source="created_at" label="Created" />
  <DateField source="completed_at" label="Completed" />
  <NumberField source="duration_seconds" label="Duration (s)" />
  <TextField source="audio_file_path" label="Audio File" />
</Datagrid>

// ✅ NEW - camelCase source props
import { AdminEpisodeListItem } from '@/lib/types/episode';

<Datagrid rowClick="show">
  <TextField source="id" label="ID" />
  <TextField source="episodeNumber" label="Episode #" />
  <TextField source="title" label="Title" />
  <TextField source="status" label="Status" />
  <DateField source="createdAt" label="Created" />
  <DateField source="completedAt" label="Completed" />
  <NumberField source="durationSeconds" label="Duration (s)" />
  <TextField source="audioFilePath" label="Audio File" />
</Datagrid>
```

**File 22: `frontend/src/admin/resources/episodes/EpisodeShow.tsx`**:

```typescript
// ❌ OLD
<SimpleShowLayout>
  <TextField source="id" />
  <TextField source="episode_number" label="Episode Number" />
  <TextField source="podcast_id" label="Podcast ID" />
  <TextField source="title" />
  <TextField source="status" />
  <TextField source="current_stage" label="Current Stage" />
  <TextField source="error_message" label="Error" />
  <DateField source="created_at" label="Created" />
  <DateField source="updated_at" label="Updated" />
  <DateField source="completed_at" label="Completed" />
  <TextField source="audio_file_path" label="Audio File" />
  <NumberField source="file_size_bytes" label="File Size (bytes)" />
  <NumberField source="duration_seconds" label="Duration (s)" />
</SimpleShowLayout>

// ✅ NEW
import { AdminEpisodeDetailResponse } from '@/lib/types/episode';

<SimpleShowLayout>
  <TextField source="id" />
  <TextField source="episodeNumber" label="Episode Number" />
  <TextField source="podcastId" label="Podcast ID" />
  <TextField source="title" />
  <TextField source="status" />
  <TextField source="currentStage" label="Current Stage" />
  <TextField source="errorMessage" label="Error" />
  <DateField source="createdAt" label="Created" />
  <DateField source="updatedAt" label="Updated" />
  <DateField source="completedAt" label="Completed" />
  <TextField source="audioFilePath" label="Audio File" />
  <NumberField source="fileSizeBytes" label="File Size (bytes)" />
  <NumberField source="durationSeconds" label="Duration (s)" />
</SimpleShowLayout>
```

**File 23: `frontend/src/admin/resources/episodes/EpisodeEdit.tsx`**:

```typescript
// ❌ OLD
<SimpleForm>
  <TextInput source="title" />
  <TextInput source="description" multiline rows={4} />
  <SelectInput source="status" choices={statusChoices} />
</SimpleForm>

// ✅ NEW - Same field names (title, description, status are already camelCase)
import { AdminEpisodeUpdateRequest } from '@/lib/types/episode';

<SimpleForm>
  <TextInput source="title" />
  <TextInput source="description" multiline rows={4} />
  <SelectInput source="status" choices={statusChoices} />
</SimpleForm>
```

**File 24: `frontend/src/admin/resources/episodes/EpisodeCreate.tsx`**:

```typescript
// ❌ OLD
<SimpleForm>
  <NumberInput source="podcast_id" label="Podcast ID" required />
  <NumberInput source="episode_number" label="Episode Number" />
  <TextInput source="title" />
  <SelectInput
    source="status"
    choices={[
      { id: 'pending', name: 'Pending' },
      { id: 'generating_content', name: 'Generating Content' },
    ]}
    defaultValue="pending"
  />
</SimpleForm>

// ✅ NEW
import { AdminEpisodeCreateRequest } from '@/lib/types/episode';

<SimpleForm>
  <NumberInput source="podcastId" label="Podcast ID" required />
  <NumberInput source="episodeNumber" label="Episode Number" />
  <TextInput source="title" />
  <SelectInput
    source="status"
    choices={[
      { id: 'pending', name: 'Pending' },
      { id: 'generating_content', name: 'Generating Content' },
    ]}
    defaultValue="pending"
  />
</SimpleForm>
```

---

### File 27: `frontend/lib/mock-data/episodes.ts` (LOW PRIORITY)

**Impact**: 🟢 LOW - Development/testing only
**Changes**: Update all mock data to use camelCase field names

```typescript
// ❌ OLD - snake_case mock data
export const mockEpisodes: EpisodeListItem[] = [
  {
    episode_id: 1,
    episode_number: 1,
    title: "Tech News Weekly - Episode 1",
    status: "completed",
    publish_date: "2025-11-01",
    duration_seconds: 1234,
    audio_url: "/audio/episode-1.mp3",
    thumbnail_url: null,
    created_at: "2025-10-25T10:00:00Z",
    updated_at: "2025-11-01T15:30:00Z",
  },
  // ... more items
];

// ✅ NEW - camelCase mock data
export const mockEpisodes: EpisodeListItem[] = [
  {
    episodeId: 1,
    episodeNumber: 1,
    title: "Tech News Weekly - Episode 1",
    status: "completed",
    audioFilePath: "/audio/episode-1.mp3",
    audioDurationSeconds: 1234,
    totalCostUsd: 0.45,
    createdDate: "2025-10-25T10:00:00Z",
    completedDate: "2025-11-01T15:30:00Z",
    podcastId: 123,
  },
  // ... more items
];
```

---

## Testing Requirements

### Phase 1: TypeScript Validation

```bash
# Run TypeScript compiler
cd frontend
npm run typecheck

# Expected: 0 errors (all type mismatches resolved)
```

### Phase 2: Search for Remaining snake_case Usage

```bash
# Search for snake_case episode fields
cd frontend
rg "episode_id|podcast_id|episode_number|audio_file|current_stage|error_message|duration_seconds|created_date|completed_date" \
  src/ lib/ components/ \
  --type ts --type tsx

# Expected: 0 results (except in comments or strings)
```

### Phase 3: Manual Testing - Critical User Flows

**Flow 1: Episode Generation** (🔴 CRITICAL):
1. Navigate to Podcast Detail page
2. Click "Generate Episode" button
3. Verify episode creation dialog opens
4. Submit generation request
5. ✅ **Verify**: Episode appears in list with "Pending" status
6. ✅ **Verify**: Progress bar shows current stage
7. Wait for generation to complete
8. ✅ **Verify**: Episode status updates to "Completed"
9. ✅ **Verify**: Audio player appears with duration

**Flow 2: Recent Episodes Dashboard** (🔴 CRITICAL):
1. Navigate to Dashboard
2. ✅ **Verify**: Recent episodes section displays 5 latest episodes
3. ✅ **Verify**: Episode cards show: title, podcast name, status, date, duration
4. Click on episode card
5. ✅ **Verify**: Episode detail drawer opens with full information

**Flow 3: Episode Detail View** (🟠 HIGH):
1. Navigate to Episodes page
2. Click on completed episode
3. ✅ **Verify**: Episode detail shows all metadata (title, status, duration, etc.)
4. ✅ **Verify**: Segments timeline displays all segments in order
5. ✅ **Verify**: Audio player works correctly
6. ✅ **Verify**: Download button generates download link

**Flow 4: Admin Episode Management** (🟡 MEDIUM):
1. Navigate to Admin panel → Episodes
2. ✅ **Verify**: Episode list displays with all columns
3. Click on episode to view detail
4. ✅ **Verify**: All fields display correctly
5. Edit episode title
6. ✅ **Verify**: Update succeeds and displays new title
7. Test state transition (Pending → Generating Content)
8. ✅ **Verify**: State updates successfully

### Phase 4: E2E Test Suite

```bash
# Run E2E tests
cd frontend
npm run test:e2e

# Expected: All tests pass
# Specifically check:
# - tests/e2e/specs/episodes-list.spec.ts
# - tests/e2e/specs/episode-detail.spec.ts
```

### Phase 5: Regression Testing

**Test Episode Status Polling**:
1. Start episode generation
2. Open browser DevTools → Network tab
3. Monitor polling requests to `/api/v1/episodes/{id}/status`
4. ✅ **Verify**: Requests every 5 seconds
5. ✅ **Verify**: Response has camelCase fields (episodeId, currentStage, progressPercent)
6. ✅ **Verify**: Progress bar updates in real-time

**Test Episode Filtering**:
1. Navigate to Episodes page
2. Apply status filter (e.g., "Completed")
3. ✅ **Verify**: Filtered episodes display correctly
4. Apply date range filter
5. ✅ **Verify**: Episodes within date range shown

---

## DO's and DON'Ts

### ✅ DO:

1. **Import Generated Types**:
   ```typescript
   import { EpisodeDetailResponse, EpisodeListItem } from '@/lib/types/episode';
   ```

2. **Use camelCase Field Names**:
   ```typescript
   episode.episodeId
   episode.podcastId
   episode.audioFilePath
   episode.createdDate
   ```

3. **Update React-Admin source Props**:
   ```typescript
   <TextField source="episodeNumber" />
   <DateField source="createdAt" />
   ```

4. **Test Thoroughly**:
   - TypeScript compilation
   - Manual user flows
   - E2E test suite
   - Regression testing

### ❌ DON'T:

1. **Don't Use snake_case**:
   ```typescript
   episode.episode_id  // ❌ WRONG
   episode.podcast_id  // ❌ WRONG
   ```

2. **Don't Create Manual Types**:
   ```typescript
   interface EpisodeListItem { ... }  // ❌ WRONG - use generated
   ```

3. **Don't Skip Testing**:
   - Episodes are critical functionality
   - Must test generation flow, status polling, playback

4. **Don't Mix Naming Conventions**:
   ```typescript
   {
     episodeId: 1,        // ✅ Good
     podcast_id: 123,     // ❌ Mixed - inconsistent
   }
   ```

---

## Rollback Procedure

If frontend updates cause issues:

1. **Immediate Rollback**:
   ```bash
   git revert HEAD
   git push
   ```

2. **Verify Backend Compatibility**:
   - Backend MUST support BOTH snake_case AND camelCase
   - Check Pydantic Field(alias=...) configuration
   - Check ConfigDict(populate_by_name=True)

3. **Re-deploy Frontend**:
   ```bash
   npm run build
   npm run deploy
   ```

---

## Success Criteria

✅ **TypeScript Compilation**: 0 errors
✅ **snake_case Search**: 0 results (except comments)
✅ **E2E Tests**: All passing
✅ **Episode Generation**: Works end-to-end
✅ **Status Polling**: Real-time updates working
✅ **Audio Playback**: Functional with camelCase audioFilePath
✅ **Admin Panel**: CRUD operations working
✅ **Dashboard**: Recent episodes displaying correctly

---

## Estimated Timeline

| Phase | Duration | Priority |
|-------|----------|----------|
| Phase 1: Core Types | 20 min | 🔴 CRITICAL |
| Phase 2: API Hooks | 15 min | 🔴 CRITICAL |
| Phase 3: Dashboard | 30 min | 🔴 CRITICAL |
| Phase 4: Episode Components | 60 min | 🟠 HIGH |
| Phase 5: Admin Panel | 30 min | 🟡 MEDIUM |
| Phase 6: Wizard | 15 min | 🟡 MEDIUM |
| Phase 7: Mock Data | 10 min | 🟢 LOW |
| Phase 8: E2E Tests | 20 min | Testing |
| **Total** | **~3 hours** | |

---

## Additional Notes

- **Largest API**: Episodes has 110+ fields to update across 29 files
- **Critical Functionality**: Episode generation is core user flow
- **Real-time Updates**: Status polling must work correctly
- **Audio Playback**: audioFilePath field change affects player component
- **Admin Panel**: React-Admin source props must be updated carefully
- **Type Safety**: Generated types provide compile-time validation

**Questions? Check**:
- Contract: `api-contracts/v1/episodes-api.yaml`
- Backend Updates: `docs/prompts/contract-enforcement/backend/episodes-backend-update.md`
- Type Generation: `bash docs/prompts/contract-enforcement/commands/episodes-type-gen.sh`
