# Design Document: F045-Part4 - Spotify Integration: Frontend UI & User Management

**Feature ID**: F045-Part4
**Feature Name**: Spotify Integration - Frontend UI & User Management
**Priority**: HIGH
**Effort Estimate**: Medium (2-3 days)
**Dependencies**: F045-Part1, F045-Part2, F045-Part3
**Phase**: 3 - Distribution & Advanced Features
**Created**: 2025-11-09
**Status**: Planning

---

## 1. Overview

### 1.1 Purpose

Provide user-friendly frontend interface for connecting Spotify accounts, viewing distribution status, and managing Spotify integration settings.

### 1.2 Problem Statement

**Current State**:
- Parts 1-3 complete: Backend fully functional
- No user interface for Spotify integration
- Users cannot connect Spotify without manual API calls
- No visibility into distribution status

**Consequences Without UI**:
1. **No User Access**: Feature exists but users can't use it
2. **No Status Visibility**: Users don't know if episodes published
3. **No Error Feedback**: Distribution failures invisible to users
4. **Poor UX**: Manual API calls required (unacceptable)

### 1.3 Goals

**Primary Goals**:
- "Connect to Spotify" button in podcast settings
- Connection status indicator (connected/disconnected)
- Distribution dashboard showing episode publish status
- Error messages for failed distributions
- Disconnect functionality with confirmation
- Free tier upgrade prompt (Spotify requires paid subscription)

**Secondary Goals**:
- Distribution history (last 30 days)
- Manual sync/republish buttons
- RSS feed URL display (for manual Spotify submission)
- Spotify-specific metadata overrides

### 1.4 Success Criteria

✅ Users can connect Spotify with one click (OAuth flow)
✅ Connection status visible in podcast settings
✅ Distribution dashboard shows all episodes' Spotify status
✅ Failed distributions show clear error messages
✅ Users can disconnect Spotify
✅ Free tier users see upgrade prompt
✅ 35+ E2E tests (Playwright)

---

## 2. Database Changes

**No database changes required.** All database work complete in Parts 1-3.

---

## 3. Frontend Components

### 3.1 Spotify Connection UI

**File**: `frontend/app/podcasts/[id]/settings/page.tsx`

**Component**: `SpotifyConnectionSection`

**UI Elements**:
1. **Not Connected State**:
   - "Connect to Spotify" button (green)
   - Description: "Distribute your podcast to Spotify automatically"
   - Icon: Spotify logo

2. **Connected State**:
   - Connection status badge (green checkmark)
   - Spotify account email
   - Connected date
   - "Disconnect" button (red, confirmation required)
   - "View Distribution Status" link

3. **Free Tier State**:
   - "Connect to Spotify" button (disabled)
   - Lock icon
   - Message: "Spotify distribution requires Pro subscription"
   - "Upgrade to Pro" button (links to billing page)

**Mockup**:
```
┌─────────────────────────────────────────────┐
│ Spotify Integration                         │
├─────────────────────────────────────────────┤
│                                             │
│ [Spotify Logo]                              │
│                                             │
│ ✅ Connected to Spotify                     │
│ Email: user@spotify.com                     │
│ Connected: Nov 9, 2025                      │
│                                             │
│ [View Distribution Status]  [Disconnect]    │
│                                             │
└─────────────────────────────────────────────┘
```

---

### 3.2 Distribution Dashboard

**File**: `frontend/app/podcasts/[id]/spotify-distribution/page.tsx`

**Component**: `SpotifyDistributionDashboard`

**Features**:
1. **Episode List with Spotify Status**:
   - Episode title
   - Publication date
   - Spotify status badge (pending, published, failed)
   - Retry button (for failed episodes)

2. **Status Badges**:
   - **Published**: Green checkmark, "Published on Spotify"
   - **Pending**: Yellow clock, "Publishing in progress..."
   - **Failed**: Red X, "Failed - [error message]", "Retry" button
   - **Not Distributed**: Gray, "Not published to Spotify"

3. **Filters**:
   - All Episodes
   - Published
   - Failed
   - Pending

4. **Manual Actions**:
   - "Sync All Episodes" button (top right)
   - "Publish Episode" button (per episode, for manual distribution)

**Mockup**:
```
┌──────────────────────────────────────────────────────────┐
│ Spotify Distribution                [Sync All Episodes]  │
├──────────────────────────────────────────────────────────┤
│                                                          │
│ Filters: [All] [Published] [Failed] [Pending]           │
│                                                          │
│ ┌────────────────────────────────────────────────────┐  │
│ │ Episode 42: AI Breakthroughs                       │  │
│ │ Published: Nov 9, 2025                             │  │
│ │ ✅ Published on Spotify                            │  │
│ └────────────────────────────────────────────────────┘  │
│                                                          │
│ ┌────────────────────────────────────────────────────┐  │
│ │ Episode 43: Quantum Computing                      │  │
│ │ Published: Nov 10, 2025                            │  │
│ │ ❌ Failed - Audio file inaccessible      [Retry]   │  │
│ └────────────────────────────────────────────────────┘  │
│                                                          │
│ ┌────────────────────────────────────────────────────┐  │
│ │ Episode 44: Climate Tech                           │  │
│ │ Published: Nov 11, 2025                            │  │
│ │ 🕒 Publishing in progress...                       │  │
│ └────────────────────────────────────────────────────┘  │
│                                                          │
└──────────────────────────────────────────────────────────┘
```

---

### 3.3 Connection Flow (OAuth)

**Flow**:
1. User clicks "Connect to Spotify" button
2. Frontend calls `/api/v1/integrations/spotify/connect?podcast_id=123` (GET)
3. Backend returns 302 redirect to Spotify authorization page
4. User authorizes on Spotify
5. Spotify redirects to backend callback (`/api/v1/integrations/spotify/callback`)
6. Backend processes OAuth, stores credentials
7. Backend redirects to frontend: `/podcasts/123/settings?spotify_connected=true`
8. Frontend shows success toast: "Spotify connected successfully!"

**Error Handling**:
- If user denies: Show error toast "Spotify connection cancelled"
- If OAuth fails: Show error toast "Connection failed: [error message]"
- If free tier: Show upgrade modal before OAuth attempt

---

### 3.4 Disconnect Confirmation

**Component**: `SpotifyDisconnectModal`

**UI**:
```
┌─────────────────────────────────────────┐
│ Disconnect Spotify?                     │
├─────────────────────────────────────────┤
│                                         │
│ Are you sure you want to disconnect    │
│ your Spotify account?                   │
│                                         │
│ Your episodes will remain on Spotify,  │
│ but new episodes won't be published    │
│ automatically.                          │
│                                         │
│ [Cancel]             [Disconnect]       │
│                                         │
└─────────────────────────────────────────┘
```

**Behavior**:
- Calls `POST /api/v1/integrations/spotify/{podcast_id}/disconnect`
- On success: Show success toast, update UI to "Not Connected"
- On error: Show error toast

---

### 3.5 Free Tier Upgrade Prompt

**Component**: `SpotifyUpgradeModal`

**Triggered**: When free tier user clicks "Connect to Spotify"

**UI**:
```
┌─────────────────────────────────────────┐
│ 🔒 Upgrade to Pro                       │
├─────────────────────────────────────────┤
│                                         │
│ Spotify distribution is a premium      │
│ feature available on Pro plans.         │
│                                         │
│ Benefits:                               │
│ ✅ Automatic Spotify publishing         │
│ ✅ 574M+ potential listeners            │
│ ✅ Distribution status tracking         │
│                                         │
│ [View Plans]            [Maybe Later]   │
│                                         │
└─────────────────────────────────────────┘
```

---

## 4. API Integration

### 4.1 React Query Hooks

**File**: `frontend/hooks/useSpotifyIntegration.ts`

```typescript
import { useQuery, useMutation } from '@tanstack/react-query'

export function useSpotifyConnectionStatus(podcastId: number) {
  return useQuery({
    queryKey: ['spotify-connection', podcastId],
    queryFn: () => fetch(`/api/v1/integrations/spotify/${podcastId}/status`).then(r => r.json()),
    refetchInterval: 10000, // Poll every 10 seconds
  })
}

export function useConnectSpotify(podcastId: number) {
  return useMutation({
    mutationFn: async () => {
      // Redirect to OAuth flow
      window.location.href = `/api/v1/integrations/spotify/connect?podcast_id=${podcastId}`
    },
  })
}

export function useDisconnectSpotify(podcastId: number) {
  return useMutation({
    mutationFn: () =>
      fetch(`/api/v1/integrations/spotify/${podcastId}/disconnect`, {
        method: 'POST',
      }).then(r => r.json()),
    onSuccess: () => {
      queryClient.invalidateQueries(['spotify-connection', podcastId])
    },
  })
}

export function useSpotifyDistributionStatus(podcastId: number) {
  return useQuery({
    queryKey: ['spotify-distribution', podcastId],
    queryFn: () =>
      fetch(`/api/v1/integrations/spotify/${podcastId}/distribution-status`).then(r => r.json()),
  })
}
```

---

## 5. Test Requirements

### 5.1 Test Coverage Target

**Target**: 35+ E2E tests (Playwright)

### 5.2 E2E Tests

**File**: `frontend/tests/e2e/spotify-integration.spec.ts`

**Test Cases** (35+ tests):

1. **Connection Flow**:
   - `test_connect_button_visible_for_pro_users`
   - `test_connect_button_disabled_for_free_users`
   - `test_free_tier_shows_upgrade_modal`
   - `test_connect_redirects_to_spotify_oauth`
   - `test_successful_connection_shows_status_badge`
   - `test_connection_error_shows_toast`

2. **Connection Status**:
   - `test_connected_state_shows_email_and_date`
   - `test_disconnect_button_shows_confirmation_modal`
   - `test_disconnect_success_updates_ui`
   - `test_connection_status_polls_every_10_seconds`

3. **Distribution Dashboard**:
   - `test_distribution_dashboard_shows_all_episodes`
   - `test_published_episodes_show_green_checkmark`
   - `test_failed_episodes_show_error_message`
   - `test_failed_episodes_show_retry_button`
   - `test_pending_episodes_show_clock_icon`
   - `test_retry_button_calls_publish_endpoint`

4. **Filters**:
   - `test_filter_by_published_shows_only_published`
   - `test_filter_by_failed_shows_only_failed`
   - `test_filter_by_pending_shows_only_pending`

5. **Manual Actions**:
   - `test_sync_all_episodes_button_calls_sync_endpoint`
   - `test_publish_episode_button_calls_publish_endpoint`

6. **Error Handling**:
   - `test_api_error_shows_error_toast`
   - `test_network_error_shows_retry_button`

---

## 6. Security Considerations

**No additional security concerns** beyond existing authentication:
- All API calls use JWT authentication
- OAuth flow handled by backend (secure)
- No sensitive data in frontend state

---

## 7. Performance Considerations

**Performance Requirements**:
- Connection status query: < 200ms
- Distribution status query: < 500ms
- Page load: < 2 seconds

**Optimization**:
- React Query caching (staleTime: 5 minutes)
- Polling interval: 10 seconds (connection status)
- Lazy loading for distribution dashboard

---

## 8. Implementation Plan

### 8.1 Phase 1: Connection UI (Day 1, 5-6 hours)

**Tasks**:
1. Create `SpotifyConnectionSection` component
2. Implement connection/disconnection hooks
3. Add OAuth redirect handling
4. Write E2E tests

**Deliverables**:
- Connection UI working
- OAuth flow functional
- Tests passing

---

### 8.2 Phase 2: Distribution Dashboard (Day 2, 5-6 hours)

**Tasks**:
1. Create `SpotifyDistributionDashboard` component
2. Implement distribution status hooks
3. Add status badges and filters
4. Write E2E tests

**Deliverables**:
- Distribution dashboard functional
- Status badges working
- Tests passing

---

### 8.3 Phase 3: Free Tier & Polish (Day 3, 3-4 hours)

**Tasks**:
1. Add free tier upgrade modal
2. Add manual sync/publish buttons
3. Error handling and loading states
4. Final testing

**Deliverables**:
- Complete feature working
- All E2E tests passing
- Documentation updated

---

## 9. Acceptance Criteria

### 9.1 Functional Acceptance

- [ ] Pro users can connect Spotify with one click
- [ ] Free users see upgrade prompt
- [ ] Connection status visible in settings
- [ ] Distribution dashboard shows episode status
- [ ] Failed episodes show error messages
- [ ] Users can disconnect Spotify
- [ ] Manual sync/publish buttons work

### 9.2 Technical Acceptance

- [ ] 35+ E2E tests passing
- [ ] Page load < 2 seconds
- [ ] No console errors
- [ ] Accessibility (WCAG 2.1 AA)

---

## 10. Definition of Done

✅ **Implementation Complete**:
- Connection UI implemented
- Distribution dashboard implemented
- Free tier upgrade modal
- Manual actions working

✅ **Tests Passing**:
- 35+ E2E tests passing
- No visual regressions

✅ **Documentation Updated**:
- README updated
- User guide created

---

## 11. References

- **F045-Part1**: OAuth & Database (backend APIs)
- **F045-Part2**: RSS Feed (RSS URL display)
- **F045-Part3**: Distribution (status data)
- **React Query**: https://tanstack.com/query/latest
- **Playwright**: https://playwright.dev/

---

**Document End**
