# Implementation Prompt: F044-Part3 - Frontend Integration & User Experience

**Feature ID**: F044-Part3
**Design Document**: `docs/design/F044-Part3-Frontend.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09

---

## Mission

Implement complete frontend UI for YouTube integration.

## Critical Requirements

✅ Connect YouTube channel UI (OAuth popup flow)
✅ Disconnect YouTube channel button
✅ Publish to YouTube toggle on episode page
✅ Upload progress indicator (real-time polling)
✅ Cancel upload button
✅ YouTube video embed/link display
✅ Unpublish from YouTube button
✅ 10+ E2E tests (Playwright)
✅ Mobile responsive
✅ Accessible (WCAG AA)

## Key Deliverables

1. **Components** (6 files):
   - ConnectYouTubeButton.tsx
   - YouTubeChannelInfo.tsx
   - PublishToYouTubeToggle.tsx
   - YouTubeVideoEmbed.tsx
   - UploadProgressBar.tsx
   - YouTubeErrorMessage.tsx

2. **Hooks** (2 files):
   - useYouTubeConnection.ts
   - useYouTubeUpload.ts

3. **Pages**:
   - app/dashboard/settings/youtube/page.tsx

4. **API Client**:
   - lib/api/youtube.ts (API wrapper functions)

5. **E2E Tests**:
   - e2e/youtube-integration.spec.ts (10+ tests)

## TDV Workflow (Test-Driven Validation)

RED: Write E2E test for OAuth flow
GREEN: Implement OAuth redirect logic
VALIDATE: Run Playwright test, verify OAuth completes

RED: Write E2E test for publish flow
GREEN: Implement publish UI with progress polling
VALIDATE: Run test, verify video uploaded

## Key Implementation Points

### OAuth Popup Flow
```typescript
const handleConnect = async () => {
  const { authUrl, state } = await fetch('/api/v1/youtube/connect').then(r => r.json());
  
  // Open popup
  const popup = window.open(authUrl, 'youtube-oauth', 'width=600,height=700');
  
  // Poll for popup close
  const checkPopup = setInterval(() => {
    if (popup?.closed) {
      clearInterval(checkPopup);
      refetch();  // Refresh connection status
    }
  }, 1000);
};
```

### Upload Progress Polling
```typescript
const { data: job } = useQuery({
  queryKey: ['youtube', 'job', jobId],
  queryFn: () => fetch(`/api/v1/youtube/jobs/${jobId}`).then(r => r.json()),
  refetchInterval: (job) =>
    job?.status === 'pending' || job?.status === 'uploading' ? 2000 : false
});
```

Start by reading the design document, then begin TDV implementation.

