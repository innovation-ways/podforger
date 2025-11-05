# DD-F003 Implementation Prompt: User Dashboard Module

**Module**: Frontend Module 3 - User Dashboard
**Estimated Time**: 20-26 hours
**Prerequisites**: DD-F001 (Foundation), DD-F002 (Navigation) MUST BE COMPLETE

---

## Overview

You are implementing **Module 3: User Dashboard** for PodForger, an AI-powered podcast generation platform. This module builds the main dashboard page with scheduled episodes, usage metrics, and recent episodes using **strict TDD with Playwright**.

**CRITICAL TDD Workflow**:
1. **🔴 RED**: Write Playwright test FIRST (test should FAIL)
2. **🟢 GREEN**: Implement minimal code to make test PASS
3. **🔵 REFACTOR**: Clean up code while keeping tests green

---

## Required Reading (READ BEFORE STARTING)

**MANDATORY**: Read these documents in order:

1. **`CLAUDE.md`** - PodForger development philosophy, TDD enforcement
2. **`docs/frontend-architecture.md`** - Frontend tech stack, project structure
3. **`docs/design/DD-F003-User-Dashboard.md`** - Complete specification (YOUR BLUEPRINT)
4. **Mockup Images** in `frontent_mockup_images/`:
   - `draft_light_used_dashboard.png` - Dashboard layout structure
   - `Draft_dark_user_dashboard.png` - Dark mode colors (USE THIS)

**Dark Mode Color Reference**:
- Background: `bg-slate-900` (#0F172A)
- Card surface: `bg-slate-800` (#1E293B)
- Primary accent: `bg-purple-500` (#8B5CF6)
- Success green: `bg-green-600` (progress bar)
- Text: `text-white`, `text-gray-300`

---

## Project Context

**Current State**:
- DD-F001 complete: Authentication, theme system working
- DD-F002 complete: Sidebar and authenticated header functional
- NextAuth.js authentication working
- Playwright testing setup complete

**What You're Building**:
- Dashboard page at `/dashboard` route
- Next Scheduled Podcast card with episode preview and caster avatars
- Usage card with progress bar and voice style selector
- Recent Episodes list (latest 5) with status badges
- Empty states with onboarding CTAs
- Full responsive design (mobile 375px → desktop 1024px+)
- 20 comprehensive Playwright tests

---

## Implementation Phases

### Phase 1: Setup and Mock Data (Day 1 - 2 hours)

#### 🔴 RED: Write Dashboard Tests FIRST

**File**: `tests/e2e/dashboard-page.spec.ts`

Copy complete test specification from DD-F003, lines 597-752 (shortened for brevity, see full file for all 7 tests):

```typescript
import { test, expect } from "@playwright/test";

test.describe("Dashboard Page", () => {
  test.beforeEach(async ({ page }) => {
    // Login first
    await page.goto("/auth/login");
    await page.getByLabel("Email").fill("test@example.com");
    await page.getByLabel("Password").fill("password123");
    await page.getByRole("button", { name: /Sign In/i }).click();
    await expect(page).toHaveURL("/dashboard");
  });

  test("should display dashboard header with user greeting", async ({ page }) => {
    const header = page.locator('[data-testid="dashboard-header"]');
    await expect(header).toBeVisible();
    await expect(header.getByRole("heading", { name: /Hello,/i })).toBeVisible();
    await expect(header.getByText(/Here's your Podforger dashboard/i)).toBeVisible();
  });

  test("should display next scheduled podcast card when episode exists", async ({ page }) => {
    const card = page.locator('[data-testid="next-scheduled-podcast-card"]');
    await expect(card).toBeVisible();
    await expect(card.getByText("Next Scheduled Podcast")).toBeVisible();
    await expect(card.getByRole("heading")).toBeVisible();
    await expect(card.getByText(/Tomorrow at|Today at/i)).toBeVisible();
    await expect(card.getByRole("button", { name: /View Details/i })).toBeVisible();
  });

  test("should display usage card with progress bar", async ({ page }) => {
    const card = page.locator('[data-testid="usage-card"]');
    await expect(card).toBeVisible();
    await expect(card.getByText(/of.*hours used this month/i)).toBeVisible();
    const progressBar = card.locator('[role="progressbar"]');
    await expect(progressBar).toBeVisible();
    await expect(card.getByText("Voice Style")).toBeVisible();
    await expect(card.getByRole("button", { name: "Professional" })).toBeVisible();
  });

  test("should display recent episodes section with episodes list", async ({ page }) => {
    const section = page.locator('[data-testid="recent-episodes-section"]');
    await expect(section).toBeVisible();
    await expect(section.getByRole("heading", { name: "Recent Episodes" })).toBeVisible();
    const viewAllLink = section.getByRole("link", { name: "View All" });
    await expect(viewAllLink).toBeVisible();
    const episodeRows = section.locator('[data-testid="episode-row"]');
    await expect(episodeRows).toHaveCount(5);
  });

  // ... (additional tests - see DD-F003 for complete specification)
});
```

**File**: `tests/e2e/dashboard-interactions.spec.ts`

Copy tests from DD-F003, lines 754-880 (7 interaction tests).

**File**: `tests/e2e/dashboard-empty-states.spec.ts`

Copy tests from DD-F003, lines 882-951 (3 empty state tests).

**File**: `tests/e2e/dashboard-loading.spec.ts`

Copy tests from DD-F003, lines 953-992 (2 loading tests).

**Run tests** (should FAIL - EXPECTED):
```bash
npx playwright test tests/e2e/dashboard-*.spec.ts
# Expected: All 20 tests fail (components don't exist yet)
```

---

#### 📦 Create Mock Data

**File**: `lib/mock-data/dashboard.ts`

Copy complete mock data from DD-F003, lines 470-595 (shortened for brevity):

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
    scheduled_time: new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString(),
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
      duration_seconds: 754,
      created_at: new Date(Date.now() - 1 * 24 * 60 * 60 * 1000).toISOString(),
    },
    {
      episode_id: 40,
      title: "AI and Ethics",
      episode_number: 2,
      thumbnail_url: "/images/episodes/ai-ethics.jpg",
      status: "draft",
      duration_seconds: 902,
      created_at: new Date(Date.now() - 2 * 24 * 60 * 60 * 1000).toISOString(),
    },
    {
      episode_id: 39,
      title: "AI in Healthcare",
      episode_number: 3,
      thumbnail_url: "/images/episodes/ai-healthcare.jpg",
      status: "published",
      duration_seconds: 1101,
      created_at: new Date(Date.now() - 3 * 24 * 60 * 60 * 1000).toISOString(),
    },
    {
      episode_id: 38,
      title: "AI in Education",
      episode_number: 4,
      thumbnail_url: "/images/episodes/ai-education.jpg",
      status: "generating",
      duration_seconds: 0,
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

**Create Placeholder Images**:
```bash
mkdir -p public/images/avatars
mkdir -p public/images/episodes
# Add placeholder images or use placeholder service
```

**Verification**:
```bash
# Tests should still fail (no components yet)
npx playwright test tests/e2e/dashboard-page.spec.ts
```

---

### Phase 2: Dashboard Layout & Header (Day 1 - 3 hours)

#### 🟢 GREEN: Implement Dashboard Page

**File**: `app/dashboard/page.tsx`

```typescript
import { getServerSession } from "next-auth";
import { redirect } from "next/navigation";
import { authOptions } from "@/lib/auth";
import { DashboardHeader } from "@/components/dashboard/DashboardHeader";
import { NextScheduledPodcastCard } from "@/components/dashboard/NextScheduledPodcastCard";
import { UsageCard } from "@/components/dashboard/UsageCard";
import { RecentEpisodesSection } from "@/components/dashboard/RecentEpisodesSection";

export default async function DashboardPage() {
  const session = await getServerSession(authOptions);

  if (!session) {
    redirect("/auth/login");
  }

  return (
    <div className="p-8">
      <DashboardHeader user={session.user} />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mt-8">
        <NextScheduledPodcastCard />
        <UsageCard />
      </div>

      <RecentEpisodesSection className="mt-8" />
    </div>
  );
}
```

**Note**: Sidebar should already exist from DD-F002. If layout wrapping is needed:

**File**: `app/dashboard/layout.tsx`

```typescript
import { Sidebar } from "@/components/layout/Sidebar";

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-screen">
      <Sidebar />
      <main className="flex-1 ml-64 overflow-y-auto">{children}</main>
    </div>
  );
}
```

---

#### 🟢 GREEN: Implement Dashboard Header

**File**: `components/dashboard/DashboardHeader.tsx`

```typescript
import { cn } from "@/lib/utils";

interface DashboardHeaderProps {
  user: {
    name?: string | null;
    email: string;
  };
  className?: string;
}

export function DashboardHeader({ user, className }: DashboardHeaderProps) {
  // Extract first name from user.name or email
  const firstName = user.name?.split(" ")[0] || user.email.split("@")[0];
  // Capitalize first letter if from email
  const displayName = user.name
    ? firstName
    : firstName.charAt(0).toUpperCase() + firstName.slice(1);

  return (
    <div className={cn("", className)} data-testid="dashboard-header">
      <h1 className="text-3xl md:text-4xl font-bold">Hello, {displayName}</h1>
      <p className="text-gray-600 dark:text-gray-400 mt-2">
        Here's your Podforger dashboard.
      </p>
    </div>
  );
}
```

**Run Test**:
```bash
npx playwright test -g "should display dashboard header"
# Expected: PASS ✅
```

---

### Phase 3: Next Scheduled Podcast Card (Day 1-2 - 4 hours)

#### 🟢 GREEN: Install Progress Component

```bash
npx shadcn-ui@latest add progress
```

#### 🟢 GREEN: Create Avatar Group Component

**File**: `components/shared/AvatarGroup.tsx`

```typescript
import { Avatar, AvatarImage, AvatarFallback } from "@/components/ui/avatar";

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
        <Avatar
          key={caster.caster_id}
          className="border-2 border-white dark:border-gray-800"
        >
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

---

#### 🟢 GREEN: Create Scheduled Time Formatting Utility

**File**: `lib/utils/date.ts`

```typescript
export function formatScheduledTime(isoDatetime: string): string {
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

---

#### 🟢 GREEN: Create Next Scheduled Podcast Card

**File**: `components/dashboard/NextScheduledPodcastCard.tsx`

```typescript
"use client";

import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { useRouter } from "next/navigation";
import { cn } from "@/lib/utils";
import { AvatarGroup } from "@/components/shared/AvatarGroup";
import { formatScheduledTime } from "@/lib/utils/date";
import { useMockDashboardData } from "@/lib/mock-data/dashboard";
import { NoScheduledEpisodeEmptyState } from "./NoScheduledEpisodeEmptyState";

interface NextScheduledPodcastCardProps {
  className?: string;
}

export function NextScheduledPodcastCard({ className }: NextScheduledPodcastCardProps) {
  const { data, isLoading } = useMockDashboardData();
  const router = useRouter();

  if (isLoading) {
    return <div>Loading...</div>; // TODO: Add skeleton
  }

  const scheduledEpisode = data?.next_scheduled_episode;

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
            <p className="font-semibold">
              {formatScheduledTime(scheduledEpisode.scheduled_time)}
            </p>
            {scheduledEpisode.has_special_guests && (
              <p className="text-gray-600 dark:text-gray-400">with special guests</p>
            )}
          </div>
        </div>

        {/* View Details Button */}
        <Button
          onClick={(e) => {
            e.stopPropagation();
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

---

#### 🟢 GREEN: Create Empty State

**File**: `components/dashboard/NoScheduledEpisodeEmptyState.tsx`

```typescript
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { MicrophoneIcon } from "lucide-react";
import Link from "next/link";

export function NoScheduledEpisodeEmptyState() {
  return (
    <Card
      className="h-full flex flex-col items-center justify-center text-center p-8"
      data-testid="no-scheduled-episode-empty-state"
    >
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

**Run Tests**:
```bash
npx playwright test -g "next scheduled podcast"
# Expected: 2/2 tests passing ✅
```

---

### Phase 4: Usage Card (Day 2 - 3 hours)

#### 🟢 GREEN: Create Voice Style Hook

**File**: `lib/hooks/use-voice-style-preference.ts`

```typescript
"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";

export function useVoiceStylePreference() {
  const queryClient = useQueryClient();

  // Get current preference
  const { data: selectedVoiceStyle } = useQuery({
    queryKey: ["voice-style-preference"],
    queryFn: async () => {
      // Check localStorage
      if (typeof window !== "undefined") {
        const stored = localStorage.getItem("voice_style_preference");
        if (stored) return stored;
      }
      return "professional"; // Default
    },
  });

  // Update preference
  const { mutate: updateVoiceStyle, isPending } = useMutation({
    mutationFn: async (styleId: string) => {
      // Save to localStorage
      if (typeof window !== "undefined") {
        localStorage.setItem("voice_style_preference", styleId);
      }
      return styleId;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["voice-style-preference"] });
    },
  });

  return { data: selectedVoiceStyle, mutate: updateVoiceStyle, isPending };
}
```

---

#### 🟢 GREEN: Create Usage Card

**File**: `components/dashboard/UsageCard.tsx`

```typescript
"use client";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { useRouter } from "next/navigation";
import { cn } from "@/lib/utils";
import { toast } from "sonner";
import { useMockDashboardData } from "@/lib/mock-data/dashboard";
import { useVoiceStylePreference } from "@/lib/hooks/use-voice-style-preference";

interface VoiceStyle {
  id: string;
  name: string;
}

const VOICE_STYLES: VoiceStyle[] = [
  { id: "professional", name: "Professional" },
  { id: "casual", name: "Casual" },
  { id: "humorous", name: "Humorous" },
];

interface UsageCardProps {
  className?: string;
}

export function UsageCard({ className }: UsageCardProps) {
  const { data } = useMockDashboardData();
  const { data: selectedVoiceStyle, mutate: updateVoiceStyle } = useVoiceStylePreference();
  const router = useRouter();

  const usageData = data?.usage;

  const handleVoiceStyleChange = async (styleId: string) => {
    updateVoiceStyle(styleId);
    toast.success("Voice style preference saved");
  };

  const handleCardClick = () => {
    router.push("/usage");
  };

  if (!usageData) {
    return null;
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
            {VOICE_STYLES.map((style) => (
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

**Run Tests**:
```bash
npx playwright test -g "usage card"
npx playwright test -g "voice style"
# Expected: 4/4 tests passing ✅
```

---

### Phase 5: Recent Episodes Section (Day 2-3 - 5 hours)

#### 🟢 GREEN: Create Duration Formatting Utility

**File**: `lib/utils/format.ts`

```typescript
export function formatDuration(seconds: number): string {
  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = seconds % 60;
  return `${minutes}:${remainingSeconds.toString().padStart(2, "0")}`;
}
```

---

#### 🟢 GREEN: Create Episode Status Badge

**File**: `components/shared/EpisodeStatusBadge.tsx`

```typescript
import { cn } from "@/lib/utils";

interface EpisodeStatusBadgeProps {
  status: "published" | "draft" | "generating" | "processing";
}

const STATUS_CONFIG = {
  published: {
    label: "Published",
    className: "bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400",
  },
  draft: {
    label: "Draft",
    className: "bg-orange-100 text-orange-800 dark:bg-orange-900/30 dark:text-orange-400",
  },
  generating: {
    label: "Generating",
    className: "bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-400",
  },
  processing: {
    label: "Processing",
    className: "bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-400",
  },
};

export function EpisodeStatusBadge({ status }: EpisodeStatusBadgeProps) {
  const config = STATUS_CONFIG[status];

  return (
    <span
      className={cn("px-3 py-1 rounded-full text-xs font-semibold", config.className)}
      data-testid="episode-status-badge"
    >
      {config.label}
    </span>
  );
}
```

---

#### 🟢 GREEN: Create Episode Row Component

**File**: `components/dashboard/EpisodeRow.tsx`

```typescript
"use client";

import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import Image from "next/image";
import { PlayIcon } from "lucide-react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { EpisodeStatusBadge } from "@/components/shared/EpisodeStatusBadge";
import { formatDuration } from "@/lib/utils/format";

interface RecentEpisode {
  episode_id: number;
  title: string;
  episode_number: number;
  thumbnail_url: string;
  status: "published" | "draft" | "generating" | "processing";
  duration_seconds: number;
  created_at: string;
}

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

---

#### 🟢 GREEN: Create Recent Episodes Section

**File**: `components/dashboard/RecentEpisodesSection.tsx`

```typescript
"use client";

import { Button } from "@/components/ui/button";
import Link from "next/link";
import { cn } from "@/lib/utils";
import { useMockDashboardData } from "@/lib/mock-data/dashboard";
import { EpisodeRow } from "./EpisodeRow";
import { NoEpisodesEmptyState } from "./NoEpisodesEmptyState";

interface RecentEpisodesSectionProps {
  className?: string;
}

export function RecentEpisodesSection({ className }: RecentEpisodesSectionProps) {
  const { data, isLoading } = useMockDashboardData();

  if (isLoading) {
    return <div>Loading...</div>; // TODO: Add skeleton
  }

  const episodes = data?.recent_episodes?.slice(0, 5) || [];

  if (episodes.length === 0) {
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

---

#### 🟢 GREEN: Create No Episodes Empty State

**File**: `components/dashboard/NoEpisodesEmptyState.tsx`

```typescript
import { Button } from "@/components/ui/button";
import { MicrophoneIcon } from "lucide-react";
import Link from "next/link";

export function NoEpisodesEmptyState() {
  return (
    <div className="text-center py-12" data-testid="no-episodes-empty-state">
      <MicrophoneIcon className="w-16 h-16 text-gray-400 dark:text-gray-600 mx-auto mb-4" />
      <h3 className="text-lg font-semibold mb-2">
        You haven't created any episodes yet
      </h3>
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

**Run Tests**:
```bash
npx playwright test -g "recent episodes"
# Expected: 6/6 tests passing ✅
```

---

### Phase 6: Placeholder Routes (Day 3 - 2 hours)

#### Create Episode Detail Placeholder

**File**: `app/episodes/[episode_id]/page.tsx`

```typescript
import { notFound } from "next/navigation";

interface EpisodeDetailPageProps {
  params: {
    episode_id: string;
  };
}

export default function EpisodeDetailPage({ params }: EpisodeDetailPageProps) {
  const episodeId = parseInt(params.episode_id);

  if (isNaN(episodeId)) {
    notFound();
  }

  return (
    <div className="p-8">
      <div className="max-w-4xl mx-auto text-center py-12">
        <h1 className="text-3xl font-bold mb-4">Episode Detail Page</h1>
        <p className="text-gray-600 dark:text-gray-400 mb-2">
          Episode ID: {episodeId}
        </p>
        <p className="text-lg text-gray-600 dark:text-gray-400">
          Full episode details coming in Module 5
        </p>
      </div>
    </div>
  );
}
```

---

#### Create Usage Page Placeholder

**File**: `app/usage/page.tsx`

```typescript
export default function UsagePage() {
  return (
    <div className="p-8">
      <div className="max-w-4xl mx-auto text-center py-12">
        <h1 className="text-3xl font-bold mb-4">Usage Analytics</h1>
        <p className="text-lg text-gray-600 dark:text-gray-400">
          Detailed usage analytics coming soon
        </p>
      </div>
    </div>
  );
}
```

**Verification**:
```bash
# Start dev server
npm run dev

# Navigate to dashboard, click "View Details" on scheduled episode
# Verify placeholder page shows
# Click usage card
# Verify usage page shows
```

---

### Phase 7: Empty States & Loading (Day 3-4 - 4 hours)

#### Test Empty States

Modify `lib/mock-data/dashboard.ts` temporarily to return empty data:

```typescript
// For testing empty states
export const MOCK_EMPTY_DASHBOARD_DATA: DashboardData = {
  ...MOCK_DASHBOARD_DATA,
  next_scheduled_episode: null,
  recent_episodes: [],
};
```

Use this in components to verify empty states render correctly.

**Run Tests**:
```bash
npx playwright test tests/e2e/dashboard-empty-states.spec.ts
# Expected: 3/3 tests passing ✅
```

---

### Phase 8: Final Verification (Day 4 - 3 hours)

#### Run Full Test Suite

```bash
npx playwright test tests/e2e/dashboard-*.spec.ts
# Expected: 20/20 tests passing ✅
```

#### TypeScript & Linting

```bash
npm run type-check
npm run lint
```

#### Build Verification

```bash
npm run build
# Expected: Successful build
```

#### Accessibility Check

```bash
# Run axe audit (if implemented in tests)
npx playwright test tests/e2e/accessibility.spec.ts
```

---

## Success Criteria

**Before Marking Module 3 Complete**:

### Functional Requirements
- [ ] All 20 Playwright tests passing
- [ ] Dashboard loads at `/dashboard` (protected route)
- [ ] User greeting displays correctly
- [ ] Next Scheduled Podcast card functional
- [ ] Usage card with progress bar and voice style selector
- [ ] Recent Episodes list displays 5 episodes
- [ ] All navigation works (episode details, usage page, podcasts page)
- [ ] Empty states display correctly
- [ ] Voice style preference saves and persists

### Non-Functional Requirements
- [ ] TypeScript compilation: 0 errors
- [ ] ESLint: 0 errors
- [ ] Responsive design works (375px-1920px)
- [ ] Dark mode colors match mockup
- [ ] Keyboard navigation functional
- [ ] No console errors

---

## Deliverables

1. **Code**:
   - [ ] Dashboard page and layout
   - [ ] 5 dashboard-specific components
   - [ ] 2 shared components (AvatarGroup, EpisodeStatusBadge)
   - [ ] Mock data and hooks
   - [ ] 2 placeholder pages

2. **Tests**:
   - [ ] 4 Playwright test files with 20 test cases
   - [ ] All tests passing

3. **Documentation**:
   - [ ] Update `docs/frontend-architecture.md` (mark Module 3 complete)

---

## Common Issues & Solutions

**Issue**: Tests fail with "Cannot find module"
**Solution**: Ensure all imports use correct paths with `@/` alias

**Issue**: Progress bar doesn't show
**Solution**: Install shadcn/ui Progress component: `npx shadcn-ui@latest add progress`

**Issue**: Voice style doesn't persist
**Solution**: Check localStorage access in hook (client-side only)

**Issue**: Empty states don't show
**Solution**: Verify mock data can return null/empty arrays for testing

**Issue**: Dark mode colors don't match mockup
**Solution**: Use Tailwind classes: `bg-slate-900`, `bg-slate-800`, not generic `bg-gray`

---

## Next Steps (After Module 3 Complete)

1. **Code Review**: Request AI code reviewer to run DD-F003-Code-Review-Prompt.md
2. **Module 3B (Optional)**: Replace mock data with real API integration
3. **Module 4**: Podcast Management & CRUD implementation

---

**GOOD LUCK! Follow TDD discipline and you'll succeed!** 🚀
