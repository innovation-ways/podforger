# Design Document: F040-Part3 - Content Moderation Frontend UI

**Feature ID**: F040-Part3
**Feature Name**: Content Moderation Frontend UI & User Experience
**Parent Feature**: F040 - Automated Content Moderation
**Priority**: HIGH
**Effort Estimate**: Medium (2-3 days)
**Dependencies**: F040-Part2 (Backend API) COMPLETE
**Phase**: 2 - Frontend Enhancement
**Created**: 2025-11-09
**Status**: Planning

---

## 1. Overview

### 1.1 Purpose

Implement admin moderation queue UI and user-facing components for content moderation system.

### 1.2 Problem Statement

**Current State** (after Part 2):
- Backend API endpoints exist
- No admin UI to review flagged content
- No user-facing status indicators
- No notifications when episodes rejected

**Consequences**:
1. Admins cannot review moderation queue
2. Users don't know when episodes rejected
3. No way to configure moderation settings
4. System unusable despite backend working

### 1.3 Goals

**Primary Goals**:
- Admin moderation queue page (/admin/moderation)
- Admin review details page (/admin/moderation/{id})
- Episode status badges (pending, approved, rejected)
- User notifications (email + in-app)
- Podcast settings UI (enable/disable moderation)

**Secondary Goals**:
- Real-time queue updates (polling)
- Bulk approve/reject actions
- Export moderation reports

---

## 2. Pages & Components

### 2.1 Admin Moderation Queue (/admin/moderation)

**Route**: `/admin/moderation`
**Auth**: Admin only
**File**: `frontend/app/admin/moderation/page.tsx`

**Features**:
- Table view of pending moderation jobs
- Filters: status, content type, flagged categories, date range
- Sorting: submitted_at, priority, completed_at
- Pagination: 20 jobs per page
- Search: by content title, podcast name
- Bulk actions: approve all, reject all (with confirmation)
- Real-time updates: poll API every 30 seconds

**UI Layout**:
```
┌─────────────────────────────────────────────────────────────┐
│ Moderation Queue                              [Refresh]     │
├─────────────────────────────────────────────────────────────┤
│ Filters:                                                     │
│ [Status ▼] [Content Type ▼] [Flagged ▼] [Date Range ▼]    │
│ [Apply Filters]                                             │
├─────────────────────────────────────────────────────────────┤
│ ☐ | Type    | Content          | Flagged      | Submitted   │
│ ☐ | Episode | "Tech News #42"  | Violence (!) | 2 hrs ago  │
│   |         | Podcast: Tech    | Hate Speech  | [View]     │
│ ☐ | Podcast | "News Daily"     | Spam         | 5 hrs ago  │
│   |         |                  |              | [View]     │
├─────────────────────────────────────────────────────────────┤
│ [Bulk Approve] [Bulk Reject]     Page 1 of 5  [← →]        │
└─────────────────────────────────────────────────────────────┘
```

**Table Columns**:
- Checkbox (for bulk actions)
- Content Type (badge: Episode, Podcast, Avatar)
- Content Preview (title + podcast name)
- Flagged Categories (badges with colors: critical=red, high=orange, medium=yellow)
- Confidence Score (progress bar)
- Submitted At (relative time)
- Actions (View Details button)

**Components to Create**:
```typescript
// frontend/components/moderation/ModerationQueue.tsx
export function ModerationQueue() {
  const [filters, setFilters] = useState({})
  const [selected, setSelected] = useState<number[]>([])
  const { data, isLoading } = useQuery({
    queryKey: ['moderation-jobs', filters],
    queryFn: () => fetchModerationJobs(filters),
    refetchInterval: 30000 // Poll every 30s
  })

  return (
    <div>
      <ModerationFilters onChange={setFilters} />
      <ModerationTable jobs={data.jobs} selected={selected} onSelect={setSelected} />
      <ModerationPagination total={data.total} />
      <BulkActions selected={selected} />
    </div>
  )
}
```

---

### 2.2 Admin Review Details Page (/admin/moderation/{id})

**Route**: `/admin/moderation/[id]`
**Auth**: Admin only
**File**: `frontend/app/admin/moderation/[id]/page.tsx`

**Features**:
- Full content preview (episode script, podcast description)
- Violation details (category, score, explanation)
- Approve/Reject actions with reason input
- View metadata (submitted by, LLM provider, tokens, cost)
- Audit trail (previous overrides if any)

**UI Layout**:
```
┌────────────────────────────────────────────────────────────────┐
│ Moderation Review: Episode "Tech News #42"        [← Back]     │
├───────────────────────────┬────────────────────────────────────┤
│ CONTENT PREVIEW           │ VIOLATION DETAILS                  │
│                           │                                    │
│ Title: Tech News #42      │ ⚠️ FLAGGED (Confidence: 95%)      │
│ Podcast: Tech Daily       │                                    │
│ Duration: 15 min          │ 🔴 Violence (Score: 0.98)         │
│                           │ "Content contains graphic          │
│ [Show Full Script ▼]      │  descriptions of violence..."      │
│                           │                                    │
│ "Today we discuss..."     │ 🔴 Hate Speech (Score: 0.92)      │
│ [... full episode script] │ "Content includes hate speech..."  │
│                           │                                    │
│                           │ Provider: OpenAI Moderation API    │
│                           │ Tokens: 1500 input, 200 output     │
│                           │ Cost: $0.0012                      │
│                           │                                    │
├───────────────────────────┴────────────────────────────────────┤
│ ADMIN ACTION                                                   │
│                                                                │
│ [Approve (Override)] ──────────────── [Reject (Confirm)]      │
│                                                                │
│ Reason (required):                                             │
│ ┌──────────────────────────────────────────────────────────┐  │
│ │ [Text area for override/rejection reason]                │  │
│ └──────────────────────────────────────────────────────────┘  │
│                                                                │
│ [Cancel] [Approve with Override] [Confirm Rejection]          │
└────────────────────────────────────────────────────────────────┘
```

**Components to Create**:
```typescript
// frontend/components/moderation/ModerationReview.tsx
export function ModerationReview({ jobId }: { jobId: number }) {
  const { data: job } = useQuery({
    queryKey: ['moderation-job', jobId],
    queryFn: () => fetchModerationJobDetails(jobId)
  })

  const approveMutation = useMutation({
    mutationFn: (reason: string) => approveModerationJob(jobId, reason),
    onSuccess: () => router.push('/admin/moderation')
  })

  const rejectMutation = useMutation({
    mutationFn: (reason: string) => rejectModerationJob(jobId, reason),
    onSuccess: () => router.push('/admin/moderation')
  })

  return (
    <div className="grid grid-cols-2 gap-6">
      <ContentPreview job={job} />
      <ViolationDetails result={job.result} />
      <AdminActions onApprove={approveMutation} onReject={rejectMutation} />
    </div>
  )
}
```

---

### 2.3 Episode Status Badges (User-Facing)

**Location**: Episode cards, episode details pages
**File**: `frontend/components/episodes/EpisodeStatusBadge.tsx`

**Badge Variants**:
```typescript
type ModerationStatus = 'pending' | 'approved' | 'rejected' | 'exempt'

const badgeStyles = {
  pending: 'bg-yellow-100 text-yellow-800 border-yellow-300',
  approved: 'bg-green-100 text-green-800 border-green-300',
  rejected: 'bg-red-100 text-red-800 border-red-300',
  exempt: 'bg-blue-100 text-blue-800 border-blue-300',
}

const badgeLabels = {
  pending: 'Pending Moderation',
  approved: 'Approved',
  rejected: 'Rejected',
  exempt: 'Exempt',
}
```

**Usage**:
```tsx
// On episode card
<Card>
  <CardHeader>
    <h3>Episode Title</h3>
    <EpisodeStatusBadge status={episode.moderation_status} />
  </CardHeader>
  {episode.moderation_status === 'pending' && (
    <Alert variant="warning">
      Your episode is under review and will be available once approved.
    </Alert>
  )}
  {episode.moderation_status === 'rejected' && (
    <Alert variant="destructive">
      Episode rejected due to policy violations. [View Details]
    </Alert>
  )}
</Card>
```

---

### 2.4 User Notifications

**Email Notification** (Rejection):
```
Subject: Episode "Tech News #42" Rejected - Policy Violation

Hi [User Name],

Your episode "Tech News #42" for podcast "Tech Daily" could not be published due to policy violations:

🔴 Violence (Confidence: 98%)
Content contains graphic descriptions of violence.

🔴 Hate Speech (Confidence: 92%)
Content includes hate speech targeting protected groups.

Action Required:
Please review our content policy and create a new episode. If you believe this is an error, contact support.

Content Policy: https://podforger.com/content-policy
Support: support@podforger.com

Best,
The PodForger Team
```

**Implementation**:
```python
# backend/app/services/moderation_notification_service.py
async def send_rejection_notification(episode: Episode, result: ModerationResult):
    await email_service.send_template(
        to=episode.podcast.user.email,
        template='moderation_rejection',
        subject=f'Episode "{episode.title}" Rejected',
        data={
            'user_name': episode.podcast.user.first_name,
            'episode_title': episode.title,
            'podcast_name': episode.podcast.title,
            'flagged_categories': [
                {
                    'category': cat,
                    'score': int(result.violation_details[cat]['score'] * 100),
                    'explanation': result.violation_details[cat]['explanation']
                }
                for cat in result.flagged_categories
            ]
        }
    )
```

**In-App Notification**:
```typescript
// frontend/components/notifications/NotificationItem.tsx
{notification.type === 'moderation_rejection' && (
  <Alert variant="destructive">
    <AlertCircle className="h-4 w-4" />
    <AlertTitle>Episode Rejected</AlertTitle>
    <AlertDescription>
      "{notification.data.episode_title}" was rejected due to policy violations.
      <Link href={`/episodes/${notification.data.episode_id}`}>View Details</Link>
    </AlertDescription>
  </Alert>
)}
```

---

### 2.5 Podcast Settings UI

**Location**: `/dashboard/podcasts/[id]/settings`
**Tab**: "Moderation" (new tab)

**UI Layout**:
```
┌────────────────────────────────────────────────────────────┐
│ Podcast Settings: Tech Daily          [General | Moderation]│
├────────────────────────────────────────────────────────────┤
│ MODERATION SETTINGS                                         │
│                                                             │
│ ☑️ Enable automatic content moderation                     │
│ All new episodes will be reviewed before publication.      │
│                                                             │
│ Benefits:                                                   │
│ • Prevents policy violations                               │
│ • Protects your account                                    │
│ • Ensures platform compliance                              │
│                                                             │
│ Moderation typically takes < 10 seconds per episode.       │
│                                                             │
│ [Save Changes]                                              │
└────────────────────────────────────────────────────────────┘
```

**Component**:
```typescript
// frontend/components/podcasts/ModerationSettings.tsx
export function ModerationSettings({ podcastId }: { podcastId: number }) {
  const { data: podcast } = useQuery({
    queryKey: ['podcast', podcastId],
    queryFn: () => fetchPodcast(podcastId)
  })

  const updateMutation = useMutation({
    mutationFn: (enabled: boolean) => 
      updatePodcastModerationSettings(podcastId, { auto_moderation_enabled: enabled })
  })

  return (
    <Card>
      <CardHeader>
        <CardTitle>Moderation Settings</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="flex items-center space-x-2">
          <Switch
            checked={podcast.auto_moderation_enabled}
            onCheckedChange={(checked) => updateMutation.mutate(checked)}
          />
          <Label>Enable automatic content moderation</Label>
        </div>
        <p className="text-sm text-muted-foreground mt-2">
          All new episodes will be reviewed before publication.
        </p>
      </CardContent>
    </Card>
  )
}
```

---

## 3. Test Requirements

### 3.1 E2E Tests (Playwright)

**File**: `frontend/tests/e2e/moderation-workflow.spec.ts`

**Test Cases** (10+ tests):

1. **Admin Queue**:
   - test_admin_can_view_moderation_queue
   - test_admin_can_filter_by_status
   - test_admin_can_sort_by_priority
   - test_admin_queue_auto_refreshes

2. **Admin Review**:
   - test_admin_can_view_job_details
   - test_admin_can_approve_with_override_reason
   - test_admin_can_reject_with_reason
   - test_approve_action_updates_episode_status

3. **User Experience**:
   - test_user_sees_pending_moderation_badge
   - test_user_receives_rejection_notification
   - test_user_can_toggle_moderation_settings

---

## 4. API Integration

**API Client** (`frontend/lib/api/moderation.ts`):
```typescript
export async function fetchModerationJobs(filters: ModerationFilters) {
  const params = new URLSearchParams(filters)
  const response = await apiClient.get(`/api/v1/moderation/jobs?${params}`)
  return response.data
}

export async function fetchModerationJobDetails(jobId: number) {
  const response = await apiClient.get(`/api/v1/moderation/jobs/${jobId}`)
  return response.data
}

export async function approveModerationJob(jobId: number, reason: string) {
  return await apiClient.post(`/api/v1/moderation/jobs/${jobId}/approve`, {
    override_reason: reason
  })
}

export async function rejectModerationJob(jobId: number, reason: string) {
  return await apiClient.post(`/api/v1/moderation/jobs/${jobId}/reject`, {
    rejection_reason: reason
  })
}

export async function updatePodcastModerationSettings(
  podcastId: number,
  settings: { auto_moderation_enabled: boolean }
) {
  return await apiClient.patch(
    `/api/v1/podcasts/${podcastId}/moderation-settings`,
    settings
  )
}
```

---

## 5. Definition of Done

**F040-Part3 is DONE when**:

✅ **Pages Complete**:
- Admin moderation queue page (/admin/moderation)
- Admin review details page (/admin/moderation/{id})
- Episode status badges on all episode cards
- Podcast settings moderation tab

✅ **Notifications Working**:
- Email sent on rejection
- In-app notification shown

✅ **Tests Passing**:
- E2E tests for all workflows (10+ tests)
- No console errors

✅ **UI Polish**:
- Responsive design (mobile + desktop)
- Loading states
- Error handling
- Accessibility (WCAG 2.1 AA)

---

## 6. Implementation Plan

### Day 1: Admin Pages (6 hours)
- Create ModerationQueue component
- Create ModerationReview component
- API integration (TanStack Query)
- E2E tests

### Day 2: User Components (4 hours)
- Episode status badges
- Notifications (in-app)
- Podcast settings UI
- E2E tests

### Day 3: Polish & Testing (4 hours)
- Email templates
- Responsive design
- Accessibility fixes
- Final E2E tests

---

**Document End**
