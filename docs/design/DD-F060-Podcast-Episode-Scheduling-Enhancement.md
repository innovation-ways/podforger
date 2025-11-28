# DD-F060: Podcast Episode Scheduling Enhancement

**Status**: Draft
**Author**: Claude Code
**Created**: 2025-11-27
**Last Updated**: 2025-11-27
**Estimated Effort**: 5-7 days

---

## 1. Executive Summary

This design document specifies the enhancement of the podcast episode scheduling system to fix critical bugs and add comprehensive scheduling management features.

### 1.1 Problem Statement

The current scheduling system has a **critical bug**: the `episode_generation` task expects `episode_id` in payload, but the scheduler only provides `podcast_id`. This causes all scheduled episode generations to fail.

Additional gaps:
- No quota verification before scheduled episode creation
- No timezone support (all schedules use UTC)
- No RTF-based pre-launch timing calculation
- Incomplete frontend UI for schedule management
- No failure handling with auto-pause and notifications

### 1.2 Solution Overview

1. Create new `scheduled_episode_creation` task that wraps the full flow
2. Add RTF-based timing calculation (`rtf_schedule_value` config)
3. Implement timezone-aware scheduling (user timezone from `user_preferences`)
4. Add quota verification with email notification on insufficient credits
5. Auto-pause schedules on failure with email + in-app notifications
6. New schedule run history table (30-day retention)
7. Full frontend UI: podcast settings tab + centralized dashboard page

---

## 2. Requirements

### 2.1 Functional Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-01 | Scheduled episodes must create episode record then trigger generation | P0 |
| FR-02 | Quota must be verified before episode creation (skip if insufficient) | P0 |
| FR-03 | User receives email when episode skipped due to insufficient credits | P0 |
| FR-04 | Pre-launch timing uses RTF formula: `duration_minutes × rtf_schedule_value` | P1 |
| FR-05 | Schedules respect user's timezone (stored in user_preferences) | P1 |
| FR-06 | Schedules auto-pause on failure, user notified via email + in-app badge | P1 |
| FR-07 | Schedule management tab in podcast settings page | P1 |
| FR-08 | Centralized schedule dashboard at `/dashboard/schedules` | P1 |
| FR-09 | "Generate Now" button in schedule management UI | P2 |
| FR-10 | Schedule run history retained for 30 days | P2 |

### 2.2 Non-Functional Requirements

| ID | Requirement |
|----|-------------|
| NFR-01 | 80%+ test coverage for new code |
| NFR-02 | Frontend uses frontend-design skill for modern UI |
| NFR-03 | API contracts documented in OpenAPI |
| NFR-04 | Database changes via Alembic migration |
| NFR-05 | db_datamodel.md updated in same commit as migration |

---

## 3. Database Schema Changes

### 3.1 New Table: `schedule_run_history`

Tracks execution history for scheduled tasks (30-day retention).

```sql
CREATE TABLE schedule_run_history (
    run_id          SERIAL PRIMARY KEY,
    schedule_id     INTEGER NOT NULL REFERENCES scheduled_tasks(schedule_id) ON DELETE CASCADE,
    podcast_id      INTEGER REFERENCES podcasts(podcast_id) ON DELETE SET NULL,
    episode_id      INTEGER REFERENCES episodes(episode_id) ON DELETE SET NULL,
    run_status      VARCHAR(20) NOT NULL,  -- 'success', 'failed', 'skipped_quota', 'skipped_paused'
    started_at      TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    completed_at    TIMESTAMP WITH TIME ZONE,
    duration_ms     INTEGER,
    error_message   TEXT,
    quota_info      JSONB,  -- {required_minutes, available_minutes} for skipped_quota
    created_date    TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_schedule_run_history_schedule_id ON schedule_run_history(schedule_id);
CREATE INDEX idx_schedule_run_history_podcast_id ON schedule_run_history(podcast_id);
CREATE INDEX idx_schedule_run_history_created_date ON schedule_run_history(created_date);
CREATE INDEX idx_schedule_run_history_run_status ON schedule_run_history(run_status);

-- Constraint
ALTER TABLE schedule_run_history ADD CONSTRAINT ck_run_status
    CHECK (run_status IN ('success', 'failed', 'skipped_quota', 'skipped_paused'));
```

### 3.2 Modify Table: `scheduled_tasks`

Add fields for failure tracking and pause reason.

```sql
ALTER TABLE scheduled_tasks ADD COLUMN pause_reason VARCHAR(50);
ALTER TABLE scheduled_tasks ADD COLUMN last_error_message TEXT;
ALTER TABLE scheduled_tasks ADD COLUMN consecutive_failures INTEGER NOT NULL DEFAULT 0;
ALTER TABLE scheduled_tasks ADD COLUMN user_timezone VARCHAR(50);

-- Constraint for pause_reason
ALTER TABLE scheduled_tasks ADD CONSTRAINT ck_pause_reason
    CHECK (pause_reason IS NULL OR pause_reason IN ('manual', 'failure', 'quota_exhausted'));
```

### 3.3 Modify Table: `user_preferences`

Add timezone field.

```sql
ALTER TABLE user_preferences ADD COLUMN timezone VARCHAR(50) NOT NULL DEFAULT 'UTC';
```

### 3.4 New Config: `rtf_schedule_value`

```sql
INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable)
VALUES ('global', 'rtf_schedule_value', '1.0', 'float', 'Real-time factor for episode generation timing. Pre-launch offset = target_duration × rtf_value', true);
```

### 3.5 New Table: `user_notifications`

In-app notification storage for notification badge system.

```sql
CREATE TABLE user_notifications (
    notification_id     SERIAL PRIMARY KEY,
    user_id             INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    notification_type   VARCHAR(50) NOT NULL,  -- 'schedule_paused', 'quota_insufficient', etc.
    title               VARCHAR(200) NOT NULL,
    message             TEXT NOT NULL,
    related_entity_type VARCHAR(50),  -- 'podcast', 'episode', 'schedule'
    related_entity_id   INTEGER,
    is_read             BOOLEAN NOT NULL DEFAULT FALSE,
    action_url          VARCHAR(500),
    created_date        TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_user_notifications_user_id ON user_notifications(user_id);
CREATE INDEX idx_user_notifications_is_read ON user_notifications(user_id, is_read) WHERE is_read = FALSE;
CREATE INDEX idx_user_notifications_created_date ON user_notifications(created_date);

-- Constraint
ALTER TABLE user_notifications ADD CONSTRAINT ck_notification_type
    CHECK (notification_type IN ('schedule_paused', 'quota_insufficient', 'episode_failed', 'episode_completed'));
```

---

## 4. Backend Implementation

### 4.1 New Task: `scheduled_episode_creation`

**Location**: `backend/app/tasks/episode_tasks.py`

```python
@register_task("scheduled_episode_creation")
async def scheduled_episode_creation_task(payload: dict) -> dict:
    """
    Scheduled task: Creates and generates episode for podcast.

    This task is called by the scheduler and handles the full flow:
    1. Verify podcast exists and is active
    2. Get podcast owner and verify quota
    3. Calculate RTF-based timing
    4. Create episode (pending state)
    5. Enqueue existing episode_generation task

    Payload:
        podcast_id (int): Podcast to generate episode for
        scheduled_time (str): Expected publication time (user TZ)
        trigger (str): "scheduled"
        user_timezone (str): User's timezone (e.g., "America/New_York")

    Returns:
        dict: {status, episode_id, message}
    """
```

**Flow**:

```
┌─────────────────────────────────────────────────────────────────┐
│ 1. VALIDATE PODCAST                                              │
│    - Get podcast by podcast_id                                   │
│    - Check podcast.status == 'active'                            │
│    - Check podcast.read_only == False                            │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ 2. GET PODCAST OWNER                                             │
│    - Query UserPodcast where role='owner'                        │
│    - Get user_id for quota check                                 │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ 3. VERIFY QUOTA                                                  │
│    - Get target_duration_minutes from podcast                    │
│    - Call quota_service.can_generate_episode()                   │
│    - If insufficient:                                            │
│      → Log schedule_run_history (status='skipped_quota')        │
│      → Send email notification with quota details               │
│      → Create in-app notification                               │
│      → Return {status: 'skipped', reason: 'insufficient_quota'} │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ 4. CREATE EPISODE                                                │
│    - Call episode_service.trigger_episode_generation()           │
│    - Returns new episode_id                                      │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ 5. ENQUEUE EPISODE_GENERATION                                    │
│    - task_queue_service.enqueue(                                 │
│        task_type="episode_generation",                           │
│        payload={"episode_id": episode_id}                        │
│      )                                                           │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ 6. LOG SUCCESS                                                   │
│    - Create schedule_run_history (status='success')             │
│    - Return {status: 'success', episode_id: ...}                │
└─────────────────────────────────────────────────────────────────┘
```

### 4.2 Modify: `EpisodeSchedulingService`

**Location**: `backend/app/services/episode_scheduling_service.py`

Changes:
1. Change task_type from `episode_generation` to `scheduled_episode_creation`
2. Add `user_timezone` to payload_template
3. Update `_calculate_launch_time()` to use RTF formula

```python
async def _calculate_launch_time(
    self,
    time_of_day: str,
    podcast_id: int
) -> tuple[int, int]:
    """
    Calculate launch time using RTF formula.

    Formula: pre_launch_minutes = target_duration × rtf_schedule_value

    Args:
        time_of_day: Publication time "HH:MM"
        podcast_id: Podcast ID to get target_duration

    Returns:
        (hour, minute) for cron execution in UTC
    """
    # Get RTF value from config
    rtf_value = await get_config_value(
        self.db, 'global', 'rtf_schedule_value', 1.0
    )

    # Get podcast target duration
    podcast = await self.db.get(Podcast, podcast_id)
    target_duration = podcast.target_duration_minutes

    # Calculate pre-launch offset
    pre_launch_minutes = int(target_duration * rtf_value)

    # Calculate launch time
    hour, minute = map(int, time_of_day.split(":"))
    total_minutes = hour * 60 + minute - pre_launch_minutes
    if total_minutes < 0:
        total_minutes += 24 * 60

    return total_minutes // 60, total_minutes % 60
```

### 4.3 New Service: `UserNotificationService`

**Location**: `backend/app/services/user_notification_service.py`

```python
class UserNotificationService:
    """Service for managing in-app user notifications."""

    async def create_notification(
        self,
        user_id: int,
        notification_type: str,
        title: str,
        message: str,
        related_entity_type: Optional[str] = None,
        related_entity_id: Optional[int] = None,
        action_url: Optional[str] = None
    ) -> UserNotification: ...

    async def get_unread_count(self, user_id: int) -> int: ...

    async def get_notifications(
        self,
        user_id: int,
        unread_only: bool = False,
        limit: int = 50
    ) -> List[UserNotification]: ...

    async def mark_as_read(
        self,
        user_id: int,
        notification_ids: List[int]
    ) -> int: ...

    async def mark_all_as_read(self, user_id: int) -> int: ...
```

### 4.4 New Service: `ScheduleRunHistoryService`

**Location**: `backend/app/services/schedule_run_history_service.py`

```python
class ScheduleRunHistoryService:
    """Service for managing schedule execution history."""

    async def log_run(
        self,
        schedule_id: int,
        podcast_id: Optional[int],
        episode_id: Optional[int],
        run_status: str,
        started_at: datetime,
        completed_at: Optional[datetime] = None,
        error_message: Optional[str] = None,
        quota_info: Optional[dict] = None
    ) -> ScheduleRunHistory: ...

    async def get_history(
        self,
        schedule_id: int,
        limit: int = 30
    ) -> List[ScheduleRunHistory]: ...

    async def get_history_for_podcast(
        self,
        podcast_id: int,
        days: int = 30
    ) -> List[ScheduleRunHistory]: ...

    async def cleanup_old_records(self, days: int = 30) -> int: ...
```

### 4.5 Timezone Handling

**Flow**:

1. User sets timezone in `user_preferences` (e.g., "America/New_York")
2. When creating schedule, convert user's local time to UTC for cron:
   ```python
   from zoneinfo import ZoneInfo

   def convert_to_utc(time_of_day: str, timezone_str: str) -> tuple[int, int]:
       """Convert local time to UTC for cron execution."""
       user_tz = ZoneInfo(timezone_str)
       utc_tz = ZoneInfo("UTC")

       # Create datetime in user's timezone
       hour, minute = map(int, time_of_day.split(":"))
       local_time = datetime.now(user_tz).replace(
           hour=hour, minute=minute, second=0, microsecond=0
       )

       # Convert to UTC
       utc_time = local_time.astimezone(utc_tz)
       return utc_time.hour, utc_time.minute
   ```
3. Store user_timezone in payload_template for display purposes
4. Display next_run in user's local timezone in frontend

### 4.6 Email Templates

**New Email: Quota Insufficient**

```python
async def send_quota_insufficient_email(
    user_email: str,
    podcast_title: str,
    required_minutes: int,
    available_minutes: int
) -> bool:
    """
    Send email when scheduled episode is skipped due to insufficient quota.

    Template includes:
    - Podcast name and scheduled time
    - Minutes required vs available
    - Direct link to purchase more minutes
    """
```

**New Email: Schedule Paused**

```python
async def send_schedule_paused_email(
    user_email: str,
    podcast_title: str,
    error_message: str,
    schedule_url: str
) -> bool:
    """
    Send email when schedule is auto-paused due to failure.

    Template includes:
    - Podcast name
    - Error summary
    - Instructions to review and resume
    - Direct link to schedule management
    """
```

---

## 5. API Contract Changes

### 5.1 New Endpoints

#### GET `/api/v1/users/me/notifications`

Get user's notifications for badge and list display.

**Query Parameters**:
- `unread_only` (bool, default: false): Only return unread notifications
- `limit` (int, default: 50): Maximum notifications to return

**Response**: `200 OK`
```json
{
  "notifications": [
    {
      "notification_id": 1,
      "notification_type": "schedule_paused",
      "title": "Schedule Paused - Tech Daily News",
      "message": "Episode generation failed due to...",
      "related_entity_type": "podcast",
      "related_entity_id": 123,
      "is_read": false,
      "action_url": "/podcasts/123/settings?tab=schedules",
      "created_date": "2025-11-27T10:00:00Z"
    }
  ],
  "unread_count": 3,
  "total_count": 15
}
```

#### POST `/api/v1/users/me/notifications/mark-read`

Mark notifications as read.

**Request Body**:
```json
{
  "notification_ids": [1, 2, 3]  // Empty array or null = mark all as read
}
```

**Response**: `200 OK`
```json
{
  "marked_count": 3
}
```

#### GET `/api/v1/users/me/notifications/count`

Get unread notification count (lightweight for polling).

**Response**: `200 OK`
```json
{
  "unread_count": 3
}
```

#### GET `/api/v1/podcasts/{podcast_id}/schedules/{schedule_id}/history`

Get schedule run history.

**Query Parameters**:
- `limit` (int, default: 30): Maximum records to return

**Response**: `200 OK`
```json
{
  "runs": [
    {
      "run_id": 1,
      "schedule_id": 10,
      "podcast_id": 123,
      "episode_id": 456,
      "run_status": "success",
      "started_at": "2025-11-27T08:30:00Z",
      "completed_at": "2025-11-27T09:15:00Z",
      "duration_ms": 2700000,
      "error_message": null,
      "quota_info": null
    },
    {
      "run_id": 2,
      "schedule_id": 10,
      "podcast_id": 123,
      "episode_id": null,
      "run_status": "skipped_quota",
      "started_at": "2025-11-26T08:30:00Z",
      "completed_at": "2025-11-26T08:30:01Z",
      "duration_ms": 1000,
      "error_message": null,
      "quota_info": {
        "required_minutes": 30,
        "available_minutes": 15
      }
    }
  ],
  "total_count": 2
}
```

#### POST `/api/v1/podcasts/{podcast_id}/schedules/{schedule_id}/resume`

Resume a paused schedule (clears pause_reason).

**Response**: `200 OK`
```json
{
  "schedule_id": 10,
  "is_active": true,
  "pause_reason": null,
  "next_run": "2025-11-28T08:30:00Z"
}
```

#### GET `/api/v1/users/me/schedules`

Get all schedules for current user (centralized dashboard).

**Response**: `200 OK`
```json
{
  "schedules": [
    {
      "schedule_id": 10,
      "podcast_id": 123,
      "podcast_title": "Tech Daily News",
      "podcast_cover_url": "/api/v1/podcasts/123/cover",
      "cron_expression": "0 8 * * 1",
      "cron_human_readable": "Every Monday at 8:00 AM",
      "is_active": true,
      "pause_reason": null,
      "next_run": "2025-12-02T08:00:00Z",
      "next_run_local": "2025-12-02T03:00:00",
      "last_run": "2025-11-25T08:00:00Z",
      "run_count": 4,
      "last_run_status": "success"
    }
  ],
  "total_count": 3
}
```

### 5.2 Modified Endpoints

#### PATCH `/api/v1/users/me/preferences`

Add timezone field.

**Request Body** (partial update):
```json
{
  "timezone": "America/New_York"
}
```

#### GET `/api/v1/podcasts/{podcast_id}/schedules`

Add new fields to response.

**Response** (modified):
```json
{
  "schedules": [
    {
      "schedule_id": 10,
      "podcast_id": 123,
      "task_type": "scheduled_episode_creation",
      "cron_expression": "0 8 * * 1",
      "cron_human_readable": "Every Monday at 8:00 AM EST",
      "description": "Weekly episode generation",
      "is_active": true,
      "pause_reason": null,
      "consecutive_failures": 0,
      "last_error_message": null,
      "next_run": "2025-12-02T13:00:00Z",
      "next_run_local": "2025-12-02T08:00:00",
      "user_timezone": "America/New_York",
      "last_run": "2025-11-25T13:00:00Z",
      "run_count": 4,
      "created_date": "2025-11-01T10:00:00Z"
    }
  ]
}
```

---

## 6. Frontend Implementation

### 6.1 New Pages

#### `/dashboard/schedules` - Centralized Schedule Dashboard

**Features**:
- List all user's podcast schedules in one view
- Group by podcast or flat list (user toggle)
- Show: podcast cover, title, schedule, next run, status
- Quick actions: pause/resume, generate now
- Filter by status (active, paused, all)
- Notification badge integration

**Components**:
- `ScheduleDashboard.tsx` - Main page component
- `ScheduleCard.tsx` - Individual schedule display
- `ScheduleFilters.tsx` - Status filters
- `ScheduleActions.tsx` - Action buttons

#### `/podcasts/[id]/settings` - Podcast Settings with Schedules Tab

**New Tab**: "Schedules"

**Features**:
- List schedules for this podcast
- Create new schedule
- Edit existing schedules
- View run history
- Pause/resume schedules
- "Generate Now" button
- Status indicators (active, paused with reason)

**Components**:
- `PodcastSettingsLayout.tsx` - Tab layout
- `SchedulesTab.tsx` - Schedules tab content
- `ScheduleForm.tsx` - Create/edit schedule form
- `ScheduleHistoryDrawer.tsx` - Run history slideout
- `ScheduleStatusBadge.tsx` - Status indicator

### 6.2 New Components

#### `NotificationBell.tsx`

**Location**: `frontend/components/notifications/NotificationBell.tsx`

Header notification bell with badge count and dropdown.

```typescript
interface NotificationBellProps {
  className?: string;
}

export function NotificationBell({ className }: NotificationBellProps) {
  const { data: count } = useUnreadNotificationCount();
  const [isOpen, setIsOpen] = useState(false);

  return (
    <Popover open={isOpen} onOpenChange={setIsOpen}>
      <PopoverTrigger>
        <Button variant="ghost" size="icon" className={className}>
          <Bell className="h-5 w-5" />
          {count > 0 && (
            <span className="absolute -top-1 -right-1 h-4 w-4 rounded-full bg-red-500 text-xs text-white flex items-center justify-center">
              {count > 9 ? '9+' : count}
            </span>
          )}
        </Button>
      </PopoverTrigger>
      <PopoverContent>
        <NotificationList onClose={() => setIsOpen(false)} />
      </PopoverContent>
    </Popover>
  );
}
```

#### `TimezoneSelector.tsx`

**Location**: `frontend/components/settings/TimezoneSelector.tsx`

Timezone selection for user preferences.

```typescript
interface TimezoneSelectorProps {
  value: string;
  onChange: (timezone: string) => void;
}

// Uses IANA timezone database
// Groups by region (Americas, Europe, Asia, etc.)
// Shows UTC offset for clarity
```

#### `ScheduleFrequencySelector.tsx`

**Location**: `frontend/components/schedules/ScheduleFrequencySelector.tsx`

Enhanced frequency selector with time and timezone display.

```typescript
interface ScheduleFrequencySelectorProps {
  value: ScheduleConfig;
  onChange: (config: ScheduleConfig) => void;
  userTimezone: string;
}

interface ScheduleConfig {
  frequency: 'daily' | 'weekly' | 'monthly' | 'manual';
  dayOfWeek?: number;  // 1-7 (ISO 8601)
  dayOfMonth?: number; // 1-31
  timeOfDay: string;   // "HH:MM"
}
```

### 6.3 New Hooks

```typescript
// Schedules
function useUserSchedules(): UseQueryResult<UserSchedulesResponse>;
function usePodcastSchedules(podcastId: number): UseQueryResult<PodcastSchedulesResponse>;
function useScheduleHistory(scheduleId: number): UseQueryResult<ScheduleHistoryResponse>;
function useCreateSchedule(): UseMutationResult<...>;
function useUpdateSchedule(): UseMutationResult<...>;
function useDeleteSchedule(): UseMutationResult<...>;
function usePauseSchedule(): UseMutationResult<...>;
function useResumeSchedule(): UseMutationResult<...>;

// Notifications
function useUnreadNotificationCount(): UseQueryResult<number>;
function useNotifications(unreadOnly?: boolean): UseQueryResult<NotificationsResponse>;
function useMarkNotificationsRead(): UseMutationResult<...>;

// Preferences
function useUserTimezone(): string;
function useUpdateTimezone(): UseMutationResult<...>;
```

### 6.4 Design Requirements

Use `frontend-design` skill for:
- Modern, clean UI consistent with existing PodForger design
- Spotify-inspired card layouts for schedules
- Clear status indicators (active = green, paused = yellow/red)
- Responsive design for mobile
- Accessible (WCAG 2.1 AA)
- Dark mode support

---

## 7. Implementation Phases

### Phase 1: Backend Core (2 days)

**Tasks**:
1. Create Alembic migration for new tables and columns
2. Update `db_datamodel.md` with new schemas
3. Implement `scheduled_episode_creation` task
4. Implement RTF-based timing calculation
5. Implement timezone conversion utilities
6. Update `EpisodeSchedulingService` to use new task type
7. Write unit tests for new task and services

**Deliverables**:
- Migration: `xxx_add_schedule_enhancement_tables.py`
- Task: `scheduled_episode_creation` in `episode_tasks.py`
- Service updates: `episode_scheduling_service.py`
- Tests: 80%+ coverage

### Phase 2: Notifications & History (1.5 days)

**Tasks**:
1. Implement `UserNotificationService`
2. Implement `ScheduleRunHistoryService`
3. Create notification API endpoints
4. Create schedule history API endpoints
5. Implement email templates for quota/failure notifications
6. Add auto-pause logic on failure
7. Write integration tests

**Deliverables**:
- Service: `user_notification_service.py`
- Service: `schedule_run_history_service.py`
- API routes: `notifications.py`, `schedule_history.py`
- Email templates: `quota_insufficient.html`, `schedule_paused.html`
- Tests: 80%+ coverage

### Phase 3: Frontend - Podcast Settings Tab (1.5 days)

**Tasks**:
1. Create podcast settings layout with tabs
2. Implement Schedules tab
3. Create schedule CRUD components
4. Implement schedule history drawer
5. Add "Generate Now" functionality
6. Write E2E tests

**Deliverables**:
- Page: `/podcasts/[id]/settings`
- Components: `PodcastSettingsLayout`, `SchedulesTab`, `ScheduleForm`
- E2E tests: schedule management flows

### Phase 4: Frontend - Dashboard & Notifications (1.5 days)

**Tasks**:
1. Create centralized schedule dashboard
2. Implement notification bell component
3. Add timezone selector to user preferences
4. Integrate notification badge in header
5. Write E2E tests

**Deliverables**:
- Page: `/dashboard/schedules`
- Components: `ScheduleDashboard`, `NotificationBell`, `TimezoneSelector`
- E2E tests: dashboard and notification flows

### Phase 5: Testing & Polish (0.5 days)

**Tasks**:
1. End-to-end testing of full scheduling flow
2. Test timezone edge cases (DST transitions)
3. Test failure scenarios and notifications
4. Performance testing with multiple schedules
5. UI polish and accessibility audit

**Deliverables**:
- Comprehensive test coverage
- Performance benchmarks
- Accessibility compliance

---

## 8. Test Strategy

### 8.1 Unit Tests

| Component | Test Cases |
|-----------|------------|
| `scheduled_episode_creation` task | Valid payload, missing podcast, inactive podcast, read_only podcast, insufficient quota, successful creation |
| RTF calculation | Various durations, RTF values, edge cases |
| Timezone conversion | Multiple timezones, DST transitions, edge cases |
| `UserNotificationService` | CRUD operations, unread count, mark as read |
| `ScheduleRunHistoryService` | Log runs, get history, cleanup old records |

### 8.2 Integration Tests

| Flow | Test Cases |
|------|------------|
| Scheduled episode creation | End-to-end from scheduler trigger to episode enqueue |
| Quota verification | Sufficient quota proceeds, insufficient skips with notification |
| Failure handling | Task failure triggers pause and notifications |
| Email notifications | Email sent with correct content for each scenario |

### 8.3 E2E Tests (Playwright)

| Feature | Test Cases |
|---------|------------|
| Podcast Settings > Schedules | Create, edit, delete, pause, resume schedule |
| Schedule Dashboard | View all schedules, filter, quick actions |
| Notifications | Badge count, dropdown, mark as read |
| Generate Now | Manual trigger from schedule page |

---

## 9. Migration Strategy

### 9.1 Data Migration

1. Existing schedules with `task_type='episode_generation'` need migration to `scheduled_episode_creation`
2. Update payload_template to include user_timezone (default: 'UTC')
3. Backfill user_preferences.timezone with 'UTC' default

### 9.2 Rollback Plan

1. Migration includes rollback for all schema changes
2. If issues found, revert to `episode_generation` task type
3. Feature flags not needed (new functionality, backward compatible)

---

## 10. Monitoring & Alerting

### 10.1 New Metrics

- `scheduled_episode_creation_total` - Counter by status (success, skipped_quota, failed)
- `scheduled_episode_creation_duration_seconds` - Histogram
- `schedule_pause_total` - Counter by reason (manual, failure, quota)
- `notification_sent_total` - Counter by type

### 10.2 Alerts

- Schedule consecutive failures > 3: Warning
- Schedule run history cleanup failing: Error
- Notification send failures > 10/hour: Warning

---

## 11. Security Considerations

1. **Authorization**: All schedule endpoints require podcast ownership verification
2. **Rate Limiting**: "Generate Now" button limited to 1 per minute per podcast
3. **Input Validation**: Timezone must be valid IANA timezone
4. **Notification Privacy**: Users can only see their own notifications

---

## 12. Future Enhancements

1. **Webhook Integration**: Notify external systems on schedule events
2. **Schedule Templates**: Pre-defined schedule patterns
3. **Smart Scheduling**: AI-suggested optimal publication times
4. **Bulk Operations**: Pause/resume all schedules at once
5. **Calendar Export**: iCal feed for schedule visibility

---

## 13. Appendix

### A. IANA Timezone List (Common)

```javascript
const COMMON_TIMEZONES = [
  { value: 'UTC', label: 'UTC (Coordinated Universal Time)', offset: '+00:00' },
  { value: 'America/New_York', label: 'Eastern Time (US)', offset: '-05:00' },
  { value: 'America/Chicago', label: 'Central Time (US)', offset: '-06:00' },
  { value: 'America/Denver', label: 'Mountain Time (US)', offset: '-07:00' },
  { value: 'America/Los_Angeles', label: 'Pacific Time (US)', offset: '-08:00' },
  { value: 'America/Sao_Paulo', label: 'Brasilia Time', offset: '-03:00' },
  { value: 'Europe/London', label: 'British Time', offset: '+00:00' },
  { value: 'Europe/Paris', label: 'Central European Time', offset: '+01:00' },
  { value: 'Europe/Berlin', label: 'Central European Time', offset: '+01:00' },
  { value: 'Europe/Moscow', label: 'Moscow Time', offset: '+03:00' },
  { value: 'Asia/Dubai', label: 'Gulf Standard Time', offset: '+04:00' },
  { value: 'Asia/Kolkata', label: 'India Standard Time', offset: '+05:30' },
  { value: 'Asia/Shanghai', label: 'China Standard Time', offset: '+08:00' },
  { value: 'Asia/Tokyo', label: 'Japan Standard Time', offset: '+09:00' },
  { value: 'Australia/Sydney', label: 'Australian Eastern Time', offset: '+11:00' },
  { value: 'Pacific/Auckland', label: 'New Zealand Time', offset: '+13:00' },
];
```

### B. Cron Expression Examples

| Schedule | Cron Expression | Description |
|----------|-----------------|-------------|
| Daily 9 AM | `0 9 * * *` | Every day at 9:00 AM |
| Weekly Monday 9 AM | `0 9 * * 1` | Every Monday at 9:00 AM |
| Weekly Friday 5 PM | `0 17 * * 5` | Every Friday at 5:00 PM |
| Monthly 1st 10 AM | `0 10 1 * *` | First of month at 10:00 AM |
| Every 6 hours | `0 */6 * * *` | Every 6 hours |

### C. Related Documents

- `docs/db_datamodel.md` - Database schema documentation
- `docs/AI_DEVELOPMENT_STRATEGY.md` - Development workflow
- `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md` - Full pipeline workflow
- `backend/app/tasks/episode_tasks.py` - Episode task implementations
- `backend/app/services/episode_scheduling_service.py` - Scheduling service

---

**Document Version**: 1.0
**Approval Status**: Pending
**Next Review**: After implementation complete
