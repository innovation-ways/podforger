# F044-Part3 - YouTube Integration: Frontend & User Experience

**Feature ID**: F044-Part3
**Version**: 1.0
**Last Updated**: 2025-11-09
**Status**: Design
**Author**: AI Technical Writer

---

## 1. Overview

Part 3 implements the complete frontend user experience for YouTube integration, including OAuth flow UI, publish/unpublish controls, upload progress monitoring, and YouTube video display.

**Key Features**:
- Connect/disconnect YouTube channel UI
- "Publish to YouTube" toggle on episode detail page
- Upload job progress indicator (real-time updates)
- YouTube video embed/link display
- Error handling and user feedback
- E2E tests for full flow

### Feature ID
- **ID**: F044-Part3
- **Priority**: MEDIUM
- **Effort Estimate**: Medium (1.5 days)

### Dependencies
- **Depends On**: F044-Part1 (OAuth API), F044-Part2 (Upload API)

### Affected Modules
- [ ] Backend
- [x] Frontend (Next.js/React)
- [ ] Database
- [ ] Task Queue

---

## 2. Database Changes

### Schema Changes Required
- [ ] **NO** - No database changes

---

## 3. API Changes

### API Changes Required
- [ ] **NO** - Uses existing endpoints from Part 1 and Part 2

**Endpoints Used**:
- GET /api/v1/youtube/connect (Part 1)
- GET /api/v1/youtube/channel (Part 1)
- DELETE /api/v1/youtube/channel (Part 1)
- POST /api/v1/episodes/{id}/publish-youtube (Part 2)
- GET /api/v1/youtube/jobs/{id} (Part 2)
- DELETE /api/v1/youtube/jobs/{id} (Part 2)
- DELETE /api/v1/episodes/{id}/youtube (Part 2)

---

## 4. Frontend Implementation

### 4.1 Components to Create

#### ConnectYouTubeButton
- Location: `frontend/components/youtube/ConnectYouTubeButton.tsx`
- Triggers OAuth flow
- Displays connection status
- Handles OAuth redirect callback

#### YouTubeChannelInfo
- Location: `frontend/components/youtube/YouTubeChannelInfo.tsx`
- Displays connected channel name
- "Disconnect" button

#### PublishToYouTubeToggle
- Location: `frontend/components/episode/PublishToYouTubeToggle.tsx`
- Toggle to publish/unpublish episode
- Shows upload job status
- Progress bar for uploading

#### YouTubeVideoEmbed
- Location: `frontend/components/episode/YouTubeVideoEmbed.tsx`
- Embeds YouTube video player
- Shows YouTube link
- "Unpublish" button

### 4.2 Hooks

#### useYouTubeConnection
```typescript
export function useYouTubeConnection() {
  const { data: channel, isLoading, error, refetch } = useQuery({
    queryKey: ['youtube', 'channel'],
    queryFn: fetchYouTubeChannel
  });

  const connectMutation = useMutation({
    mutationFn: initiateYouTubeOAuth
  });

  const disconnectMutation = useMutation({
    mutationFn: disconnectYouTubeChannel,
    onSuccess: () => refetch()
  });

  return {
    channel,
    isConnected: !!channel,
    isLoading,
    connect: connectMutation.mutate,
    disconnect: disconnectMutation.mutate
  };
}
```

#### useYouTubeUpload
```typescript
export function useYouTubeUpload(episodeId: number) {
  const [jobId, setJobId] = useState<number | null>(null);

  const { data: job } = useQuery({
    queryKey: ['youtube', 'job', jobId],
    queryFn: () => fetchUploadJob(jobId!),
    enabled: !!jobId,
    refetchInterval: (job) =>
      job?.status === 'pending' || job?.status === 'processing' || job?.status === 'uploading'
        ? 2000  // Poll every 2 seconds while uploading
        : false
  });

  const publishMutation = useMutation({
    mutationFn: () => publishEpisodeToYouTube(episodeId),
    onSuccess: (data) => setJobId(data.jobId)
  });

  const cancelMutation = useMutation({
    mutationFn: () => cancelUploadJob(jobId!),
    onSuccess: () => setJobId(null)
  });

  return {
    job,
    publish: publishMutation.mutate,
    cancel: cancelMutation.mutate,
    isUploading: job?.status === 'processing' || job?.status === 'uploading',
    progress: job?.progress || 0
  };
}
```

### 4.3 Pages

#### YouTube Settings Page
- Location: `frontend/app/dashboard/settings/youtube/page.tsx`
- Displays connection status
- Connect/disconnect buttons
- Channel info (if connected)

---

## 5. Test Requirements

### 5.1 E2E Tests

**File**: `frontend/e2e/youtube-integration.spec.ts` (10+ tests)

**Test Cases**:
1. `test_connect_youtube_channel_oauth_flow`
2. `test_disconnect_youtube_channel`
3. `test_publish_episode_to_youtube`
4. `test_upload_progress_displayed`
5. `test_cancel_upload_job`
6. `test_youtube_video_embed_shown`
7. `test_unpublish_episode_from_youtube`
8. `test_error_message_when_youtube_not_connected`
9. `test_multiple_episodes_publish_sequentially`
10. `test_oauth_popup_blocked_handled`

---

## 6. User Flows

### Flow 1: Connect YouTube Channel
1. User navigates to Settings > YouTube
2. Clicks "Connect YouTube Channel"
3. Popup opens with Google OAuth consent screen
4. User authorizes PodForger
5. Popup closes, user sees "Connected: Channel Name"

### Flow 2: Publish Episode to YouTube
1. User navigates to Episode Detail page
2. Toggles "Publish to YouTube" switch
3. Progress bar shows "Generating video..."
4. Progress bar shows "Uploading to YouTube... 75%"
5. Success: YouTube video embed appears
6. User can click link to view on YouTube

### Flow 3: Unpublish Episode
1. User on Episode Detail page (published episode)
2. Clicks "Unpublish from YouTube"
3. Confirmation dialog: "Are you sure?"
4. Confirms
5. Video removed from YouTube
6. YouTube embed disappears

---

## 10. Acceptance Criteria

### Functional Criteria
- [ ] User can connect YouTube channel via OAuth
- [ ] User can disconnect YouTube channel
- [ ] User can publish episode to YouTube
- [ ] User can see upload progress (real-time)
- [ ] User can cancel upload in progress
- [ ] User can view YouTube video embed
- [ ] User can unpublish episode from YouTube
- [ ] Error messages displayed clearly

### UI/UX Criteria
- [ ] OAuth popup not blocked (fallback instructions)
- [ ] Progress bar updates smoothly
- [ ] Loading states shown
- [ ] Success/error toasts displayed
- [ ] Mobile responsive
- [ ] Accessible (WCAG AA)

### Testing Criteria
- [ ] 10+ E2E tests pass
- [ ] Lighthouse score > 90
- [ ] No console errors
- [ ] Works on Chrome, Firefox, Safari

---

## 11. Definition of Done

### Code Quality ✅
- [ ] TDV followed (Test-Driven Validation - E2E tests first)
- [ ] All E2E tests pass
- [ ] No TypeScript errors
- [ ] No ESLint warnings

### Documentation ✅
- [ ] Design document complete
- [ ] Component props documented
- [ ] User guide updated

### Code Review ✅
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED

---

**Document End**
