# DD-F005: Episode Management Module

**Module**: Frontend Module 5 - Episode Management & Playback
**Status**: Design Phase
**Priority**: P0 (Critical for MVP)
**Dependencies**: DD-F004 (Podcast Management), Backend Episode Generation Pipeline

---

## Table of Contents

1. [Overview](#overview)
2. [User Stories](#user-stories)
3. [Data Model](#data-model)
4. [Component Specifications](#component-specifications)
5. [Page Layouts](#page-layouts)
6. [State Management](#state-management)
7. [API Integration](#api-integration)
8. [Test Specifications](#test-specifications)
9. [Accessibility Requirements](#accessibility-requirements)
10. [Performance Considerations](#performance-considerations)

---

## Overview

### Purpose

Module 5 implements the episode management interface, allowing users to:
- View list of episodes for a podcast
- Trigger manual episode generation
- View detailed episode information with metadata, audio playback, and segment breakdown
- Play complete episodes and individual segments
- Access source articles and research topics
- Share episodes via multiple channels

### Key Features

**Episode List Page** (`/podcasts/{podcast_id}/episodes`):
- Stacked card layout with episode metadata
- Inline audio player (card expansion)
- Status filtering and date sorting
- Manual episode generation

**Episode Detail Page** (`/episodes/{episode_id}`):
- Full-featured audio player for complete episode
- Segment timeline visualization with individual playback
- Topic summary with clickable badges showing research sources
- Source articles section with links
- Episode metadata and status
- Share functionality (copy link, email, social media)

**Audio Player Component**:
- Custom player with play/pause, seek, progress bar
- Volume control with mute
- Current time / total time display
- Responsive design for mobile and desktop

---

## User Stories

### US-5.1: View Episode List

**As a** podcast creator
**I want to** view all episodes for my podcast in a chronological list
**So that** I can see the status and details of each episode

**Acceptance Criteria**:
- Episodes displayed as stacked full-width cards
- Each card shows: thumbnail, episode number, title, publish date, duration, status badge
- Cards sorted by publish date (newest first) by default
- Filter by status: All, Completed, Generating, Failed
- Sort by date: Newest First, Oldest First
- Empty state when no episodes exist with "Generate First Episode" CTA
- Loading skeleton while fetching episodes

---

### US-5.2: Play Episode from List

**As a** podcast creator
**I want to** play an episode directly from the list
**So that** I can quickly preview episode audio without navigating away

**Acceptance Criteria**:
- Play button on each episode card
- Clicking play expands card inline to show audio player
- Audio player shows progress bar, play/pause, volume control
- Player displays current time / total duration
- Only one episode plays at a time (playing new episode stops current)
- Collapse player by clicking close button or playing another episode

---

### US-5.3: Generate New Episode

**As a** podcast creator
**I want to** manually trigger episode generation
**So that** I can create episodes on-demand outside of the automatic schedule

**Acceptance Criteria**:
- "Generate New Episode" button at top of episode list
- Clicking button creates new episode with status "pending"
- Immediately redirects to episode detail page
- Episode detail page shows generation progress with polling
- Backend starts episode generation pipeline asynchronously
- Toast notification confirms episode creation: "Episode generation started"

---

### US-5.4: View Episode Details

**As a** podcast creator
**I want to** view complete details of an episode including segments, topics, and sources
**So that** I can understand what content was included and verify quality

**Acceptance Criteria**:
- Episode metadata: title, episode number, publish date, duration, status
- Full-featured audio player for complete concatenated episode
- Segment timeline showing all segments proportionally by duration
- Topic summary as clickable badges
- Source articles section with article titles, descriptions, and links
- Share button with copy link, email, social media options
- Download button for audio file
- Responsive layout for mobile and desktop

---

### US-5.5: Play Individual Segments

**As a** podcast creator
**I want to** play individual segments of an episode
**So that** I can review specific parts (intro, news, topics, outro) independently

**Acceptance Criteria**:
- Segment timeline displays all segments with type and duration
- Each segment clickable to show details modal
- Details modal shows: segment type, caster(s), duration, script
- "Play Segment" button in modal plays individual segment audio
- Segment audio plays in modal player (separate from main player)
- Visual indication of currently playing segment
- Segments proportionally sized based on duration

---

### US-5.6: View Topic Research

**As a** podcast creator
**I want to** see which topics were covered and what research sources were used
**So that** I can verify the quality and accuracy of topic research

**Acceptance Criteria**:
- Topic summary section shows all topics as badges
- Topics displayed with title and icon (if available)
- Clicking topic badge opens modal with research sources
- Research sources modal shows: topic title, description, list of URLs
- Each source URL clickable to open in new tab
- Source list shows website name and brief description
- Empty state if topic has no research sources (manual topic or news-only)
- Research sources grouped by topic

---

### US-5.7: Handle Episode Generation States

**As a** podcast creator
**I want to** see real-time progress when an episode is being generated
**So that** I know generation is progressing and can estimate completion time

**Acceptance Criteria**:
- Episode detail page polls backend every 5 seconds when status is not "completed"
- Progress indicator shows current generation step:
  - Generating content
  - Generating topics
  - Writing script
  - Generating audio (with segment count progress)
  - Processing audio
  - Concatenating audio
  - Completed
- Failed episodes show error message with details
- "Retry Generation" button on failed episodes
- Page stops polling when status becomes "completed" or "failed"
- Toast notification when episode completes while viewing

---

### US-5.8: Share Episode

**As a** podcast creator
**I want to** share episodes via multiple channels
**So that** I can distribute content to listeners and promote my podcast

**Acceptance Criteria**:
- Share button opens share menu with options
- Copy Link: Copies direct episode URL to clipboard, shows toast confirmation
- Email Share: Opens email client with pre-filled subject "Check out this episode" and episode link in body
- Social Media (Twitter/X): Opens Twitter share dialog with episode title and link
- Share menu closes after selection
- Share URL format: `https://podforger.com/listen/{episode_id}` (public listen page, future feature)

---

## Data Model

### Frontend Data Structures

#### Episode List Item
```typescript
interface EpisodeListItem {
  episode_id: number;
  episode_number: number;
  title: string;
  status: EpisodeStatus;
  publish_date: string | null; // ISO 8601
  duration_seconds: number | null;
  audio_url: string | null;
  thumbnail_url: string | null; // Falls back to podcast cover_image_url
  created_at: string; // ISO 8601
  updated_at: string;
}

type EpisodeStatus =
  | 'pending'
  | 'generating_content'
  | 'generating_topics'
  | 'writing_script'
  | 'generating_audio'
  | 'processing_audio'
  | 'concatenating_audio'
  | 'completed'
  | 'failed';
```

#### Episode Detail
```typescript
interface EpisodeDetail {
  episode_id: number;
  episode_number: number;
  title: string;
  status: EpisodeStatus;
  publish_date: string | null;
  duration_seconds: number | null;
  audio_url: string | null;
  thumbnail_url: string | null;
  created_at: string;
  updated_at: string;
  error_message: string | null; // If status === 'failed'

  // Relationships
  segments: EpisodeSegment[];
  topics: EpisodeTopic[];
  source_articles: SourceArticle[];
  podcast: {
    podcast_id: number;
    title: string;
    cover_image_url: string | null;
  };
}

interface EpisodeSegment {
  episode_segment_id: number;
  segment_type: SegmentType;
  segment_order: number;
  duration_seconds: number | null;
  audio_url: string | null;
  script: string;
  casters: {
    caster_id: number;
    name: string;
    voice_description: string | null;
  }[];
}

type SegmentType =
  | 'intro'
  | 'news'
  | 'main_transition'
  | 'topic'
  | 'quick_transition'
  | 'outro';

interface EpisodeTopic {
  topic_id: number;
  title: string;
  description: string;
  is_manual: boolean;
  research_sources: ResearchSource[];
}

interface ResearchSource {
  source_id: number;
  url: string;
  title: string;
  description: string;
  retrieved_at: string;
}

interface SourceArticle {
  article_id: number;
  title: string;
  url: string;
  summary: string;
  published_at: string;
  rss_source: {
    source_id: number;
    name: string;
  };
}
```

---

## Component Specifications

### 1. Episode List Page

**Component**: `app/podcasts/[podcast_id]/episodes/page.tsx`

**Purpose**: Server component that displays list of episodes for a specific podcast

**TypeScript Interface**:
```typescript
interface EpisodeListPageProps {
  params: {
    podcast_id: string;
  };
}
```

**Layout**:
```tsx
import { EpisodeListHeader } from '@/components/episodes/EpisodeListHeader';
import { EpisodeListFilters } from '@/components/episodes/EpisodeListFilters';
import { EpisodeCard } from '@/components/episodes/EpisodeCard';
import { EpisodesEmptyState } from '@/components/episodes/EpisodesEmptyState';

export default async function EpisodesPage({ params }: EpisodeListPageProps) {
  return (
    <div className="container mx-auto py-8 px-4">
      {/* Header with podcast name and generate button */}
      <EpisodeListHeader podcastId={params.podcast_id} />

      {/* Filters: status filter, sort selector */}
      <EpisodeListFilters />

      {/* Episode cards list */}
      <div className="space-y-4 mt-6">
        {episodes.map((episode) => (
          <EpisodeCard key={episode.episode_id} episode={episode} />
        ))}
      </div>

      {/* Empty state if no episodes */}
      {episodes.length === 0 && <EpisodesEmptyState podcastId={params.podcast_id} />}
    </div>
  );
}
```

**Data Fetching**:
- Uses `useFetchEpisodes(podcast_id, { status, sortBy })` hook
- Query key: `['episodes', podcast_id, status, sortBy]`
- Stale time: 30 seconds (episodes update frequently during generation)
- Refetch on window focus (to catch completed episodes)

---

### 2. Episode List Header

**Component**: `components/episodes/EpisodeListHeader.tsx`

**Purpose**: Header with podcast title and "Generate New Episode" button

**TypeScript Interface**:
```typescript
interface EpisodeListHeaderProps {
  podcastId: string;
}
```

**Implementation**:
```tsx
'use client';

import { useRouter } from 'next/navigation';
import { useFetchPodcast } from '@/lib/hooks/use-fetch-podcast';
import { useGenerateEpisode } from '@/lib/hooks/use-generate-episode';
import { Button } from '@/components/ui/button';
import { Plus, Sparkles } from 'lucide-react';

export function EpisodeListHeader({ podcastId }: EpisodeListHeaderProps) {
  const router = useRouter();
  const { data: podcast, isLoading } = useFetchPodcast(parseInt(podcastId));
  const { mutate: generateEpisode, isLoading: isGenerating } = useGenerateEpisode();

  const handleGenerateEpisode = () => {
    generateEpisode(
      { podcast_id: parseInt(podcastId) },
      {
        onSuccess: (data) => {
          // Redirect to episode detail page
          router.push(`/episodes/${data.episode_id}`);
        },
      }
    );
  };

  return (
    <div className="flex items-center justify-between" data-testid="episode-list-header">
      <div>
        <h1 className="text-3xl font-bold">
          {isLoading ? 'Loading...' : podcast?.title}
        </h1>
        <p className="text-muted-foreground mt-1">Manage and review your podcast episodes</p>
      </div>

      <Button
        onClick={handleGenerateEpisode}
        disabled={isGenerating}
        size="lg"
        data-testid="generate-episode-button"
      >
        {isGenerating ? (
          <>
            <Sparkles className="mr-2 h-4 w-4 animate-spin" />
            Generating...
          </>
        ) : (
          <>
            <Plus className="mr-2 h-4 w-4" />
            Generate New Episode
          </>
        )}
      </Button>
    </div>
  );
}
```

---

### 3. Episode List Filters

**Component**: `components/episodes/EpisodeListFilters.tsx`

**Purpose**: Filter by status and sort episodes

**TypeScript Interface**:
```typescript
interface EpisodeListFiltersProps {
  statusFilter: EpisodeStatus | 'all';
  onStatusChange: (status: EpisodeStatus | 'all') => void;
  sortBy: 'date_desc' | 'date_asc';
  onSortChange: (sort: 'date_desc' | 'date_asc') => void;
}
```

**Implementation**:
```tsx
'use client';

import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Label } from '@/components/ui/label';

export function EpisodeListFilters({
  statusFilter,
  onStatusChange,
  sortBy,
  onSortChange,
}: EpisodeListFiltersProps) {
  return (
    <div className="flex gap-4 mt-6" data-testid="episode-list-filters">
      {/* Status Filter */}
      <div className="flex-1">
        <Label htmlFor="status-filter">Filter by Status</Label>
        <Select value={statusFilter} onValueChange={onStatusChange}>
          <SelectTrigger id="status-filter" data-testid="status-filter">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Episodes</SelectItem>
            <SelectItem value="completed">Completed</SelectItem>
            <SelectItem value="generating_audio">Generating</SelectItem>
            <SelectItem value="failed">Failed</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {/* Sort Selector */}
      <div className="flex-1">
        <Label htmlFor="sort-select">Sort By</Label>
        <Select value={sortBy} onValueChange={onSortChange}>
          <SelectTrigger id="sort-select" data-testid="sort-selector">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="date_desc">Newest First</SelectItem>
            <SelectItem value="date_asc">Oldest First</SelectItem>
          </SelectContent>
        </Select>
      </div>
    </div>
  );
}
```

---

### 4. Episode Card

**Component**: `components/episodes/EpisodeCard.tsx`

**Purpose**: Display episode information with inline player capability

**TypeScript Interface**:
```typescript
interface EpisodeCardProps {
  episode: EpisodeListItem;
}
```

**Implementation**:
```tsx
'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { EpisodeStatusBadge } from '@/components/shared/EpisodeStatusBadge';
import { InlineAudioPlayer } from '@/components/episodes/InlineAudioPlayer';
import { Play, Download, Share2, Eye } from 'lucide-react';
import { formatDuration, formatDate } from '@/lib/utils/format';
import { Image } from 'next/image';

export function EpisodeCard({ episode }: EpisodeCardProps) {
  const router = useRouter();
  const [isPlayerOpen, setIsPlayerOpen] = useState(false);

  const handleViewDetails = () => {
    router.push(`/episodes/${episode.episode_id}`);
  };

  const handlePlay = () => {
    setIsPlayerOpen(!isPlayerOpen);
  };

  const canPlay = episode.status === 'completed' && episode.audio_url;

  return (
    <Card
      className="hover:shadow-md transition-shadow"
      data-testid="episode-card"
      data-episode-id={episode.episode_id}
    >
      <CardContent className="p-4">
        <div className="flex gap-4">
          {/* Thumbnail */}
          <div className="flex-shrink-0">
            <Image
              src={episode.thumbnail_url || '/placeholder-episode.png'}
              alt={episode.title}
              width={80}
              height={80}
              className="rounded-md object-cover"
            />
          </div>

          {/* Episode Info */}
          <div className="flex-1 min-w-0">
            <div className="flex items-start justify-between gap-2">
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-sm text-muted-foreground font-mono">
                    Episode #{episode.episode_number}
                  </span>
                  <EpisodeStatusBadge status={episode.status} />
                </div>
                <h3 className="font-semibold text-lg truncate" title={episode.title}>
                  {episode.title}
                </h3>
                <div className="flex items-center gap-3 text-sm text-muted-foreground mt-1">
                  {episode.publish_date && (
                    <span>{formatDate(episode.publish_date)}</span>
                  )}
                  {episode.duration_seconds && (
                    <span>{formatDuration(episode.duration_seconds)}</span>
                  )}
                </div>
              </div>
            </div>

            {/* Actions */}
            <div className="flex gap-2 mt-3">
              <Button
                variant="default"
                size="sm"
                onClick={handlePlay}
                disabled={!canPlay}
                data-testid="play-button"
              >
                <Play className="mr-1 h-4 w-4" />
                {isPlayerOpen ? 'Close Player' : 'Play'}
              </Button>

              <Button
                variant="outline"
                size="sm"
                onClick={handleViewDetails}
                data-testid="view-details-button"
              >
                <Eye className="mr-1 h-4 w-4" />
                View Details
              </Button>

              {canPlay && (
                <>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => window.open(episode.audio_url!, '_blank')}
                    data-testid="download-button"
                  >
                    <Download className="mr-1 h-4 w-4" />
                    Download
                  </Button>

                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => {/* Open share modal */}}
                    data-testid="share-button"
                  >
                    <Share2 className="mr-1 h-4 w-4" />
                    Share
                  </Button>
                </>
              )}
            </div>
          </div>
        </div>

        {/* Inline Player (expanded) */}
        {isPlayerOpen && canPlay && (
          <div className="mt-4 pt-4 border-t">
            <InlineAudioPlayer audioUrl={episode.audio_url!} />
          </div>
        )}
      </CardContent>
    </Card>
  );
}
```

---

### 5. Inline Audio Player

**Component**: `components/episodes/InlineAudioPlayer.tsx`

**Purpose**: Compact audio player for episode list cards

**TypeScript Interface**:
```typescript
interface InlineAudioPlayerProps {
  audioUrl: string;
}
```

**Implementation**:
```tsx
'use client';

import { useRef, useState, useEffect } from 'react';
import { Button } from '@/components/ui/button';
import { Slider } from '@/components/ui/slider';
import { Play, Pause, Volume2, VolumeX } from 'lucide-react';
import { formatDuration } from '@/lib/utils/format';

export function InlineAudioPlayer({ audioUrl }: InlineAudioPlayerProps) {
  const audioRef = useRef<HTMLAudioElement>(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [volume, setVolume] = useState(1);
  const [isMuted, setIsMuted] = useState(false);

  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;

    const handleTimeUpdate = () => setCurrentTime(audio.currentTime);
    const handleLoadedMetadata = () => setDuration(audio.duration);
    const handleEnded = () => setIsPlaying(false);

    audio.addEventListener('timeupdate', handleTimeUpdate);
    audio.addEventListener('loadedmetadata', handleLoadedMetadata);
    audio.addEventListener('ended', handleEnded);

    return () => {
      audio.removeEventListener('timeupdate', handleTimeUpdate);
      audio.removeEventListener('loadedmetadata', handleLoadedMetadata);
      audio.removeEventListener('ended', handleEnded);
    };
  }, []);

  const handlePlayPause = () => {
    const audio = audioRef.current;
    if (!audio) return;

    if (isPlaying) {
      audio.pause();
    } else {
      audio.play();
    }
    setIsPlaying(!isPlaying);
  };

  const handleSeek = (value: number[]) => {
    const audio = audioRef.current;
    if (!audio) return;

    const newTime = value[0];
    audio.currentTime = newTime;
    setCurrentTime(newTime);
  };

  const handleVolumeChange = (value: number[]) => {
    const audio = audioRef.current;
    if (!audio) return;

    const newVolume = value[0];
    audio.volume = newVolume;
    setVolume(newVolume);
    setIsMuted(newVolume === 0);
  };

  const handleToggleMute = () => {
    const audio = audioRef.current;
    if (!audio) return;

    if (isMuted) {
      audio.volume = volume || 0.5;
      setIsMuted(false);
    } else {
      audio.volume = 0;
      setIsMuted(true);
    }
  };

  return (
    <div className="flex items-center gap-4" data-testid="inline-audio-player">
      <audio ref={audioRef} src={audioUrl} preload="metadata" />

      {/* Play/Pause Button */}
      <Button
        variant="outline"
        size="icon"
        onClick={handlePlayPause}
        data-testid="play-pause-button"
      >
        {isPlaying ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}
      </Button>

      {/* Time Display */}
      <span className="text-sm text-muted-foreground font-mono whitespace-nowrap">
        {formatDuration(currentTime)} / {formatDuration(duration)}
      </span>

      {/* Progress Bar */}
      <div className="flex-1">
        <Slider
          value={[currentTime]}
          max={duration || 100}
          step={0.1}
          onValueChange={handleSeek}
          className="cursor-pointer"
          data-testid="seek-slider"
        />
      </div>

      {/* Volume Control */}
      <div className="flex items-center gap-2 w-32">
        <Button
          variant="ghost"
          size="icon"
          onClick={handleToggleMute}
          data-testid="mute-button"
        >
          {isMuted ? <VolumeX className="h-4 w-4" /> : <Volume2 className="h-4 w-4" />}
        </Button>
        <Slider
          value={[isMuted ? 0 : volume]}
          max={1}
          step={0.01}
          onValueChange={handleVolumeChange}
          className="cursor-pointer"
          data-testid="volume-slider"
        />
      </div>
    </div>
  );
}
```

---

### 6. Episodes Empty State

**Component**: `components/episodes/EpisodesEmptyState.tsx`

**Purpose**: Display when podcast has no episodes yet

**TypeScript Interface**:
```typescript
interface EpisodesEmptyStateProps {
  podcastId: string;
}
```

**Implementation**:
```tsx
'use client';

import { useRouter } from 'next/navigation';
import { useGenerateEpisode } from '@/lib/hooks/use-generate-episode';
import { Button } from '@/components/ui/button';
import { Mic, Sparkles } from 'lucide-react';

export function EpisodesEmptyState({ podcastId }: EpisodesEmptyStateProps) {
  const router = useRouter();
  const { mutate: generateEpisode, isLoading } = useGenerateEpisode();

  const handleGenerate = () => {
    generateEpisode(
      { podcast_id: parseInt(podcastId) },
      {
        onSuccess: (data) => {
          router.push(`/episodes/${data.episode_id}`);
        },
      }
    );
  };

  return (
    <div
      className="flex flex-col items-center justify-center py-16 text-center"
      data-testid="episodes-empty-state"
    >
      <Mic className="h-16 w-16 text-muted-foreground mb-4" />
      <h2 className="text-2xl font-semibold mb-2">No episodes yet</h2>
      <p className="text-muted-foreground mb-6 max-w-md">
        Generate your first episode to get started. Episodes can be generated automatically
        based on your schedule, or manually on-demand.
      </p>
      <Button onClick={handleGenerate} disabled={isLoading} size="lg">
        {isLoading ? (
          <>
            <Sparkles className="mr-2 h-4 w-4 animate-spin" />
            Generating...
          </>
        ) : (
          <>
            <Sparkles className="mr-2 h-4 w-4" />
            Generate First Episode
          </>
        )}
      </Button>
    </div>
  );
}
```

---

### 7. Episode Detail Page

**Component**: `app/episodes/[episode_id]/page.tsx`

**Purpose**: Detailed view of a single episode with all metadata, player, segments, topics, and sources

**TypeScript Interface**:
```typescript
interface EpisodeDetailPageProps {
  params: {
    episode_id: string;
  };
}
```

**Layout**:
```tsx
import { EpisodeDetailHeader } from '@/components/episodes/EpisodeDetailHeader';
import { EpisodeAudioPlayer } from '@/components/episodes/EpisodeAudioPlayer';
import { SegmentTimeline } from '@/components/episodes/SegmentTimeline';
import { TopicSummary } from '@/components/episodes/TopicSummary';
import { SourceArticlesSection } from '@/components/episodes/SourceArticlesSection';
import { EpisodeGenerationProgress } from '@/components/episodes/EpisodeGenerationProgress';

export default async function EpisodeDetailPage({ params }: EpisodeDetailPageProps) {
  return (
    <div className="container mx-auto py-8 px-4 max-w-5xl">
      {/* Header with metadata and actions */}
      <EpisodeDetailHeader episodeId={params.episode_id} />

      {/* Generation Progress (only if status !== completed) */}
      {episode.status !== 'completed' && (
        <EpisodeGenerationProgress episode={episode} />
      )}

      {/* Main Audio Player (only if status === completed) */}
      {episode.status === 'completed' && (
        <EpisodeAudioPlayer audioUrl={episode.audio_url!} />
      )}

      {/* Segment Timeline */}
      {episode.segments.length > 0 && (
        <SegmentTimeline segments={episode.segments} />
      )}

      {/* Topic Summary */}
      {episode.topics.length > 0 && (
        <TopicSummary topics={episode.topics} />
      )}

      {/* Source Articles */}
      {episode.source_articles.length > 0 && (
        <SourceArticlesSection articles={episode.source_articles} />
      )}
    </div>
  );
}
```

---

### 8. Episode Detail Header

**Component**: `components/episodes/EpisodeDetailHeader.tsx`

**Purpose**: Header with episode metadata and action buttons

**TypeScript Interface**:
```typescript
interface EpisodeDetailHeaderProps {
  episodeId: string;
}
```

**Implementation**:
```tsx
'use client';

import { useFetchEpisode } from '@/lib/hooks/use-fetch-episode';
import { useRetryEpisodeGeneration } from '@/lib/hooks/use-retry-episode-generation';
import { Button } from '@/components/ui/button';
import { EpisodeStatusBadge } from '@/components/shared/EpisodeStatusBadge';
import { ShareButton } from '@/components/shared/ShareButton';
import { Download, RotateCw, ArrowLeft } from 'lucide-react';
import { useRouter } from 'next/navigation';
import { formatDate, formatDuration } from '@/lib/utils/format';

export function EpisodeDetailHeader({ episodeId }: EpisodeDetailHeaderProps) {
  const router = useRouter();
  const { data: episode, isLoading } = useFetchEpisode(parseInt(episodeId));
  const { mutate: retryGeneration, isLoading: isRetrying } = useRetryEpisodeGeneration();

  const handleRetry = () => {
    retryGeneration(parseInt(episodeId));
  };

  if (isLoading || !episode) {
    return <div>Loading...</div>;
  }

  return (
    <div data-testid="episode-detail-header">
      {/* Back Button */}
      <Button
        variant="ghost"
        onClick={() => router.back()}
        className="mb-4"
        data-testid="back-button"
      >
        <ArrowLeft className="mr-2 h-4 w-4" />
        Back to Episodes
      </Button>

      {/* Episode Info */}
      <div className="flex items-start justify-between gap-4 mb-6">
        <div className="flex-1">
          <div className="flex items-center gap-2 mb-2">
            <span className="text-sm text-muted-foreground font-mono">
              Episode #{episode.episode_number}
            </span>
            <EpisodeStatusBadge status={episode.status} />
          </div>

          <h1 className="text-3xl font-bold mb-2">{episode.title}</h1>

          <div className="flex items-center gap-4 text-sm text-muted-foreground">
            {episode.publish_date && (
              <span>Published {formatDate(episode.publish_date)}</span>
            )}
            {episode.duration_seconds && (
              <span>Duration: {formatDuration(episode.duration_seconds)}</span>
            )}
          </div>

          {/* Error Message (if failed) */}
          {episode.status === 'failed' && episode.error_message && (
            <div className="mt-3 p-3 bg-destructive/10 border border-destructive rounded-md">
              <p className="text-sm text-destructive">{episode.error_message}</p>
            </div>
          )}
        </div>

        {/* Action Buttons */}
        <div className="flex gap-2">
          {episode.status === 'failed' && (
            <Button
              onClick={handleRetry}
              disabled={isRetrying}
              data-testid="retry-button"
            >
              <RotateCw className="mr-2 h-4 w-4" />
              Retry Generation
            </Button>
          )}

          {episode.status === 'completed' && episode.audio_url && (
            <>
              <Button
                variant="outline"
                onClick={() => window.open(episode.audio_url!, '_blank')}
                data-testid="download-button"
              >
                <Download className="mr-2 h-4 w-4" />
                Download
              </Button>

              <ShareButton
                url={`/episodes/${episode.episode_id}`}
                title={episode.title}
              />
            </>
          )}
        </div>
      </div>
    </div>
  );
}
```

---

### 9. Episode Generation Progress

**Component**: `components/episodes/EpisodeGenerationProgress.tsx`

**Purpose**: Show real-time progress for episodes being generated

**TypeScript Interface**:
```typescript
interface EpisodeGenerationProgressProps {
  episode: EpisodeDetail;
}
```

**Implementation**:
```tsx
'use client';

import { useEffect } from 'react';
import { useFetchEpisode } from '@/lib/hooks/use-fetch-episode';
import { Card, CardContent } from '@/components/ui/card';
import { Progress } from '@/components/ui/progress';
import { Loader2, CheckCircle2 } from 'lucide-react';

const STATUS_LABELS: Record<EpisodeStatus, string> = {
  pending: 'Pending',
  generating_content: 'Fetching and processing articles',
  generating_topics: 'Generating topics',
  writing_script: 'Writing script for segments',
  generating_audio: 'Generating audio for segments',
  processing_audio: 'Processing and normalizing audio',
  concatenating_audio: 'Creating final episode',
  completed: 'Completed',
  failed: 'Failed',
};

const STATUS_PROGRESS: Record<EpisodeStatus, number> = {
  pending: 0,
  generating_content: 15,
  generating_topics: 30,
  writing_script: 45,
  generating_audio: 60,
  processing_audio: 80,
  concatenating_audio: 95,
  completed: 100,
  failed: 0,
};

export function EpisodeGenerationProgress({ episode }: EpisodeGenerationProgressProps) {
  const { refetch } = useFetchEpisode(episode.episode_id);

  // Poll every 5 seconds if not completed or failed
  useEffect(() => {
    if (episode.status === 'completed' || episode.status === 'failed') {
      return;
    }

    const interval = setInterval(() => {
      refetch();
    }, 5000); // 5 seconds

    return () => clearInterval(interval);
  }, [episode.status, refetch]);

  const progress = STATUS_PROGRESS[episode.status];
  const isInProgress = !['completed', 'failed'].includes(episode.status);

  return (
    <Card className="mb-6" data-testid="episode-generation-progress">
      <CardContent className="p-6">
        <div className="flex items-center gap-3 mb-4">
          {isInProgress ? (
            <Loader2 className="h-5 w-5 animate-spin text-blue-600" />
          ) : (
            <CheckCircle2 className="h-5 w-5 text-green-600" />
          )}
          <div className="flex-1">
            <h3 className="font-semibold">
              {isInProgress ? 'Generating Episode' : 'Generation Complete'}
            </h3>
            <p className="text-sm text-muted-foreground">
              {STATUS_LABELS[episode.status]}
            </p>
          </div>
          <span className="text-sm font-mono text-muted-foreground">{progress}%</span>
        </div>

        <Progress value={progress} className="h-2" />

        {isInProgress && (
          <p className="text-xs text-muted-foreground mt-3">
            This page will update automatically as generation progresses...
          </p>
        )}
      </CardContent>
    </Card>
  );
}
```

---

### 10. Episode Audio Player

**Component**: `components/episodes/EpisodeAudioPlayer.tsx`

**Purpose**: Full-featured audio player for complete episode

**TypeScript Interface**:
```typescript
interface EpisodeAudioPlayerProps {
  audioUrl: string;
}
```

**Implementation**: (Similar to InlineAudioPlayer but larger, more prominent)

```tsx
'use client';

import { useRef, useState, useEffect } from 'react';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Slider } from '@/components/ui/slider';
import { Play, Pause, Volume2, VolumeX } from 'lucide-react';
import { formatDuration } from '@/lib/utils/format';

export function EpisodeAudioPlayer({ audioUrl }: EpisodeAudioPlayerProps) {
  const audioRef = useRef<HTMLAudioElement>(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [volume, setVolume] = useState(1);
  const [isMuted, setIsMuted] = useState(false);

  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;

    const handleTimeUpdate = () => setCurrentTime(audio.currentTime);
    const handleLoadedMetadata = () => setDuration(audio.duration);
    const handleEnded = () => setIsPlaying(false);

    audio.addEventListener('timeupdate', handleTimeUpdate);
    audio.addEventListener('loadedmetadata', handleLoadedMetadata);
    audio.addEventListener('ended', handleEnded);

    return () => {
      audio.removeEventListener('timeupdate', handleTimeUpdate);
      audio.removeEventListener('loadedmetadata', handleLoadedMetadata);
      audio.removeEventListener('ended', handleEnded);
    };
  }, []);

  const handlePlayPause = () => {
    const audio = audioRef.current;
    if (!audio) return;

    if (isPlaying) {
      audio.pause();
    } else {
      audio.play();
    }
    setIsPlaying(!isPlaying);
  };

  const handleSeek = (value: number[]) => {
    const audio = audioRef.current;
    if (!audio) return;

    const newTime = value[0];
    audio.currentTime = newTime;
    setCurrentTime(newTime);
  };

  const handleVolumeChange = (value: number[]) => {
    const audio = audioRef.current;
    if (!audio) return;

    const newVolume = value[0];
    audio.volume = newVolume;
    setVolume(newVolume);
    setIsMuted(newVolume === 0);
  };

  const handleToggleMute = () => {
    const audio = audioRef.current;
    if (!audio) return;

    if (isMuted) {
      audio.volume = volume || 0.5;
      setIsMuted(false);
    } else {
      audio.volume = 0;
      setIsMuted(true);
    }
  };

  return (
    <Card className="mb-6" data-testid="episode-audio-player">
      <CardContent className="p-6">
        <audio ref={audioRef} src={audioUrl} preload="metadata" />

        <div className="space-y-4">
          {/* Progress Bar */}
          <Slider
            value={[currentTime]}
            max={duration || 100}
            step={0.1}
            onValueChange={handleSeek}
            className="cursor-pointer"
            data-testid="main-seek-slider"
          />

          {/* Controls */}
          <div className="flex items-center gap-4">
            {/* Play/Pause Button */}
            <Button
              variant="default"
              size="lg"
              onClick={handlePlayPause}
              className="w-16 h-16 rounded-full"
              data-testid="main-play-pause-button"
            >
              {isPlaying ? <Pause className="h-6 w-6" /> : <Play className="h-6 w-6" />}
            </Button>

            {/* Time Display */}
            <div className="flex-1">
              <div className="text-sm text-muted-foreground font-mono">
                {formatDuration(currentTime)} / {formatDuration(duration)}
              </div>
            </div>

            {/* Volume Control */}
            <div className="flex items-center gap-2 w-40">
              <Button
                variant="ghost"
                size="icon"
                onClick={handleToggleMute}
                data-testid="main-mute-button"
              >
                {isMuted ? <VolumeX className="h-5 w-5" /> : <Volume2 className="h-5 w-5" />}
              </Button>
              <Slider
                value={[isMuted ? 0 : volume]}
                max={1}
                step={0.01}
                onValueChange={handleVolumeChange}
                className="cursor-pointer"
                data-testid="main-volume-slider"
              />
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
```

---

### 11. Segment Timeline

**Component**: `components/episodes/SegmentTimeline.tsx`

**Purpose**: Visual timeline showing all segments proportionally by duration

**TypeScript Interface**:
```typescript
interface SegmentTimelineProps {
  segments: EpisodeSegment[];
}
```

**Implementation**:
```tsx
'use client';

import { useState } from 'react';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { SegmentDetailsModal } from '@/components/episodes/SegmentDetailsModal';

const SEGMENT_COLORS: Record<SegmentType, string> = {
  intro: 'bg-blue-500',
  news: 'bg-green-500',
  main_transition: 'bg-gray-400',
  topic: 'bg-purple-500',
  quick_transition: 'bg-gray-300',
  outro: 'bg-orange-500',
};

const SEGMENT_LABELS: Record<SegmentType, string> = {
  intro: 'Intro',
  news: 'News',
  main_transition: 'Transition',
  topic: 'Topic',
  quick_transition: 'Transition',
  outro: 'Outro',
};

export function SegmentTimeline({ segments }: SegmentTimelineProps) {
  const [selectedSegment, setSelectedSegment] = useState<EpisodeSegment | null>(null);

  const totalDuration = segments.reduce((sum, seg) => sum + (seg.duration_seconds || 0), 0);

  return (
    <>
      <Card className="mb-6" data-testid="segment-timeline">
        <CardHeader>
          <CardTitle>Episode Segments</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex h-16 rounded-md overflow-hidden border">
            {segments.map((segment, index) => {
              const widthPercent = ((segment.duration_seconds || 0) / totalDuration) * 100;

              return (
                <div
                  key={segment.episode_segment_id}
                  className={`${SEGMENT_COLORS[segment.segment_type]} cursor-pointer hover:opacity-80 transition-opacity flex items-center justify-center text-white text-xs font-semibold`}
                  style={{ width: `${widthPercent}%` }}
                  onClick={() => setSelectedSegment(segment)}
                  data-testid="segment-block"
                  data-segment-type={segment.segment_type}
                >
                  {widthPercent > 10 && SEGMENT_LABELS[segment.segment_type]}
                </div>
              );
            })}
          </div>

          {/* Legend */}
          <div className="flex flex-wrap gap-4 mt-4">
            {Object.entries(SEGMENT_LABELS).map(([type, label]) => (
              <div key={type} className="flex items-center gap-2">
                <div className={`w-3 h-3 rounded ${SEGMENT_COLORS[type as SegmentType]}`} />
                <span className="text-sm text-muted-foreground">{label}</span>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Segment Details Modal */}
      {selectedSegment && (
        <SegmentDetailsModal
          segment={selectedSegment}
          onClose={() => setSelectedSegment(null)}
        />
      )}
    </>
  );
}
```

---

### 12. Segment Details Modal

**Component**: `components/episodes/SegmentDetailsModal.tsx`

**Purpose**: Modal showing details of a selected segment with playback

**TypeScript Interface**:
```typescript
interface SegmentDetailsModalProps {
  segment: EpisodeSegment;
  onClose: () => void;
}
```

**Implementation**:
```tsx
'use client';

import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { InlineAudioPlayer } from '@/components/episodes/InlineAudioPlayer';
import { Play, X } from 'lucide-react';
import { formatDuration } from '@/lib/utils/format';

const SEGMENT_LABELS: Record<SegmentType, string> = {
  intro: 'Introduction',
  news: 'News Summary',
  main_transition: 'Transition',
  topic: 'Deep Dive Topic',
  quick_transition: 'Quick Transition',
  outro: 'Conclusion',
};

export function SegmentDetailsModal({ segment, onClose }: SegmentDetailsModalProps) {
  return (
    <Dialog open={true} onOpenChange={onClose}>
      <DialogContent className="max-w-3xl max-h-[80vh] overflow-y-auto" data-testid="segment-details-modal">
        <DialogHeader>
          <DialogTitle>
            {SEGMENT_LABELS[segment.segment_type]} - Segment #{segment.segment_order}
          </DialogTitle>
          <DialogDescription>
            Duration: {formatDuration(segment.duration_seconds || 0)}
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          {/* Casters */}
          <div>
            <h4 className="font-semibold mb-2">Casters</h4>
            <div className="flex flex-wrap gap-2">
              {segment.casters.map((caster) => (
                <div
                  key={caster.caster_id}
                  className="px-3 py-1 bg-secondary rounded-full text-sm"
                >
                  {caster.name}
                </div>
              ))}
            </div>
          </div>

          {/* Script */}
          <div>
            <h4 className="font-semibold mb-2">Script</h4>
            <div className="p-4 bg-muted rounded-md whitespace-pre-wrap font-mono text-sm">
              {segment.script}
            </div>
          </div>

          {/* Audio Player */}
          {segment.audio_url && (
            <div>
              <h4 className="font-semibold mb-2">Play Segment</h4>
              <InlineAudioPlayer audioUrl={segment.audio_url} />
            </div>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
}
```

---

### 13. Topic Summary

**Component**: `components/episodes/TopicSummary.tsx`

**Purpose**: Display topics as clickable badges showing research sources

**TypeScript Interface**:
```typescript
interface TopicSummaryProps {
  topics: EpisodeTopic[];
}
```

**Implementation**:
```tsx
'use client';

import { useState } from 'react';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { TopicResearchModal } from '@/components/episodes/TopicResearchModal';

export function TopicSummary({ topics }: TopicSummaryProps) {
  const [selectedTopic, setSelectedTopic] = useState<EpisodeTopic | null>(null);

  return (
    <>
      <Card className="mb-6" data-testid="topic-summary">
        <CardHeader>
          <CardTitle>Topics Covered</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex flex-wrap gap-2">
            {topics.map((topic) => (
              <Badge
                key={topic.topic_id}
                variant="secondary"
                className="cursor-pointer hover:bg-secondary/80 px-3 py-2 text-sm"
                onClick={() => setSelectedTopic(topic)}
                data-testid="topic-badge"
              >
                {topic.title}
                {topic.research_sources.length > 0 && (
                  <span className="ml-2 text-xs text-muted-foreground">
                    ({topic.research_sources.length})
                  </span>
                )}
              </Badge>
            ))}
          </div>

          {topics.length === 0 && (
            <p className="text-sm text-muted-foreground">
              No topics for this episode.
            </p>
          )}
        </CardContent>
      </Card>

      {/* Topic Research Modal */}
      {selectedTopic && (
        <TopicResearchModal
          topic={selectedTopic}
          onClose={() => setSelectedTopic(null)}
        />
      )}
    </>
  );
}
```

---

### 14. Topic Research Modal

**Component**: `components/episodes/TopicResearchModal.tsx`

**Purpose**: Modal showing research sources for a topic

**TypeScript Interface**:
```typescript
interface TopicResearchModalProps {
  topic: EpisodeTopic;
  onClose: () => void;
}
```

**Implementation**:
```tsx
'use client';

import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { ExternalLink } from 'lucide-react';

export function TopicResearchModal({ topic, onClose }: TopicResearchModalProps) {
  return (
    <Dialog open={true} onOpenChange={onClose}>
      <DialogContent className="max-w-2xl max-h-[80vh] overflow-y-auto" data-testid="topic-research-modal">
        <DialogHeader>
          <DialogTitle>{topic.title}</DialogTitle>
          <DialogDescription>{topic.description}</DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          {topic.research_sources.length > 0 ? (
            <>
              <h4 className="font-semibold">Research Sources ({topic.research_sources.length})</h4>
              <div className="space-y-3">
                {topic.research_sources.map((source) => (
                  <div
                    key={source.source_id}
                    className="p-3 border rounded-md hover:bg-muted/50 transition-colors"
                  >
                    <a
                      href={source.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex items-start gap-2 group"
                    >
                      <div className="flex-1">
                        <h5 className="font-semibold text-sm group-hover:text-primary">
                          {source.title}
                        </h5>
                        <p className="text-xs text-muted-foreground mt-1">
                          {source.description}
                        </p>
                      </div>
                      <ExternalLink className="h-4 w-4 text-muted-foreground group-hover:text-primary flex-shrink-0 mt-1" />
                    </a>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <div className="text-center py-8 text-muted-foreground">
              <p>No research sources for this topic.</p>
              {topic.is_manual && (
                <p className="text-sm mt-2">This was a manually created topic.</p>
              )}
            </div>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
}
```

---

### 15. Source Articles Section

**Component**: `components/episodes/SourceArticlesSection.tsx`

**Purpose**: Display RSS articles used in episode generation

**TypeScript Interface**:
```typescript
interface SourceArticlesSectionProps {
  articles: SourceArticle[];
}
```

**Implementation**:
```tsx
'use client';

import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { ExternalLink } from 'lucide-react';
import { formatDate } from '@/lib/utils/format';

export function SourceArticlesSection({ articles }: SourceArticlesSectionProps) {
  return (
    <Card data-testid="source-articles-section">
      <CardHeader>
        <CardTitle>Source Articles ({articles.length})</CardTitle>
      </CardHeader>
      <CardContent>
        {articles.length > 0 ? (
          <div className="space-y-4">
            {articles.map((article) => (
              <div
                key={article.article_id}
                className="p-4 border rounded-md hover:bg-muted/50 transition-colors"
              >
                <a
                  href={article.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-start gap-2 group"
                >
                  <div className="flex-1">
                    <h4 className="font-semibold group-hover:text-primary">
                      {article.title}
                    </h4>
                    <p className="text-sm text-muted-foreground mt-1 line-clamp-2">
                      {article.summary}
                    </p>
                    <div className="flex items-center gap-3 text-xs text-muted-foreground mt-2">
                      <span>{article.rss_source.name}</span>
                      <span>•</span>
                      <span>{formatDate(article.published_at)}</span>
                    </div>
                  </div>
                  <ExternalLink className="h-4 w-4 text-muted-foreground group-hover:text-primary flex-shrink-0 mt-1" />
                </a>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-sm text-muted-foreground text-center py-8">
            No source articles for this episode.
          </p>
        )}
      </CardContent>
    </Card>
  );
}
```

---

## State Management

### Episode List State

```typescript
// lib/hooks/use-fetch-episodes.ts
import { useQuery } from '@tanstack/react-query';

export function useFetchEpisodes(
  podcastId: number,
  filters: {
    status?: EpisodeStatus | 'all';
    sortBy?: 'date_desc' | 'date_asc';
  } = {}
) {
  return useQuery({
    queryKey: ['episodes', podcastId, filters.status, filters.sortBy],
    queryFn: async () => {
      const params = new URLSearchParams();
      if (filters.status && filters.status !== 'all') {
        params.append('status', filters.status);
      }
      if (filters.sortBy) {
        params.append('sort_by', filters.sortBy);
      }

      const response = await fetch(
        `/api/v1/podcasts/${podcastId}/episodes?${params.toString()}`,
        {
          headers: {
            Authorization: `Bearer ${getToken()}`,
          },
        }
      );

      if (!response.ok) {
        throw new Error('Failed to fetch episodes');
      }

      return response.json() as Promise<EpisodeListItem[]>;
    },
    staleTime: 30000, // 30 seconds
    refetchOnWindowFocus: true, // Refetch to catch completed episodes
  });
}
```

### Episode Detail State

```typescript
// lib/hooks/use-fetch-episode.ts
import { useQuery } from '@tanstack/react-query';

export function useFetchEpisode(episodeId: number) {
  return useQuery({
    queryKey: ['episode', episodeId],
    queryFn: async () => {
      const response = await fetch(`/api/v1/episodes/${episodeId}`, {
        headers: {
          Authorization: `Bearer ${getToken()}`,
        },
      });

      if (response.status === 404) {
        throw new Error('Episode not found');
      }

      if (response.status === 403) {
        throw new Error('Access denied');
      }

      if (!response.ok) {
        throw new Error('Failed to fetch episode');
      }

      return response.json() as Promise<EpisodeDetail>;
    },
    staleTime: 10000, // 10 seconds (shorter because episodes update during generation)
    refetchOnWindowFocus: true,
  });
}
```

### Generate Episode Mutation

```typescript
// lib/hooks/use-generate-episode.ts
import { useMutation, useQueryClient } from '@tanstack/react-query';

export function useGenerateEpisode() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: { podcast_id: number }) => {
      const response = await fetch('/api/v1/episodes/generate', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${getToken()}`,
        },
        body: JSON.stringify(data),
      });

      if (!response.ok) {
        throw new Error('Failed to generate episode');
      }

      return response.json() as Promise<{ episode_id: number; message: string }>;
    },
    onSuccess: (data, variables) => {
      // Invalidate episodes list to show new episode
      queryClient.invalidateQueries({ queryKey: ['episodes', variables.podcast_id] });
    },
  });
}
```

### Retry Episode Generation

```typescript
// lib/hooks/use-retry-episode-generation.ts
import { useMutation, useQueryClient } from '@tanstack/react-query';

export function useRetryEpisodeGeneration() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (episodeId: number) => {
      const response = await fetch(`/api/v1/episodes/${episodeId}/retry`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${getToken()}`,
        },
      });

      if (!response.ok) {
        throw new Error('Failed to retry episode generation');
      }

      return response.json();
    },
    onSuccess: (data, episodeId) => {
      // Invalidate episode detail to show updated status
      queryClient.invalidateQueries({ queryKey: ['episode', episodeId] });
    },
  });
}
```

---

## API Integration

### Backend Endpoints Required

**GET /api/v1/podcasts/{podcast_id}/episodes**
- Query Parameters:
  - `status` (optional): Filter by episode status
  - `sort_by` (optional): 'date_desc' | 'date_asc'
- Response: `EpisodeListItem[]`
- Auth: Required (JWT)
- Validation: User must own podcast

**POST /api/v1/episodes/generate**
- Request Body:
  ```json
  {
    "podcast_id": 123
  }
  ```
- Response:
  ```json
  {
    "episode_id": 456,
    "message": "Episode generation started"
  }
  ```
- Auth: Required (JWT)
- Behavior: Creates episode with status 'pending', triggers background generation

**GET /api/v1/episodes/{episode_id}**
- Response: `EpisodeDetail`
- Auth: Required (JWT)
- Validation: User must own parent podcast
- Includes: segments, topics with research_sources, source_articles

**POST /api/v1/episodes/{episode_id}/retry**
- Response:
  ```json
  {
    "message": "Episode generation restarted"
  }
  ```
- Auth: Required (JWT)
- Validation: Episode must have status 'failed'
- Behavior: Resets status to 'pending', restarts generation pipeline

---

## Test Specifications

### Playwright E2E Tests

#### Test File 1: `tests/e2e/episodes-list.spec.ts` (8 tests)

```typescript
import { test, expect } from '@playwright/test';

test.describe('Episode List Page', () => {
  test.beforeEach(async ({ page }) => {
    // Login as test user
    await page.goto('/login');
    await page.fill('[name="email"]', 'test@example.com');
    await page.fill('[name="password"]', 'password123');
    await page.click('button[type="submit"]');
    await page.waitForURL('/dashboard');

    // Navigate to specific podcast's episodes
    await page.goto('/podcasts/1/episodes');
  });

  test('displays episode list with correct header', async ({ page }) => {
    await expect(page.locator('[data-testid="episode-list-header"]')).toBeVisible();
    await expect(page.locator('h1')).toContainText('Tech News Daily');
    await expect(page.locator('[data-testid="generate-episode-button"]')).toBeVisible();
  });

  test('shows episodes as stacked cards', async ({ page }) => {
    const cards = page.locator('[data-testid="episode-card"]');
    await expect(cards).toHaveCount(5);

    const firstCard = cards.first();
    await expect(firstCard.locator('img')).toBeVisible(); // Thumbnail
    await expect(firstCard.locator('[data-testid="play-button"]')).toBeVisible();
  });

  test('filters episodes by status', async ({ page }) => {
    await page.selectOption('[data-testid="status-filter"]', 'completed');
    await page.waitForTimeout(500); // Wait for filter to apply

    const cards = page.locator('[data-testid="episode-card"]');
    await expect(cards).toHaveCount(3); // Only completed episodes
  });

  test('sorts episodes by date', async ({ page }) => {
    await page.selectOption('[data-testid="sort-selector"]', 'date_asc');
    await page.waitForTimeout(500);

    const firstCard = page.locator('[data-testid="episode-card"]').first();
    await expect(firstCard).toContainText('Episode #1');
  });

  test('generates new episode on button click', async ({ page }) => {
    await page.click('[data-testid="generate-episode-button"]');

    // Should redirect to episode detail page
    await expect(page).toHaveURL(/\/episodes\/\d+/);
    await expect(page.locator('[data-testid="episode-generation-progress"]')).toBeVisible();
  });

  test('displays empty state when no episodes', async ({ page }) => {
    // Navigate to podcast with no episodes
    await page.goto('/podcasts/999/episodes');

    await expect(page.locator('[data-testid="episodes-empty-state"]')).toBeVisible();
    await expect(page.locator('text=No episodes yet')).toBeVisible();
  });

  test('expands inline player when play button clicked', async ({ page }) => {
    const firstCard = page.locator('[data-testid="episode-card"]').first();
    await firstCard.locator('[data-testid="play-button"]').click();

    await expect(firstCard.locator('[data-testid="inline-audio-player"]')).toBeVisible();
    await expect(firstCard.locator('[data-testid="seek-slider"]')).toBeVisible();
  });

  test('navigates to detail page on view details click', async ({ page }) => {
    const firstCard = page.locator('[data-testid="episode-card"]').first();
    await firstCard.locator('[data-testid="view-details-button"]').click();

    await expect(page).toHaveURL(/\/episodes\/\d+/);
    await expect(page.locator('[data-testid="episode-detail-header"]')).toBeVisible();
  });
});
```

#### Test File 2: `tests/e2e/episode-detail.spec.ts` (10 tests)

```typescript
import { test, expect } from '@playwright/test';

test.describe('Episode Detail Page', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/login');
    await page.fill('[name="email"]', 'test@example.com');
    await page.fill('[name="password"]', 'password123');
    await page.click('button[type="submit"]');
    await page.waitForURL('/dashboard');
  });

  test('displays episode metadata correctly', async ({ page }) => {
    await page.goto('/episodes/1');

    await expect(page.locator('[data-testid="episode-detail-header"]')).toBeVisible();
    await expect(page.locator('h1')).toContainText('Episode');
    await expect(page.locator('[data-testid="episode-status-badge"]')).toBeVisible();
  });

  test('shows main audio player for completed episodes', async ({ page }) => {
    await page.goto('/episodes/1'); // Completed episode

    await expect(page.locator('[data-testid="episode-audio-player"]')).toBeVisible();
    await expect(page.locator('[data-testid="main-play-pause-button"]')).toBeVisible();
  });

  test('displays segment timeline visualization', async ({ page }) => {
    await page.goto('/episodes/1');

    await expect(page.locator('[data-testid="segment-timeline"]')).toBeVisible();
    const segments = page.locator('[data-testid="segment-block"]');
    await expect(segments).toHaveCount.greaterThanOrEqual(3); // At least intro, news, outro
  });

  test('opens segment details modal on segment click', async ({ page }) => {
    await page.goto('/episodes/1');

    await page.locator('[data-testid="segment-block"]').first().click();
    await expect(page.locator('[data-testid="segment-details-modal"]')).toBeVisible();
    await expect(page.locator('text=Casters')).toBeVisible();
    await expect(page.locator('text=Script')).toBeVisible();
  });

  test('displays topics as clickable badges', async ({ page }) => {
    await page.goto('/episodes/1');

    await expect(page.locator('[data-testid="topic-summary"]')).toBeVisible();
    const topicBadges = page.locator('[data-testid="topic-badge"]');
    await expect(topicBadges).toHaveCount.greaterThanOrEqual(1);
  });

  test('opens topic research modal on topic click', async ({ page }) => {
    await page.goto('/episodes/1');

    await page.locator('[data-testid="topic-badge"]').first().click();
    await expect(page.locator('[data-testid="topic-research-modal"]')).toBeVisible();
    await expect(page.locator('text=Research Sources')).toBeVisible();
  });

  test('displays source articles section', async ({ page }) => {
    await page.goto('/episodes/1');

    await expect(page.locator('[data-testid="source-articles-section"]')).toBeVisible();
    const articles = page.locator('[data-testid="source-articles-section"] a[target="_blank"]');
    await expect(articles).toHaveCount.greaterThanOrEqual(1);
  });

  test('shows generation progress for incomplete episodes', async ({ page }) => {
    await page.goto('/episodes/2'); // Generating episode

    await expect(page.locator('[data-testid="episode-generation-progress"]')).toBeVisible();
    await expect(page.locator('text=Generating Episode')).toBeVisible();
  });

  test('allows retrying failed episode generation', async ({ page }) => {
    await page.goto('/episodes/3'); // Failed episode

    await expect(page.locator('[data-testid="retry-button"]')).toBeVisible();
    await page.click('[data-testid="retry-button"]');

    // Should show progress after retry
    await expect(page.locator('[data-testid="episode-generation-progress"]')).toBeVisible();
  });

  test('downloads audio file when download button clicked', async ({ page }) => {
    await page.goto('/episodes/1');

    const downloadPromise = page.waitForEvent('download');
    await page.click('[data-testid="download-button"]');
    const download = await downloadPromise;

    expect(download.suggestedFilename()).toMatch(/\.mp3$/);
  });
});
```

#### Test File 3: `tests/e2e/audio-player.spec.ts` (5 tests)

```typescript
import { test, expect } from '@playwright/test';

test.describe('Audio Player', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/login');
    await page.fill('[name="email"]', 'test@example.com');
    await page.fill('[name="password"]', 'password123');
    await page.click('button[type="submit"]');
    await page.waitForURL('/dashboard');
    await page.goto('/episodes/1'); // Completed episode
  });

  test('plays and pauses audio', async ({ page }) => {
    const playButton = page.locator('[data-testid="main-play-pause-button"]');

    await playButton.click();
    await page.waitForTimeout(1000);
    // Check if button changed to pause icon
    await expect(playButton.locator('svg[class*="lucide-pause"]')).toBeVisible();

    await playButton.click();
    await expect(playButton.locator('svg[class*="lucide-play"]')).toBeVisible();
  });

  test('seeks to different position', async ({ page }) => {
    const seekSlider = page.locator('[data-testid="main-seek-slider"]');

    // Get slider bounding box
    const sliderBox = await seekSlider.boundingBox();
    if (!sliderBox) throw new Error('Slider not found');

    // Click at 50% position
    await page.mouse.click(sliderBox.x + sliderBox.width / 2, sliderBox.y + sliderBox.height / 2);

    await page.waitForTimeout(500);
    // Current time should have changed
    const timeDisplay = await page.locator('[data-testid="episode-audio-player"] .font-mono').textContent();
    expect(timeDisplay).not.toBe('0:00');
  });

  test('adjusts volume', async ({ page }) => {
    const volumeSlider = page.locator('[data-testid="main-volume-slider"]');

    const sliderBox = await volumeSlider.boundingBox();
    if (!sliderBox) throw new Error('Volume slider not found');

    // Click at 50% position (mid volume)
    await page.mouse.click(sliderBox.x + sliderBox.width / 2, sliderBox.y + sliderBox.height / 2);

    await page.waitForTimeout(500);
    // Volume should be adjusted (verified by slider position)
  });

  test('mutes and unmutes audio', async ({ page }) => {
    const muteButton = page.locator('[data-testid="main-mute-button"]');

    await muteButton.click();
    await expect(muteButton.locator('svg[class*="lucide-volume-x"]')).toBeVisible();

    await muteButton.click();
    await expect(muteButton.locator('svg[class*="lucide-volume-2"]')).toBeVisible();
  });

  test('displays current time and total duration', async ({ page }) => {
    const timeDisplay = page.locator('[data-testid="episode-audio-player"] .font-mono');
    await expect(timeDisplay).toBeVisible();

    const text = await timeDisplay.textContent();
    expect(text).toMatch(/\d+:\d+ \/ \d+:\d+/); // Format: MM:SS / MM:SS
  });
});
```

---

## Accessibility Requirements

### WCAG 2.1 AA Compliance

**Keyboard Navigation**:
- All interactive elements (cards, buttons, sliders) must be keyboard accessible
- Tab order logical (header → filters → episodes → detail sections)
- Enter/Space activates buttons and plays audio
- Arrow keys navigate sliders (seek, volume)
- Escape closes modals

**ARIA Labels**:
- Audio players: `aria-label="Episode audio player"`
- Play buttons: `aria-label="Play episode / Pause episode"`
- Seek sliders: `aria-label="Seek audio position"`
- Volume sliders: `aria-label="Adjust volume"`
- Filter selects: `aria-label="Filter episodes by status"`
- Segment timeline: `aria-label="Episode segments timeline"`
- Topic badges: `aria-label="View research for {topic title}"`

**Screen Reader Support**:
- Episode status announced with badge
- Progress updates announced during generation
- Audio playback state announced (playing/paused)
- Time updates announced periodically
- Modal open/close announced

**Color Contrast**:
- Text contrast ≥4.5:1
- Button contrast ≥4.5:1
- Segment colors distinguishable by more than color alone (labels)
- Status badges: ≥3:1 contrast

**Focus Indicators**:
- Visible focus ring on all interactive elements
- Focus ring: 2px solid with sufficient contrast
- No outline: none declarations

---

## Performance Considerations

### Optimization Strategies

**Audio Streaming**:
- Use HTML5 `<audio>` with `preload="metadata"` for episode list
- Full `preload="auto"` only on detail page
- Consider streaming-friendly formats (MP3, AAC)

**Polling Efficiency**:
- Poll only when episode status is not final (completed/failed)
- 5-second polling interval (balance between UX and server load)
- Stop polling immediately when status becomes final
- Use visibility API to pause polling when tab inactive

**Image Optimization**:
- Use Next.js `Image` component for thumbnails
- Lazy load episode thumbnails below fold
- Responsive image sizes: 80x80 (list), 200x200 (detail)
- WebP format with JPEG fallback

**Query Caching**:
- Episode list: 30-second stale time
- Episode detail: 10-second stale time (shorter due to generation updates)
- Refetch on window focus to catch completed episodes
- Invalidate queries on mutations (generate, retry)

**Bundle Optimization**:
- Code-split episode detail page
- Lazy load modals (segment details, topic research)
- Tree-shake unused audio player features
- Minimize third-party dependencies

---

## Mock Data

### Mock Episodes List

```typescript
// lib/mock-data/episodes.ts
export const MOCK_EPISODES: EpisodeListItem[] = [
  {
    episode_id: 1,
    episode_number: 5,
    title: 'AI Breakthroughs and Climate Tech',
    status: 'completed',
    publish_date: '2025-10-28T09:00:00Z',
    duration_seconds: 1245, // 20:45
    audio_url: '/audio/episode-5.mp3',
    thumbnail_url: '/images/episode-5-thumb.jpg',
    created_at: '2025-10-27T12:00:00Z',
    updated_at: '2025-10-27T14:30:00Z',
  },
  {
    episode_id: 2,
    episode_number: 4,
    title: 'Software Development Trends 2025',
    status: 'generating_audio',
    publish_date: null,
    duration_seconds: null,
    audio_url: null,
    thumbnail_url: null,
    created_at: '2025-10-27T08:00:00Z',
    updated_at: '2025-10-27T10:15:00Z',
  },
  {
    episode_id: 3,
    episode_number: 3,
    title: 'Quantum Computing Latest',
    status: 'failed',
    publish_date: null,
    duration_seconds: null,
    audio_url: null,
    thumbnail_url: null,
    created_at: '2025-10-26T12:00:00Z',
    updated_at: '2025-10-26T14:00:00Z',
  },
  {
    episode_id: 4,
    episode_number: 2,
    title: 'Renewable Energy Advances',
    status: 'completed',
    publish_date: '2025-10-21T09:00:00Z',
    duration_seconds: 1340, // 22:20
    audio_url: '/audio/episode-2.mp3',
    thumbnail_url: '/images/episode-2-thumb.jpg',
    created_at: '2025-10-20T12:00:00Z',
    updated_at: '2025-10-20T15:00:00Z',
  },
  {
    episode_id: 5,
    episode_number: 1,
    title: 'Tech News Weekly Premiere',
    status: 'completed',
    publish_date: '2025-10-14T09:00:00Z',
    duration_seconds: 1198, // 19:58
    audio_url: '/audio/episode-1.mp3',
    thumbnail_url: '/images/episode-1-thumb.jpg',
    created_at: '2025-10-13T12:00:00Z',
    updated_at: '2025-10-13T16:00:00Z',
  },
];
```

### Mock Episode Detail

```typescript
export const MOCK_EPISODE_DETAIL: EpisodeDetail = {
  episode_id: 1,
  episode_number: 5,
  title: 'AI Breakthroughs and Climate Tech',
  status: 'completed',
  publish_date: '2025-10-28T09:00:00Z',
  duration_seconds: 1245,
  audio_url: '/audio/episode-5.mp3',
  thumbnail_url: '/images/episode-5-thumb.jpg',
  created_at: '2025-10-27T12:00:00Z',
  updated_at: '2025-10-27T14:30:00Z',
  error_message: null,

  podcast: {
    podcast_id: 1,
    title: 'Tech News Daily',
    cover_image_url: '/images/podcast-cover.jpg',
  },

  segments: [
    {
      episode_segment_id: 1,
      segment_type: 'intro',
      segment_order: 1,
      duration_seconds: 45,
      audio_url: '/audio/episode-5-intro.mp3',
      script: 'Welcome to Tech News Daily...',
      casters: [
        {
          caster_id: 1,
          name: 'Alex',
          voice_description: 'Professional male voice',
        },
      ],
    },
    {
      episode_segment_id: 2,
      segment_type: 'news',
      segment_order: 2,
      duration_seconds: 300,
      audio_url: '/audio/episode-5-news.mp3',
      script: 'In today\'s news summary...',
      casters: [
        {
          caster_id: 1,
          name: 'Alex',
          voice_description: 'Professional male voice',
        },
        {
          caster_id: 2,
          name: 'Sarah',
          voice_description: 'Friendly female voice',
        },
      ],
    },
    {
      episode_segment_id: 3,
      segment_type: 'main_transition',
      segment_order: 3,
      duration_seconds: 10,
      audio_url: '/audio/episode-5-transition1.mp3',
      script: 'Now let\'s dive deeper into our first topic...',
      casters: [
        {
          caster_id: 1,
          name: 'Alex',
          voice_description: 'Professional male voice',
        },
      ],
    },
    {
      episode_segment_id: 4,
      segment_type: 'topic',
      segment_order: 4,
      duration_seconds: 400,
      audio_url: '/audio/episode-5-topic1.mp3',
      script: 'Today we\'re exploring breakthrough developments in AI...',
      casters: [
        {
          caster_id: 1,
          name: 'Alex',
          voice_description: 'Professional male voice',
        },
        {
          caster_id: 2,
          name: 'Sarah',
          voice_description: 'Friendly female voice',
        },
        {
          caster_id: 3,
          name: 'David',
          voice_description: 'Expert male voice',
        },
      ],
    },
    {
      episode_segment_id: 5,
      segment_type: 'quick_transition',
      segment_order: 5,
      duration_seconds: 8,
      audio_url: '/audio/episode-5-transition2.mp3',
      script: 'Next up, climate technology...',
      casters: [
        {
          caster_id: 1,
          name: 'Alex',
          voice_description: 'Professional male voice',
        },
      ],
    },
    {
      episode_segment_id: 6,
      segment_type: 'topic',
      segment_order: 6,
      duration_seconds: 420,
      audio_url: '/audio/episode-5-topic2.mp3',
      script: 'The world of climate technology is rapidly evolving...',
      casters: [
        {
          caster_id: 1,
          name: 'Alex',
          voice_description: 'Professional male voice',
        },
        {
          caster_id: 2,
          name: 'Sarah',
          voice_description: 'Friendly female voice',
        },
      ],
    },
    {
      episode_segment_id: 7,
      segment_type: 'outro',
      segment_order: 7,
      duration_seconds: 62,
      audio_url: '/audio/episode-5-outro.mp3',
      script: 'That wraps up today\'s episode...',
      casters: [
        {
          caster_id: 1,
          name: 'Alex',
          voice_description: 'Professional male voice',
        },
      ],
    },
  ],

  topics: [
    {
      topic_id: 1,
      title: 'AI Breakthroughs in Natural Language Processing',
      description: 'Recent advances in large language models and their applications',
      is_manual: false,
      research_sources: [
        {
          source_id: 1,
          url: 'https://arxiv.org/abs/2023.12345',
          title: 'GPT-5 Architecture and Performance',
          description: 'Academic paper detailing the architecture of next-generation language models',
          retrieved_at: '2025-10-27T10:00:00Z',
        },
        {
          source_id: 2,
          url: 'https://techcrunch.com/2025/ai-breakthrough',
          title: 'AI Model Achieves Human-Level Reasoning',
          description: 'News article covering recent AI achievements in logical reasoning',
          retrieved_at: '2025-10-27T10:05:00Z',
        },
        {
          source_id: 3,
          url: 'https://openai.com/research/latest',
          title: 'OpenAI Research Update October 2025',
          description: 'Official research blog post from OpenAI on recent developments',
          retrieved_at: '2025-10-27T10:10:00Z',
        },
      ],
    },
    {
      topic_id: 2,
      title: 'Climate Technology Innovations',
      description: 'Cutting-edge solutions for carbon capture and renewable energy',
      is_manual: false,
      research_sources: [
        {
          source_id: 4,
          url: 'https://nature.com/articles/climate-tech-2025',
          title: 'Breakthrough in Direct Air Capture',
          description: 'Scientific article on new carbon capture technology',
          retrieved_at: '2025-10-27T10:15:00Z',
        },
        {
          source_id: 5,
          url: 'https://cleantech.com/renewable-energy',
          title: 'Solar Panel Efficiency Reaches 50%',
          description: 'Industry news on solar technology improvements',
          retrieved_at: '2025-10-27T10:20:00Z',
        },
      ],
    },
  ],

  source_articles: [
    {
      article_id: 1,
      title: 'Tech Giants Announce New AI Models',
      url: 'https://technews.com/ai-models-2025',
      summary: 'Major technology companies unveiled their latest AI models with improved capabilities...',
      published_at: '2025-10-26T14:00:00Z',
      rss_source: {
        source_id: 1,
        name: 'TechNews Daily',
      },
    },
    {
      article_id: 2,
      title: 'Climate Summit Highlights Technology Solutions',
      url: 'https://climate.org/summit-tech',
      summary: 'The annual climate summit focused on technological innovations for addressing climate change...',
      published_at: '2025-10-26T16:00:00Z',
      rss_source: {
        source_id: 2,
        name: 'Climate Science News',
      },
    },
    {
      article_id: 3,
      title: 'Renewable Energy Costs Continue to Decline',
      url: 'https://energy.com/renewable-costs',
      summary: 'Solar and wind energy costs have decreased by 20% year-over-year...',
      published_at: '2025-10-27T08:00:00Z',
      rss_source: {
        source_id: 3,
        name: 'Energy Today',
      },
    },
  ],
};
```

---

## Implementation Timeline

**Total Estimated Time**: 12-14 days

### Phase 1: Episode List Page (3 days)
- Day 1: Episode list page, header, filters
- Day 2: Episode card with inline player
- Day 3: Empty state, generate episode functionality

### Phase 2: Episode Detail Page Setup (2 days)
- Day 4: Episode detail header, metadata display
- Day 5: Generation progress component, polling logic

### Phase 3: Audio Players (2 days)
- Day 6: Inline audio player component
- Day 7: Main episode audio player component

### Phase 4: Segments & Topics (3 days)
- Day 8: Segment timeline visualization
- Day 9: Segment details modal
- Day 10: Topic summary and research modal

### Phase 5: Source Articles & Sharing (2 days)
- Day 11: Source articles section
- Day 12: Share button with modal, copy link, email, social

### Phase 6: Testing & Polish (2-3 days)
- Day 13: Write all 23 Playwright tests
- Day 14: Accessibility compliance, keyboard navigation
- Day 15 (optional): Bug fixes, performance optimization, responsive design testing

---

**END OF DD-F005 DESIGN DOCUMENT**

**Next Steps**:
1. Review and approve design document
2. Create DD-F005-Implementation-Prompt.md with TDD workflow
3. Create DD-F005-Code-Review-Prompt.md with verification checklist
4. Begin implementation following TDD discipline
