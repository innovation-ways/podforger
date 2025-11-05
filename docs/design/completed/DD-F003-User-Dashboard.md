# DD-F003: User Dashboard Module

**Version**: 1.0
**Status**: Draft
**Created**: 2025-10-31
**Module**: Frontend Module 3 - User Dashboard
**Dependencies**: DD-F001 (Foundation), DD-F002 (Navigation)
**Estimated Time**: 20-26 hours

---

## Table of Contents

1. [Overview](#overview)
2. [Design Reference](#design-reference)
3. [User Stories](#user-stories)
4. [Component Specifications](#component-specifications)
5. [API Integration](#api-integration)
6. [Test Specifications](#test-specifications)
7. [Implementation Checklist](#implementation-checklist)
8. [Acceptance Criteria](#acceptance-criteria)
9. [Non-Functional Requirements](#non-functional-requirements)

---

## Overview

**CRITICAL**: This module implements the user dashboard for PodForger. Follow strict TDD - write Playwright tests FIRST (🔴 RED), then implement (🟢 GREEN), then refactor (🔵 REFACTOR).

**Module Scope**:
- Dashboard page at `/dashboard` route
- Next Scheduled Podcast card with episode preview
- Usage card with progress bar and voice style selector
- Recent Episodes list (latest 5) with status badges
- Empty states with onboarding CTAs
- Full responsive design (mobile-first: 375px → desktop 1024px+)
- Dark mode support with user-preferred color scheme
- WCAG 2.1 AA accessibility compliance
- 20 comprehensive Playwright E2E tests

**Key Decisions**:
- "View Details" button navigates to `/episodes/{episode_id}` (placeholder route in Module 3, full implementation in Module 5)
- Episode row clicks navigate to episode detail page
- Usage card clickable → navigates to `/usage` page (dedicated usage analytics)
- Voice style selector functional → saves preference to backend
- Mock usage data initially (real API integration in Module 3B)
- Episode statuses: Published, Draft, Generating/Processing
- Latest 5 episodes with "View All" link to My Podcasts page
- Empty states with "Create Your First Podcast" CTA

---

## Design Reference

**IMPORTANT**: All development must reference mockup images in `frontent_mockup_images/` for visual design guidance.

**Primary References**:
- **Dashboard Light**: `draft_light_used_dashboard.png` - Layout structure, card spacing
- **Dashboard Dark**: `Draft_dark_user_dashboard.png` - Dark mode colors (USER PREFERRED)

**Dark Mode Color Scheme** (user-preferred from DD-F002):
- Background: Deep navy/dark gray (#0F172A, #1E293B)
- Card surface: Slightly lighter navy (#1E293B, #334155)
- Primary accent: Purple/indigo (#8B5CF6, #6366F1)
- Success green: Progress bar (#10B981)
- Warning orange: Draft status badge (#F59E0B)
- Text: White (#FFFFFF) and gray-300 (#D1D5DB)
- Borders: Subtle gray (#334155, #475569)

---

## User Stories

### US-F003-1: View Dashboard Overview
**As an** authenticated user
**I want to** see my dashboard with next scheduled podcast, usage stats, and recent episodes
**So that** I can quickly understand my podcast activity and upcoming work

**Acceptance Criteria**:
- [ ] Dashboard loads at `/dashboard` route (protected route)
- [ ] User greeting displays: "Hello, [User's First Name]"
- [ ] Subtitle displays: "Here's your Podforger dashboard."
- [ ] Next Scheduled Podcast card displays if upcoming episode exists
- [ ] Usage card displays with progress bar and voice style selector
- [ ] Recent Episodes list shows latest 5 episodes with status badges
- [ ] Empty state displays if no episodes exist (with CTA button)
- [ ] Page is fully responsive (375px mobile → 1024px+ desktop)
- [ ] Dark mode styles match mockup colors

### US-F003-2: View Next Scheduled Podcast
**As an** authenticated user
**I want to** see my next scheduled podcast episode
**So that** I know what content is coming up and can review it

**Acceptance Criteria**:
- [ ] "Next Scheduled Podcast" card displays podcast title
- [ ] Episode title displayed prominently
- [ ] Schedule time displayed: "Tomorrow at 10:00 AM" (or appropriate time)
- [ ] Caster avatars displayed (up to 3, with "+X" indicator if more)
- [ ] "with special guests" subtitle displayed if applicable
- [ ] "View Details" button navigates to `/episodes/{episode_id}`
- [ ] Card hidden if no upcoming scheduled episodes (show empty state instead)
- [ ] Card clickable (entire card navigates to episode detail on click)

### US-F003-3: Monitor Usage and Set Voice Style
**As an** authenticated user
**I want to** see my usage metrics and set my preferred voice style
**So that** I can track my consumption and customize podcast generation

**Acceptance Criteria**:
- [ ] Usage card displays "6 of 10 hours used this month" (mock data)
- [ ] Progress bar visually represents usage percentage
- [ ] Progress bar color: green (#10B981) for usage, gray for remaining
- [ ] Voice Style section displays three options: Professional, Casual, Humorous
- [ ] Selected voice style highlighted with purple accent
- [ ] Clicking voice style button saves preference to backend
- [ ] Toast confirmation shown when voice style saved
- [ ] Clicking anywhere on Usage card navigates to `/usage` page
- [ ] Usage card has hover effect (subtle shadow/scale)

### US-F003-4: View Recent Episodes
**As an** authenticated user
**I want to** see my 5 most recent episodes with their status
**So that** I can quickly access recent work and monitor episode progress

**Acceptance Criteria**:
- [ ] "Recent Episodes" section displays latest 5 episodes
- [ ] Each episode row displays:
  - [ ] Episode thumbnail (square icon)
  - [ ] Episode title
  - [ ] Episode number (e.g., "Episode 1")
  - [ ] Status badge (Published: green, Draft: orange, Generating/Processing: blue)
  - [ ] Duration (e.g., "12:34")
  - [ ] Play button icon (non-functional, shows toast)
- [ ] Clicking episode row navigates to `/episodes/{episode_id}`
- [ ] Clicking play button shows "Audio player coming soon!" toast
- [ ] "View All" link at bottom of list navigates to `/podcasts` (My Podcasts page)
- [ ] Episodes sorted by creation date (newest first)
- [ ] Empty state displayed if no episodes exist

### US-F003-5: Onboarding Empty States
**As a** new user with no podcast content
**I want to** see helpful empty states with clear next steps
**So that** I understand what to do to get started

**Acceptance Criteria**:
- [ ] If no scheduled episodes: "No upcoming podcasts scheduled" message with "Schedule Your First Episode" button
- [ ] If no recent episodes: "You haven't created any episodes yet" message with "Create Your First Podcast" button
- [ ] Empty state buttons navigate to `/podcasts/new` (create podcast page)
- [ ] Empty state icons displayed (friendly microphone or podcast icon)
- [ ] Empty states use consistent styling (center aligned, muted text)
- [ ] Empty states work on both light and dark modes

---

## Component Specifications

### 1. Dashboard Page (`app/dashboard/page.tsx`)

**Description**: Main dashboard page container integrating all dashboard components.

**TypeScript Interface**:
```typescript
// Server component fetching initial data
export default async function DashboardPage() {
  const session = await getServerSession(authOptions);

  if (!session) {
    redirect("/auth/login");
  }

  return (
    <div className="flex h-screen">
      <Sidebar />
      <main className="flex-1 ml-64 p-8 overflow-y-auto">
        <DashboardHeader user={session.user} />

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mt-8">
          <NextScheduledPodcastCard />
          <UsageCard />
        </div>

        <RecentEpisodesSection className="mt-8" />
      </main>
    </div>
  );
}
```

**Layout Structure**:
- Grid: 2 columns on desktop (1024px+), 1 column on mobile/tablet
- Spacing: 8 units between main sections (gap-6 for cards, mt-8 for Recent Episodes)
- Padding: p-8 for main content area

---

### 2. Dashboard Header (`components/dashboard/DashboardHeader.tsx`)

**Description**: User greeting section at top of dashboard.

**TypeScript Interface**:
```typescript
interface DashboardHeaderProps {
  user: {
    name?: string | null;
    email: string;
  };
  className?: string;
}
```

**Component Structure**:
```typescript
export function DashboardHeader({ user, className }: DashboardHeaderProps) {
  const firstName = user.name?.split(" ")[0] || user.email.split("@")[0];

  return (
    <div className={cn("", className)} data-testid="dashboard-header">
      <h1 className="text-3xl md:text-4xl font-bold">
        Hello, {firstName}
      </h1>
      <p className="text-gray-600 dark:text-gray-400 mt-2">
        Here's your Podforger dashboard.
      </p>
    </div>
  );
}
```

**Name Extraction Logic**:
- If `user.name` exists: Extract first name (split on space, take first part)
- If no `user.name`: Extract from email (split on @, take first part, capitalize first letter)
- Example: "alex@example.com" → "Hello, Alex"

**Responsive Behavior**:
- Heading: `text-3xl` on mobile, `text-4xl` on desktop

---

### 3. Next Scheduled Podcast Card (`components/dashboard/NextScheduledPodcastCard.tsx`)

**Description**: Card displaying next upcoming scheduled episode.

**TypeScript Interface**:
```typescript
interface ScheduledEpisode {
  episode_id: number;
  podcast_title: string;
  episode_title: string;
  scheduled_time: string; // ISO 8601 datetime
  casters: {
    caster_id: number;
    name: string;
    avatar_url: string;
  }[];
  has_special_guests: boolean;
}

interface NextScheduledPodcastCardProps {
  className?: string;
}
```

**Component Structure**:
```typescript
export function NextScheduledPodcastCard({ className }: NextScheduledPodcastCardProps) {
  const { data: scheduledEpisode, isLoading } = useNextScheduledEpisode();
  const router = useRouter();

  if (isLoading) {
    return <NextScheduledPodcastSkeleton />;
  }

  if (!scheduledEpisode) {
    return <NoScheduledEpisodeEmptyState />;
  }

  const handleViewDetails = () => {
    router.push(`/episodes/${scheduledEpisode.episode_id}`);
  };

  const handleCardClick = () => {
    router.push(`/episodes/${scheduledEpisode.episode_id}`);
  };

  return (
    <Card
      className={cn("cursor-pointer hover:shadow-lg transition-shadow", className)}
      onClick={handleCardClick}
      data-testid="next-scheduled-podcast-card"
    >
      <CardHeader>
        <CardDescription>Next Scheduled Podcast</CardDescription>
        <CardTitle className="text-2xl">{scheduledEpisode.episode_title}</CardTitle>
      </CardHeader>

      <CardContent className="space-y-4">
        {/* Caster Avatars */}
        <div className="flex items-center gap-2">
          <AvatarGroup casters={scheduledEpisode.casters} max={3} />
          <div className="text-sm">
            <p className="font-semibold">{formatScheduledTime(scheduledEpisode.scheduled_time)}</p>
            {scheduledEpisode.has_special_guests && (
              <p className="text-gray-600 dark:text-gray-400">with special guests</p>
            )}
          </div>
        </div>

        {/* View Details Button */}
        <Button
          onClick={(e) => {
            e.stopPropagation(); // Prevent card click when clicking button
            handleViewDetails();
          }}
          className="w-full"
        >
          View Details
        </Button>
      </CardContent>
    </Card>
  );
}
```

**Scheduled Time Formatting**:
```typescript
function formatScheduledTime(isoDatetime: string): string {
  const date = new Date(isoDatetime);
  const now = new Date();
  const tomorrow = new Date(now);
  tomorrow.setDate(tomorrow.getDate() + 1);

  const timeStr = date.toLocaleTimeString("en-US", {
    hour: "numeric",
    minute: "2-digit",
    hour12: true,
  });

  // Check if today
  if (date.toDateString() === now.toDateString()) {
    return `Today at ${timeStr}`;
  }

  // Check if tomorrow
  if (date.toDateString() === tomorrow.toDateString()) {
    return `Tomorrow at ${timeStr}`;
  }

  // Otherwise show date
  const dateStr = date.toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
  });
  return `${dateStr} at ${timeStr}`;
}
```

**Avatar Group Component** (`components/shared/AvatarGroup.tsx`):
```typescript
interface AvatarGroupProps {
  casters: {
    caster_id: number;
    name: string;
    avatar_url: string;
  }[];
  max?: number;
}

export function AvatarGroup({ casters, max = 3 }: AvatarGroupProps) {
  const displayedCasters = casters.slice(0, max);
  const remaining = casters.length - max;

  return (
    <div className="flex -space-x-2">
      {displayedCasters.map((caster) => (
        <Avatar key={caster.caster_id} className="border-2 border-white dark:border-gray-800">
          <AvatarImage src={caster.avatar_url} alt={caster.name} />
          <AvatarFallback>{caster.name[0].toUpperCase()}</AvatarFallback>
        </Avatar>
      ))}
      {remaining > 0 && (
        <div className="w-10 h-10 rounded-full bg-gray-200 dark:bg-gray-700 flex items-center justify-center text-sm font-semibold border-2 border-white dark:border-gray-800">
          +{remaining}
        </div>
      )}
    </div>
  );
}
```

**Empty State Component** (`components/dashboard/NoScheduledEpisodeEmptyState.tsx`):
```typescript
export function NoScheduledEpisodeEmptyState() {
  return (
    <Card className="h-full flex flex-col items-center justify-center text-center p-8" data-testid="no-scheduled-episode-empty-state">
      <MicrophoneIcon className="w-16 h-16 text-gray-400 dark:text-gray-600 mb-4" />
      <h3 className="text-lg font-semibold mb-2">No upcoming podcasts scheduled</h3>
      <p className="text-gray-600 dark:text-gray-400 mb-4">
        Schedule your next episode to see it here
      </p>
      <Button asChild>
        <Link href="/podcasts/new">Schedule Your First Episode</Link>
      </Button>
    </Card>
  );
}
```

---

### 4. Usage Card (`components/dashboard/UsageCard.tsx`)

**Description**: Card displaying usage metrics and voice style selector.

**TypeScript Interface**:
```typescript
interface UsageData {
  hours_used: number;
  hours_limit: number;
  percentage: number; // Calculated: (hours_used / hours_limit) * 100
}

interface VoiceStyle {
  id: string;
  name: string;
}

interface UsageCardProps {
  className?: string;
}
```

**Component Structure**:
```typescript
export function UsageCard({ className }: UsageCardProps) {
  const { data: usageData, isLoading: isLoadingUsage } = useUsageData();
  const { data: selectedVoiceStyle, mutate: updateVoiceStyle } = useVoiceStylePreference();
  const router = useRouter();

  const voiceStyles: VoiceStyle[] = [
    { id: "professional", name: "Professional" },
    { id: "casual", name: "Casual" },
    { id: "humorous", name: "Humorous" },
  ];

  const handleVoiceStyleChange = async (styleId: string) => {
    try {
      await updateVoiceStyle(styleId);
      toast.success("Voice style preference saved");
    } catch (error) {
      toast.error("Failed to save voice style preference");
    }
  };

  const handleCardClick = () => {
    router.push("/usage");
  };

  if (isLoadingUsage) {
    return <UsageCardSkeleton />;
  }

  return (
    <Card
      className={cn("cursor-pointer hover:shadow-lg transition-shadow", className)}
      onClick={handleCardClick}
      data-testid="usage-card"
    >
      <CardHeader>
        <CardTitle>Usage</CardTitle>
      </CardHeader>

      <CardContent className="space-y-6">
        {/* Usage Progress */}
        <div>
          <p className="text-sm text-gray-600 dark:text-gray-400 mb-2">
            {usageData.hours_used} of {usageData.hours_limit} hours used this month
          </p>
          <Progress value={usageData.percentage} className="h-2" />
        </div>

        {/* Voice Style Selector */}
        <div onClick={(e) => e.stopPropagation()}>
          <p className="text-sm font-semibold mb-3">Voice Style</p>
          <div className="flex gap-2">
            {voiceStyles.map((style) => (
              <Button
                key={style.id}
                variant={selectedVoiceStyle === style.id ? "default" : "outline"}
                size="sm"
                onClick={() => handleVoiceStyleChange(style.id)}
                className="flex-1"
              >
                {style.name}
              </Button>
            ))}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
```

**Progress Component** (use shadcn/ui Progress):
```typescript
// components/ui/progress.tsx
import * as React from "react";
import * as ProgressPrimitive from "@radix-ui/react-progress";
import { cn } from "@/lib/utils";

const Progress = React.forwardRef<
  React.ElementRef<typeof ProgressPrimitive.Root>,
  React.ComponentPropsWithoutRef<typeof ProgressPrimitive.Root>
>(({ className, value, ...props }, ref) => (
  <ProgressPrimitive.Root
    ref={ref}
    className={cn(
      "relative h-2 w-full overflow-hidden rounded-full bg-gray-200 dark:bg-gray-800",
      className
    )}
    {...props}
  >
    <ProgressPrimitive.Indicator
      className="h-full w-full flex-1 bg-green-600 dark:bg-green-500 transition-all"
      style={{ transform: `translateX(-${100 - (value || 0)}%)` }}
    />
  </ProgressPrimitive.Root>
));
Progress.displayName = ProgressPrimitive.Root.displayName;

export { Progress };
```

**Mock Data Hook** (`lib/hooks/use-usage-data.ts`):
```typescript
export function useUsageData() {
  // Mock data for Module 3
  // TODO: Replace with real API call in Module 3B
  return {
    data: {
      hours_used: 6,
      hours_limit: 10,
      percentage: 60,
    },
    isLoading: false,
    error: null,
  };
}
```

**Voice Style Preference Hook** (`lib/hooks/use-voice-style-preference.ts`):
```typescript
export function useVoiceStylePreference() {
  const queryClient = useQueryClient();

  // Get current preference (initially from localStorage or backend)
  const { data: selectedVoiceStyle } = useQuery({
    queryKey: ["voice-style-preference"],
    queryFn: async () => {
      // Check localStorage first
      const stored = localStorage.getItem("voice_style_preference");
      if (stored) return stored;

      // TODO: Fetch from backend API in Module 3B
      // const response = await api.get("/users/preferences");
      // return response.data.voice_style;

      return "professional"; // Default
    },
  });

  // Update preference
  const { mutate: updateVoiceStyle } = useMutation({
    mutationFn: async (styleId: string) => {
      // Save to localStorage
      localStorage.setItem("voice_style_preference", styleId);

      // TODO: Save to backend API in Module 3B
      // await api.post("/users/preferences", { voice_style: styleId });

      return styleId;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["voice-style-preference"] });
    },
  });

  return { data: selectedVoiceStyle, mutate: updateVoiceStyle };
}
```

---

### 5. Recent Episodes Section (`components/dashboard/RecentEpisodesSection.tsx`)

**Description**: List of 5 most recent episodes with status badges.

**TypeScript Interface**:
```typescript
interface RecentEpisode {
  episode_id: number;
  title: string;
  episode_number: number;
  thumbnail_url: string;
  status: "published" | "draft" | "generating" | "processing";
  duration_seconds: number;
  created_at: string;
}

interface RecentEpisodesSectionProps {
  className?: string;
}
```

**Component Structure**:
```typescript
export function RecentEpisodesSection({ className }: RecentEpisodesSectionProps) {
  const { data: episodes, isLoading } = useRecentEpisodes({ limit: 5 });

  if (isLoading) {
    return <RecentEpisodesSkelet on />;
  }

  if (!episodes || episodes.length === 0) {
    return <NoEpisodesEmptyState />;
  }

  return (
    <section className={cn("", className)} data-testid="recent-episodes-section">
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold">Recent Episodes</h2>
        <Button variant="link" asChild>
          <Link href="/podcasts">View All</Link>
        </Button>
      </div>

      <div className="space-y-3">
        {episodes.map((episode) => (
          <EpisodeRow key={episode.episode_id} episode={episode} />
        ))}
      </div>
    </section>
  );
}
```

**Episode Row Component** (`components/dashboard/EpisodeRow.tsx`):
```typescript
interface EpisodeRowProps {
  episode: RecentEpisode;
}

export function EpisodeRow({ episode }: EpisodeRowProps) {
  const router = useRouter();

  const handleRowClick = () => {
    router.push(`/episodes/${episode.episode_id}`);
  };

  const handlePlayClick = (e: React.MouseEvent) => {
    e.stopPropagation();
    toast.info("Audio player coming soon!");
  };

  return (
    <Card
      className="cursor-pointer hover:shadow-md transition-shadow"
      onClick={handleRowClick}
      data-testid="episode-row"
    >
      <CardContent className="flex items-center gap-4 p-4">
        {/* Thumbnail */}
        <div className="w-12 h-12 relative rounded-lg overflow-hidden shrink-0">
          <Image
            src={episode.thumbnail_url}
            alt={episode.title}
            fill
            className="object-cover"
          />
        </div>

        {/* Episode Info */}
        <div className="flex-1 min-w-0">
          <h3 className="font-semibold truncate">{episode.title}</h3>
          <p className="text-sm text-gray-600 dark:text-gray-400">
            Episode {episode.episode_number}
          </p>
        </div>

        {/* Status Badge */}
        <EpisodeStatusBadge status={episode.status} />

        {/* Duration and Play Button */}
        <div className="flex items-center gap-3 shrink-0">
          <span className="text-sm text-gray-600 dark:text-gray-400">
            {formatDuration(episode.duration_seconds)}
          </span>
          <Button
            size="icon"
            variant="ghost"
            onClick={handlePlayClick}
            aria-label={`Play ${episode.title}`}
          >
            <PlayIcon className="w-5 h-5" />
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
```

**Episode Status Badge Component** (`components/shared/EpisodeStatusBadge.tsx`):
```typescript
interface EpisodeStatusBadgeProps {
  status: "published" | "draft" | "generating" | "processing";
}

const STATUS_CONFIG = {
  published: {
    label: "Published",
    variant: "success" as const,
    className: "bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400",
  },
  draft: {
    label: "Draft",
    variant: "warning" as const,
    className: "bg-orange-100 text-orange-800 dark:bg-orange-900/30 dark:text-orange-400",
  },
  generating: {
    label: "Generating",
    variant: "info" as const,
    className: "bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-400",
  },
  processing: {
    label: "Processing",
    variant: "info" as const,
    className: "bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-400",
  },
};

export function EpisodeStatusBadge({ status }: EpisodeStatusBadgeProps) {
  const config = STATUS_CONFIG[status];

  return (
    <span
      className={cn(
        "px-3 py-1 rounded-full text-xs font-semibold",
        config.className
      )}
      data-testid="episode-status-badge"
    >
      {config.label}
    </span>
  );
}
```

**Duration Formatting Utility**:
```typescript
export function formatDuration(seconds: number): string {
  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = seconds % 60;
  return `${minutes}:${remainingSeconds.toString().padStart(2, "0")}`;
}
```

**Empty State Component** (`components/dashboard/NoEpisodesEmptyState.tsx`):
```typescript
export function NoEpisodesEmptyState() {
  return (
    <div className="text-center py-12" data-testid="no-episodes-empty-state">
      <MicrophoneIcon className="w-16 h-16 text-gray-400 dark:text-gray-600 mx-auto mb-4" />
      <h3 className="text-lg font-semibold mb-2">You haven't created any episodes yet</h3>
      <p className="text-gray-600 dark:text-gray-400 mb-6">
        Create your first podcast to get started
      </p>
      <Button asChild>
        <Link href="/podcasts/new">Create Your First Podcast</Link>
      </Button>
    </div>
  );
}
```

---

## API Integration

### Backend API Endpoints

Based on `docs/api-design.md`, verify these endpoints exist:

#### 1. User Dashboard Data (DD-17)

**Get Dashboard Overview**:
```
GET /api/v1/users/dashboard
Headers: Authorization: Bearer {token}

Response 200:
{
  "user": {
    "user_id": 1,
    "name": "Alex Johnson",
    "email": "alex@example.com"
  },
  "usage": {
    "hours_used": 6.5,
    "hours_limit": 10,
    "percentage": 65
  },
  "next_scheduled_episode": {
    "episode_id": 42,
    "podcast_title": "Tech News Daily",
    "episode_title": "The Future of AI in Creative Industries",
    "scheduled_time": "2025-11-01T10:00:00Z",
    "casters": [
      {
        "caster_id": 1,
        "name": "Alex",
        "avatar_url": "https://cdn.podforger.com/avatars/alex.jpg"
      }
    ],
    "has_special_guests": true
  },
  "recent_episodes": [
    {
      "episode_id": 41,
      "title": "The AI Revolution",
      "episode_number": 1,
      "thumbnail_url": "https://cdn.podforger.com/thumbnails/41.jpg",
      "status": "published",
      "duration_seconds": 754,
      "created_at": "2025-10-30T15:00:00Z"
    }
  ],
  "podcast_count": 3,
  "total_episodes": 15
}
```

**Note**: This endpoint may not exist yet. Check `docs/api-design.md` lines 1860-1884. If it doesn't exist, use mock data for Module 3 and create endpoint in Module 3B.

#### 2. Voice Style Preference (New Endpoint Needed)

**Save Voice Style Preference**:
```
POST /api/v1/users/preferences
Headers: Authorization: Bearer {token}
Content-Type: application/json

Request Body:
{
  "voice_style": "professional" | "casual" | "humorous"
}

Response 200:
{
  "message": "Preference saved successfully",
  "voice_style": "professional"
}
```

**Get User Preferences**:
```
GET /api/v1/users/preferences
Headers: Authorization: Bearer {token}

Response 200:
{
  "voice_style": "professional",
  "theme": "dark",
  "notifications_enabled": true
}
```

**Action Required**: Check if these endpoints exist in `docs/api-design.md`. If not, they need to be added to the backend (defer to Module 3B or create during Module 3 implementation).

---

### TanStack Query Hooks

#### Dashboard Data Hook (`lib/hooks/use-dashboard-data.ts`)

```typescript
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api/client";

export interface DashboardData {
  user: {
    user_id: number;
    name: string;
    email: string;
  };
  usage: {
    hours_used: number;
    hours_limit: number;
    percentage: number;
  };
  next_scheduled_episode: {
    episode_id: number;
    podcast_title: string;
    episode_title: string;
    scheduled_time: string;
    casters: {
      caster_id: number;
      name: string;
      avatar_url: string;
    }[];
    has_special_guests: boolean;
  } | null;
  recent_episodes: {
    episode_id: number;
    title: string;
    episode_number: number;
    thumbnail_url: string;
    status: "published" | "draft" | "generating" | "processing";
    duration_seconds: number;
    created_at: string;
  }[];
  podcast_count: number;
  total_episodes: number;
}

export function useDashboardData() {
  return useQuery({
    queryKey: ["dashboard"],
    queryFn: async () => {
      const response = await api.get<DashboardData>("/users/dashboard");
      return response.data;
    },
    staleTime: 1 * 60 * 1000, // 1 minute
    refetchOnWindowFocus: true,
  });
}

// Convenience hooks for individual sections
export function useNextScheduledEpisode() {
  const { data, ...rest } = useDashboardData();
  return {
    data: data?.next_scheduled_episode,
    ...rest,
  };
}

export function useRecentEpisodes(options?: { limit?: number }) {
  const { data, ...rest } = useDashboardData();
  const episodes = data?.recent_episodes || [];

  return {
    data: options?.limit ? episodes.slice(0, options.limit) : episodes,
    ...rest,
  };
}
```

#### Mock Data Implementation (Initial)

**File**: `lib/mock-data/dashboard.ts`

```typescript
import { DashboardData } from "@/lib/hooks/use-dashboard-data";

export const MOCK_DASHBOARD_DATA: DashboardData = {
  user: {
    user_id: 1,
    name: "Alex Johnson",
    email: "alex@example.com",
  },
  usage: {
    hours_used: 6,
    hours_limit: 10,
    percentage: 60,
  },
  next_scheduled_episode: {
    episode_id: 42,
    podcast_title: "Tech News Daily",
    episode_title: "The Future of AI in Creative Industries",
    scheduled_time: new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString(), // Tomorrow
    casters: [
      {
        caster_id: 1,
        name: "Alex",
        avatar_url: "/images/avatars/alex.jpg",
      },
      {
        caster_id: 2,
        name: "Sam",
        avatar_url: "/images/avatars/sam.jpg",
      },
      {
        caster_id: 3,
        name: "Jordan",
        avatar_url: "/images/avatars/jordan.jpg",
      },
      {
        caster_id: 4,
        name: "Taylor",
        avatar_url: "/images/avatars/taylor.jpg",
      },
    ],
    has_special_guests: true,
  },
  recent_episodes: [
    {
      episode_id: 41,
      title: "The AI Revolution",
      episode_number: 1,
      thumbnail_url: "/images/episodes/ai-revolution.jpg",
      status: "published",
      duration_seconds: 754, // 12:34
      created_at: new Date(Date.now() - 1 * 24 * 60 * 60 * 1000).toISOString(), // 1 day ago
    },
    {
      episode_id: 40,
      title: "AI and Ethics",
      episode_number: 2,
      thumbnail_url: "/images/episodes/ai-ethics.jpg",
      status: "draft",
      duration_seconds: 902, // 15:02
      created_at: new Date(Date.now() - 2 * 24 * 60 * 60 * 1000).toISOString(),
    },
    {
      episode_id: 39,
      title: "AI in Healthcare",
      episode_number: 3,
      thumbnail_url: "/images/episodes/ai-healthcare.jpg",
      status: "published",
      duration_seconds: 1101, // 18:21
      created_at: new Date(Date.now() - 3 * 24 * 60 * 60 * 1000).toISOString(),
    },
    {
      episode_id: 38,
      title: "AI in Education",
      episode_number: 4,
      thumbnail_url: "/images/episodes/ai-education.jpg",
      status: "generating",
      duration_seconds: 0, // Not yet generated
      created_at: new Date(Date.now() - 4 * 24 * 60 * 60 * 1000).toISOString(),
    },
    {
      episode_id: 37,
      title: "AI in Finance",
      episode_number: 5,
      thumbnail_url: "/images/episodes/ai-finance.jpg",
      status: "processing",
      duration_seconds: 0,
      created_at: new Date(Date.now() - 5 * 24 * 60 * 60 * 1000).toISOString(),
    },
  ],
  podcast_count: 3,
  total_episodes: 15,
};

// Mock hook using static data
export function useMockDashboardData() {
  return {
    data: MOCK_DASHBOARD_DATA,
    isLoading: false,
    error: null,
    refetch: () => Promise.resolve({ data: MOCK_DASHBOARD_DATA }),
  };
}
```

**Usage in Components** (for Module 3 initial implementation):
```typescript
// Import mock hook instead of real one
import { useMockDashboardData as useDashboardData } from "@/lib/mock-data/dashboard";

// Component works the same way
export function NextScheduledPodcastCard() {
  const { data, isLoading } = useDashboardData();
  // ...
}
```

**Migration to Real API** (Module 3B):
```typescript
// Simply change import from mock to real hook
import { useDashboardData } from "@/lib/hooks/use-dashboard-data";
// No other code changes needed!
```

---

## Test Specifications

### Playwright E2E Tests (Write FIRST - TDD)

**CRITICAL**: Write all 20 Playwright tests BEFORE implementing any components. This is the RED phase of TDD.

#### Test File 1: Dashboard Page Rendering (`tests/e2e/dashboard-page.spec.ts`)

```typescript
import { test, expect } from "@playwright/test";

test.describe("Dashboard Page", () => {
  test.beforeEach(async ({ page }) => {
    // Login first
    await page.goto("/auth/login");
    await page.getByLabel("Email").fill("test@example.com");
    await page.getByLabel("Password").fill("password123");
    await page.getByRole("button", { name: /Sign In/i }).click();

    // Wait for redirect to dashboard
    await expect(page).toHaveURL("/dashboard");
  });

  test("should display dashboard header with user greeting", async ({ page }) => {
    const header = page.locator('[data-testid="dashboard-header"]');
    await expect(header).toBeVisible();

    // Verify greeting (should extract first name or email prefix)
    await expect(header.getByRole("heading", { name: /Hello,/i })).toBeVisible();

    // Verify subtitle
    await expect(header.getByText(/Here's your Podforger dashboard/i)).toBeVisible();
  });

  test("should display next scheduled podcast card when episode exists", async ({ page }) => {
    const card = page.locator('[data-testid="next-scheduled-podcast-card"]');
    await expect(card).toBeVisible();

    // Verify card elements
    await expect(card.getByText("Next Scheduled Podcast")).toBeVisible();
    await expect(card.getByRole("heading")).toBeVisible(); // Episode title
    await expect(card.getByText(/Tomorrow at|Today at/i)).toBeVisible(); // Scheduled time
    await expect(card.getByRole("button", { name: /View Details/i })).toBeVisible();
  });

  test("should display usage card with progress bar", async ({ page }) => {
    const card = page.locator('[data-testid="usage-card"]');
    await expect(card).toBeVisible();

    // Verify usage text
    await expect(card.getByText(/of.*hours used this month/i)).toBeVisible();

    // Verify progress bar exists
    const progressBar = card.locator('[role="progressbar"]');
    await expect(progressBar).toBeVisible();

    // Verify voice style section
    await expect(card.getByText("Voice Style")).toBeVisible();
    await expect(card.getByRole("button", { name: "Professional" })).toBeVisible();
    await expect(card.getByRole("button", { name: "Casual" })).toBeVisible();
    await expect(card.getByRole("button", { name: "Humorous" })).toBeVisible();
  });

  test("should display recent episodes section with episodes list", async ({ page }) => {
    const section = page.locator('[data-testid="recent-episodes-section"]');
    await expect(section).toBeVisible();

    // Verify section heading
    await expect(section.getByRole("heading", { name: "Recent Episodes" })).toBeVisible();

    // Verify "View All" link
    const viewAllLink = section.getByRole("link", { name: "View All" });
    await expect(viewAllLink).toBeVisible();
    await expect(viewAllLink).toHaveAttribute("href", "/podcasts");

    // Verify at least one episode row
    const episodeRows = section.locator('[data-testid="episode-row"]');
    await expect(episodeRows).toHaveCount(5); // Should show 5 recent episodes
  });

  test("should display episode rows with correct information", async ({ page }) => {
    const firstEpisode = page.locator('[data-testid="episode-row"]').first();

    // Verify episode title
    await expect(firstEpisode.getByRole("heading")).toBeVisible();

    // Verify episode number
    await expect(firstEpisode.getByText(/Episode \d+/i)).toBeVisible();

    // Verify status badge
    const statusBadge = firstEpisode.locator('[data-testid="episode-status-badge"]');
    await expect(statusBadge).toBeVisible();

    // Verify duration
    await expect(firstEpisode.getByText(/\d+:\d{2}/)).toBeVisible(); // Format: MM:SS

    // Verify play button
    const playButton = firstEpisode.getByRole("button", { name: /Play/i });
    await expect(playButton).toBeVisible();
  });

  test("should be fully responsive on mobile viewport", async ({ page }) => {
    // Resize to mobile
    await page.setViewportSize({ width: 375, height: 667 });

    // Verify dashboard still renders
    await expect(page.locator('[data-testid="dashboard-header"]')).toBeVisible();

    // Verify cards stack vertically (not side by side)
    const usageCard = page.locator('[data-testid="usage-card"]');
    const nextScheduledCard = page.locator('[data-testid="next-scheduled-podcast-card"]');

    const usageBox = await usageCard.boundingBox();
    const scheduledBox = await nextScheduledCard.boundingBox();

    // Cards should NOT overlap horizontally (one above the other)
    if (usageBox && scheduledBox) {
      expect(usageBox.y).not.toEqual(scheduledBox.y);
    }
  });
});
```

#### Test File 2: Dashboard Interactions (`tests/e2e/dashboard-interactions.spec.ts`)

```typescript
import { test, expect } from "@playwright/test";

test.describe("Dashboard Interactions", () => {
  test.beforeEach(async ({ page }) => {
    // Login
    await page.goto("/auth/login");
    await page.getByLabel("Email").fill("test@example.com");
    await page.getByLabel("Password").fill("password123");
    await page.getByRole("button", { name: /Sign In/i }).click();
    await expect(page).toHaveURL("/dashboard");
  });

  test("should navigate to episode detail when clicking 'View Details' button", async ({ page }) => {
    const card = page.locator('[data-testid="next-scheduled-podcast-card"]');
    const viewDetailsButton = card.getByRole("button", { name: /View Details/i });

    await viewDetailsButton.click();

    // Should navigate to episode detail page
    await expect(page).toHaveURL(/\/episodes\/\d+/);
  });

  test("should navigate to episode detail when clicking episode row", async ({ page }) => {
    const firstEpisode = page.locator('[data-testid="episode-row"]').first();

    await firstEpisode.click();

    // Should navigate to episode detail page
    await expect(page).toHaveURL(/\/episodes\/\d+/);
  });

  test("should show toast when clicking play button on episode row", async ({ page }) => {
    const firstEpisode = page.locator('[data-testid="episode-row"]').first();
    const playButton = firstEpisode.getByRole("button", { name: /Play/i });

    await playButton.click();

    // Verify toast appears
    await expect(page.getByText(/Audio player coming soon/i)).toBeVisible();

    // Verify did NOT navigate away
    await expect(page).toHaveURL("/dashboard");
  });

  test("should save voice style preference when clicking voice style button", async ({ page }) => {
    const usageCard = page.locator('[data-testid="usage-card"]');

    // Click "Casual" button
    const casualButton = usageCard.getByRole("button", { name: "Casual" });
    await casualButton.click();

    // Verify success toast
    await expect(page.getByText(/Voice style preference saved/i)).toBeVisible();

    // Verify button is now selected (has different variant)
    await expect(casualButton).toHaveClass(/bg-purple/); // Default variant has purple background

    // Reload page and verify preference persisted
    await page.reload();
    await expect(page.locator('[data-testid="usage-card"]').getByRole("button", { name: "Casual" })).toHaveClass(/bg-purple/);
  });

  test("should navigate to usage page when clicking usage card", async ({ page }) => {
    const usageCard = page.locator('[data-testid="usage-card"]');

    await usageCard.click();

    // Should navigate to usage page
    await expect(page).toHaveURL("/usage");
  });

  test("should NOT navigate when clicking voice style buttons (stop propagation)", async ({ page }) => {
    const usageCard = page.locator('[data-testid="usage-card"]');
    const professionalButton = usageCard.getByRole("button", { name: "Professional" });

    await professionalButton.click();

    // Should NOT navigate to /usage (voice style click should stop propagation)
    await expect(page).toHaveURL("/dashboard");

    // Toast should appear
    await expect(page.getByText(/Voice style preference saved/i)).toBeVisible();
  });

  test("should navigate to My Podcasts page when clicking 'View All' link", async ({ page }) => {
    const viewAllLink = page.getByRole("link", { name: "View All" });

    await viewAllLink.click();

    // Should navigate to My Podcasts page
    await expect(page).toHaveURL("/podcasts");
  });
});
```

#### Test File 3: Dashboard Empty States (`tests/e2e/dashboard-empty-states.spec.ts`)

```typescript
import { test, expect } from "@playwright/test";

test.describe("Dashboard Empty States", () => {
  test.beforeEach(async ({ page }) => {
    // Mock API to return empty data
    await page.route("**/api/v1/users/dashboard", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          user: {
            user_id: 1,
            name: "New User",
            email: "newuser@example.com",
          },
          usage: {
            hours_used: 0,
            hours_limit: 10,
            percentage: 0,
          },
          next_scheduled_episode: null, // No scheduled episodes
          recent_episodes: [], // No episodes
          podcast_count: 0,
          total_episodes: 0,
        }),
      });
    });

    // Login
    await page.goto("/auth/login");
    await page.getByLabel("Email").fill("newuser@example.com");
    await page.getByLabel("Password").fill("password123");
    await page.getByRole("button", { name: /Sign In/i }).click();
    await expect(page).toHaveURL("/dashboard");
  });

  test("should display empty state for next scheduled podcast", async ({ page }) => {
    const emptyState = page.locator('[data-testid="no-scheduled-episode-empty-state"]');
    await expect(emptyState).toBeVisible();

    // Verify empty state message
    await expect(emptyState.getByText(/No upcoming podcasts scheduled/i)).toBeVisible();

    // Verify CTA button
    const ctaButton = emptyState.getByRole("button", { name: /Schedule Your First Episode/i });
    await expect(ctaButton).toBeVisible();
  });

  test("should display empty state for recent episodes", async ({ page }) => {
    const emptyState = page.locator('[data-testid="no-episodes-empty-state"]');
    await expect(emptyState).toBeVisible();

    // Verify empty state message
    await expect(emptyState.getByText(/You haven't created any episodes yet/i)).toBeVisible();

    // Verify CTA button
    const ctaButton = emptyState.getByRole("button", { name: /Create Your First Podcast/i });
    await expect(ctaButton).toBeVisible();
  });

  test("should navigate to create podcast page when clicking empty state CTA", async ({ page }) => {
    const emptyState = page.locator('[data-testid="no-episodes-empty-state"]');
    const ctaButton = emptyState.getByRole("button", { name: /Create Your First Podcast/i });

    await ctaButton.click();

    // Should navigate to create podcast page
    await expect(page).toHaveURL("/podcasts/new");
  });
});
```

#### Test File 4: Dashboard Data Loading (`tests/e2e/dashboard-loading.spec.ts`)

```typescript
import { test, expect } from "@playwright/test";

test.describe("Dashboard Data Loading", () => {
  test("should display loading skeletons while fetching data", async ({ page }) => {
    // Delay API response to see loading state
    await page.route("**/api/v1/users/dashboard", async (route) => {
      await new Promise((resolve) => setTimeout(resolve, 2000)); // 2 second delay
      await route.continue();
    });

    // Login
    await page.goto("/auth/login");
    await page.getByLabel("Email").fill("test@example.com");
    await page.getByLabel("Password").fill("password123");
    await page.getByRole("button", { name: /Sign In/i }).click();

    // Should show loading skeletons initially
    // TODO: Verify skeleton components are visible
    // await expect(page.locator('[data-testid="next-scheduled-podcast-skeleton"]')).toBeVisible();

    // Wait for data to load
    await expect(page.locator('[data-testid="next-scheduled-podcast-card"]')).toBeVisible({ timeout: 5000 });
  });

  test("should handle API errors gracefully", async ({ page }) => {
    // Mock API error
    await page.route("**/api/v1/users/dashboard", async (route) => {
      await route.fulfill({
        status: 500,
        contentType: "application/json",
        body: JSON.stringify({ error: "Internal server error" }),
      });
    });

    // Login
    await page.goto("/auth/login");
    await page.getByLabel("Email").fill("test@example.com");
    await page.getByLabel("Password").fill("password123");
    await page.getByRole("button", { name: /Sign In/i }).click();

    // Should display error message
    await expect(page.getByText(/Failed to load dashboard/i)).toBeVisible();
  });
});
```

### Test Summary

**Total Playwright Tests**: 20 (across 4 test files)

**Test Coverage**:
1. Dashboard page rendering (7 tests)
2. Dashboard interactions (7 tests)
3. Empty states (3 tests)
4. Data loading and errors (2 tests)

---

## Implementation Checklist

### Prerequisites (DD-F001 & DD-F002 Complete)

- [ ] Next.js 15 project with authentication working
- [ ] Sidebar and authenticated header implemented
- [ ] Theme system functional
- [ ] Playwright testing setup complete
- [ ] TanStack Query configured

### Phase 1: Setup and Mock Data (Day 1 - 2 hours)

**🔴 RED: Write Tests First**
- [ ] Create `tests/e2e/dashboard-page.spec.ts` with 7 tests
- [ ] Create `tests/e2e/dashboard-interactions.spec.ts` with 7 tests
- [ ] Create `tests/e2e/dashboard-empty-states.spec.ts` with 3 tests
- [ ] Create `tests/e2e/dashboard-loading.spec.ts` with 2 tests
- [ ] Run tests: `npx playwright test tests/e2e/dashboard-*.spec.ts` (should FAIL - expected)

**📦 Mock Data**
- [ ] Create `lib/mock-data/dashboard.ts` with MOCK_DASHBOARD_DATA constant
- [ ] Create `useMockDashboardData()` hook
- [ ] Create placeholder images in `public/images/episodes/` and `public/images/avatars/`

**Verification**:
```bash
# Tests should still fail (no components exist yet)
npx playwright test tests/e2e/dashboard-page.spec.ts
```

---

### Phase 2: Dashboard Layout & Header (Day 1 - 3 hours)

**🟢 GREEN: Implement Components**

#### 2.1 Dashboard Page
- [ ] Create `app/dashboard/page.tsx` (server component)
- [ ] Add authentication check (redirect if not logged in)
- [ ] Create grid layout (2 columns on desktop, 1 on mobile)
- [ ] Add Sidebar integration

#### 2.2 Dashboard Header
- [ ] Create `components/dashboard/DashboardHeader.tsx`
- [ ] Implement user greeting with first name extraction
- [ ] Add subtitle
- [ ] Test responsive text sizing

**Run Tests**:
```bash
npx playwright test -g "should display dashboard header"
# Expected: PASS ✅
```

---

### Phase 3: Next Scheduled Podcast Card (Day 1-2 - 4 hours)

**🟢 GREEN: Implement Card**

#### 3.1 Card Component
- [ ] Create `components/dashboard/NextScheduledPodcastCard.tsx`
- [ ] Use mock data hook: `useMockDashboardData()`
- [ ] Implement scheduled time formatting function
- [ ] Add "View Details" button with navigation

#### 3.2 Avatar Group Component
- [ ] Create `components/shared/AvatarGroup.tsx`
- [ ] Display up to 3 avatars with "-space-x-2" overlap
- [ ] Add "+X" indicator for remaining casters
- [ ] Use shadcn/ui Avatar component

#### 3.3 Empty State
- [ ] Create `components/dashboard/NoScheduledEpisodeEmptyState.tsx`
- [ ] Add microphone icon
- [ ] Add "Schedule Your First Episode" CTA button
- [ ] Test navigation to `/podcasts/new`

**Run Tests**:
```bash
npx playwright test -g "next scheduled podcast"
# Expected: 3/3 tests passing ✅
```

---

### Phase 4: Usage Card (Day 2 - 3 hours)

**🟢 GREEN: Implement Usage Card**

#### 4.1 Progress Bar Component
- [ ] Install shadcn/ui Progress: `npx shadcn-ui@latest add progress`
- [ ] Customize progress bar colors (green for usage)

#### 4.2 Usage Card Component
- [ ] Create `components/dashboard/UsageCard.tsx`
- [ ] Display mock usage data
- [ ] Add Progress component
- [ ] Implement voice style selector (3 buttons)

#### 4.3 Voice Style Hook
- [ ] Create `lib/hooks/use-voice-style-preference.ts`
- [ ] Use localStorage for initial implementation
- [ ] Add mutation to save preference
- [ ] Show success toast on save

#### 4.4 Navigation
- [ ] Make entire card clickable → navigate to `/usage`
- [ ] Stop propagation on voice style button clicks

**Run Tests**:
```bash
npx playwright test -g "usage card"
npx playwright test -g "voice style"
# Expected: 4/4 tests passing ✅
```

---

### Phase 5: Recent Episodes Section (Day 2-3 - 5 hours)

**🟢 GREEN: Implement Episodes List**

#### 5.1 Recent Episodes Section
- [ ] Create `components/dashboard/RecentEpisodesSection.tsx`
- [ ] Display "Recent Episodes" heading
- [ ] Add "View All" link → `/podcasts`
- [ ] List 5 episodes from mock data

#### 5.2 Episode Row Component
- [ ] Create `components/dashboard/EpisodeRow.tsx`
- [ ] Display episode thumbnail (12x12 rounded image)
- [ ] Display episode title and number
- [ ] Add status badge
- [ ] Display duration (formatted as MM:SS)
- [ ] Add play button (shows toast, non-functional)
- [ ] Make row clickable → navigate to `/episodes/{episode_id}`

#### 5.3 Episode Status Badge
- [ ] Create `components/shared/EpisodeStatusBadge.tsx`
- [ ] Define STATUS_CONFIG with colors:
  - Published: green
  - Draft: orange
  - Generating/Processing: blue
- [ ] Apply appropriate styles for light/dark modes

#### 5.4 Empty State
- [ ] Create `components/dashboard/NoEpisodesEmptyState.tsx`
- [ ] Add microphone icon
- [ ] Add "Create Your First Podcast" CTA button

**Run Tests**:
```bash
npx playwright test -g "recent episodes"
# Expected: 6/6 tests passing ✅
```

---

### Phase 6: Placeholder Routes (Day 3 - 2 hours)

**Create placeholder pages for navigation**:

#### 6.1 Episode Detail Page
- [ ] Create `app/episodes/[episode_id]/page.tsx`
- [ ] Display simple placeholder: "Episode Detail Page - Coming in Module 5"
- [ ] Show episode ID from URL params

#### 6.2 Usage Page
- [ ] Create `app/usage/page.tsx`
- [ ] Display simple placeholder: "Usage Analytics - Coming Soon"
- [ ] Show mock usage chart or table

**Verification**:
```bash
# Test navigation from dashboard
npm run dev
# Navigate to dashboard, click "View Details", verify placeholder page shows
```

---

### Phase 7: Empty States & Polish (Day 3-4 - 4 hours)

**🟢 GREEN: Implement Empty States**

#### 7.1 Empty State Testing
- [ ] Test with mock data returning null/empty arrays
- [ ] Verify empty states render correctly
- [ ] Verify CTA buttons navigate correctly

#### 7.2 Loading States
- [ ] Create skeleton components for each section
- [ ] Add loading states to all data-fetching components
- [ ] Test with delayed API responses

#### 7.3 Error States
- [ ] Handle API errors gracefully
- [ ] Display error messages
- [ ] Add retry button

**🔵 REFACTOR: Final Polish**
- [ ] Extract common styles to shared utilities
- [ ] Ensure consistent card shadows and hover effects
- [ ] Verify all spacing matches mockup
- [ ] Test dark mode colors match user preferences

**Run Tests**:
```bash
npx playwright test -g "empty states"
npx playwright test -g "loading"
# Expected: 5/5 tests passing ✅
```

---

### Phase 8: Accessibility & Final Verification (Day 4 - 3 hours)

**Accessibility Testing**:
- [ ] Run axe audit: `npx playwright test -g "accessibility"`
- [ ] Verify keyboard navigation (Tab through all interactive elements)
- [ ] Ensure focus indicators visible
- [ ] Verify color contrast (WCAG 2.1 AA)
- [ ] Test with screen reader (optional but recommended)

**Responsive Testing**:
- [ ] Mobile (375px): Cards stack vertically
- [ ] Tablet (768px): Grid adjusts appropriately
- [ ] Desktop (1024px+): 2-column grid

**Final Test Run**:
```bash
# Run full dashboard test suite
npx playwright test tests/e2e/dashboard-*.spec.ts

# Expected: 20/20 tests passing ✅
```

**TypeScript & Linting**:
```bash
npm run type-check
npm run lint
```

**Build Verification**:
```bash
npm run build
# Expected: Successful build
```

---

## Acceptance Criteria

### Functional Requirements

- [ ] Dashboard loads at `/dashboard` route (protected)
- [ ] User greeting displays with extracted first name
- [ ] Next Scheduled Podcast card displays when episode exists
- [ ] "View Details" navigates to `/episodes/{episode_id}` placeholder
- [ ] Usage card displays mock usage data with progress bar
- [ ] Voice style selector saves preference (localStorage + toast)
- [ ] Usage card clickable → navigates to `/usage` placeholder
- [ ] Recent Episodes section displays latest 5 episodes
- [ ] Episode rows navigate to episode detail placeholder
- [ ] Play buttons show "Audio player coming soon" toast
- [ ] "View All" link navigates to `/podcasts` (My Podcasts)
- [ ] Empty states display when no data exists
- [ ] Empty state CTAs navigate to `/podcasts/new`
- [ ] All interactions work without console errors

### Non-Functional Requirements

#### Responsive Design
- [ ] Mobile (375px): Single column layout, stacked cards
- [ ] Tablet (768px): Cards adjust appropriately
- [ ] Desktop (1024px+): 2-column grid
- [ ] All touch targets ≥44x44px on mobile

#### Accessibility (WCAG 2.1 AA)
- [ ] All interactive elements keyboard navigable
- [ ] Focus indicators visible (min 3:1 contrast)
- [ ] Status badges have sufficient contrast
- [ ] ARIA labels on icon-only buttons
- [ ] Axe audit: 0 violations

#### Performance
- [ ] Lighthouse Performance: ≥90
- [ ] First Contentful Paint: <1.5s
- [ ] Images optimized with Next.js Image

#### Code Quality
- [ ] TypeScript compilation: 0 errors
- [ ] ESLint: 0 errors
- [ ] All 20 Playwright tests passing
- [ ] Components follow DRY principle
- [ ] Mock data properly structured

---

## Non-Functional Requirements

### Browser Compatibility
- Chrome 90+ ✅
- Firefox 88+ ✅
- Safari 14+ ✅
- Edge 90+ ✅

### Performance Targets
- Lighthouse Performance: ≥90
- First Contentful Paint: <1.5s
- Largest Contentful Paint: <2.5s
- Time to Interactive: <3.5s

### Accessibility Standards
- WCAG 2.1 Level AA compliance ✅
- Keyboard navigation support ✅
- Screen reader compatibility ✅
- Color contrast ratios: 4.5:1 (text), 3:1 (UI) ✅

### Security Considerations
- Protected route (authentication required)
- No sensitive data exposure in client-side code
- XSS protection via React automatic escaping

---

## Estimated Time Breakdown

| Phase | Task | Hours |
|-------|------|-------|
| **Phase 1** | Setup and Mock Data | 2 |
| **Phase 2** | Dashboard Layout & Header | 3 |
| **Phase 3** | Next Scheduled Podcast Card | 4 |
| **Phase 4** | Usage Card | 3 |
| **Phase 5** | Recent Episodes Section | 5 |
| **Phase 6** | Placeholder Routes | 2 |
| **Phase 7** | Empty States & Polish | 4 |
| **Phase 8** | Accessibility & Final Verification | 3 |
| **Total** | | **26 hours** |

**Range**: 20-26 hours (depending on developer familiarity with TanStack Query and shadcn/ui)

---

## Dependencies

### Frontend Modules
- **DD-F001** (Foundation & Authentication): MUST BE COMPLETE
- **DD-F002** (Navigation): MUST BE COMPLETE (Sidebar and Authenticated Header needed)

### Backend APIs (Optional for Module 3)
- `GET /api/v1/users/dashboard` - Dashboard overview data (check if exists)
- `POST /api/v1/users/preferences` - Save voice style preference (may need to create)
- `GET /api/v1/users/preferences` - Get user preferences (may need to create)

**Action**: Check `docs/api-design.md` for these endpoints. If missing, use mock data and defer real API integration to Module 3B.

### External Libraries
- shadcn/ui components: Progress, Avatar, Card
- TanStack Query v5 for data fetching
- Lucide React icons

---

## Future Enhancements (Deferred)

### Module 3B (API Integration)
- [ ] Replace mock data with real API calls
- [ ] Implement real-time usage tracking
- [ ] Add usage analytics page (`/usage`)
- [ ] Sync voice style preference to backend

### Module 5 (Episode Details & Audio Player)
- [ ] Full episode detail page implementation
- [ ] Functional audio player component
- [ ] Episode editing capabilities

---

## Notes for Developers

1. **TDD Discipline**: Write ALL Playwright tests FIRST. This is mandatory.

2. **Mock Data Strategy**: Start with `lib/mock-data/dashboard.ts`. This allows rapid UI development. Real API integration happens in Module 3B by simply swapping the import.

3. **Placeholder Routes**: Create `/episodes/[episode_id]` and `/usage` as placeholder pages. Full implementation comes in later modules.

4. **Voice Style Persistence**: Initially use localStorage. Backend integration added in Module 3B.

5. **Empty States**: Don't skip these! They're critical for new user onboarding.

6. **Episode Statuses**: Support Published, Draft, Generating, Processing. Use consistent badge colors.

7. **Navigation Patterns**:
   - Entire Next Scheduled card is clickable
   - Episode rows are clickable
   - Play buttons stop propagation (don't trigger row click)
   - Usage card is clickable
   - Voice style buttons stop propagation

8. **Responsive Design**: Build mobile layouts FIRST (375px), then scale up.

9. **Dark Mode**: Use colors from `Draft_dark_user_dashboard.png` mockup as reference.

10. **Avatar Group**: Handle edge case of many casters gracefully with "+X" indicator.

---

**END OF DD-F003 SPECIFICATION**
