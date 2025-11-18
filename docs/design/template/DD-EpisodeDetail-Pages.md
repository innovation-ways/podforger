# DD-EpisodeDetail-Pages: Episode Detail Pages Implementation

**Status**: Phase 1 - Design & Contract Definition
**Created**: 2025-11-17
**Author**: AI Development (Workflow A)
**Priority**: HIGH
**Complexity**: MEDIUM-HIGH (Risk Score: 25/50)

---

## Executive Summary

Implementation of two episode detail pages for PodForger:
1. **Public Episode Page** (`/episodes/[episode_id]`) - Priority
2. **Dashboard Episode Page** (`/(dashboard)/podcasts/[id]/episodes/[episode_id]`) - Existing UI, needs API integration

Both pages will share components and provide a rich, audio-focused user experience with episode playback, segment timeline, topics display, and source article viewing. The design follows an **Audio Editorial** aesthetic with warm gradients, waveform visualizations, and refined typography.

### Key Features
- ✅ Full episode audio streaming and download
- ✅ Interactive segment timeline with individual segment playback
- ✅ Topic cards with research source expansion
- ✅ Source article display with external links
- ✅ Authentication-based access control (public vs owner-only)
- ✅ Real-time status polling for in-progress episodes
- ✅ Responsive, accessible design with modern animations

### Success Metrics
- Episode detail page load time: <2s (p95)
- Audio playback start latency: <1s
- Segment click-to-play: <500ms
- Test coverage: 80%+ (required)
- Accessibility: WCAG 2.1 AA compliant

---

## Table of Contents

1. [Background & Context](#1-background--context)
2. [Current State Analysis](#2-current-state-analysis)
3. [Requirements](#3-requirements)
4. [Architecture & Design](#4-architecture--design)
5. [API Contracts](#5-api-contracts)
6. [Frontend Implementation](#6-frontend-implementation)
7. [Backend Implementation](#7-backend-implementation)
8. [Authentication & Authorization](#8-authentication--authorization)
9. [Testing Strategy](#9-testing-strategy)
10. [Implementation Plan](#10-implementation-plan)
11. [Risks & Mitigations](#11-risks--mitigations)
12. [Open Questions](#12-open-questions)

---

## 1. Background & Context

### 1.1 Project Overview
PodForger is an AI-powered podcast generation platform that automatically creates multi-speaker news podcasts from RSS feeds. Users can view episode details, play generated audio, inspect segments, review topics, and see source articles.

### 1.2 Current Status
- **Phase 2**: 90% complete (27/30 tasks)
- **Frontend**: UI components built but using MOCK data
- **Backend**: Episode API exists but missing topics and articles in response
- **Gap**: Episode detail pages need real API integration and enhanced functionality

### 1.3 Business Value
- **User Experience**: Provides transparency into AI-generated content
- **Content Discovery**: Helps users understand episode composition
- **Quality Assurance**: Allows podcast owners to review episodes before publishing
- **Engagement**: Interactive segment playback increases user engagement

### 1.4 Technical Context
- **Backend**: FastAPI 0.115+, Python 3.11+, PostgreSQL 15+, SQLAlchemy 2.0 (async)
- **Frontend**: Next.js 16, React 19, TypeScript 5.6+, Tailwind CSS 4, Framer Motion
- **Audio Storage**: Local filesystem (`/output/` directory with MinIO)
- **Authentication**: NextAuth.js with JWT, role-based access control

---

## 2. Current State Analysis

### 2.1 Existing Backend API

#### ✅ GET /api/v1/episodes/{episode_id}
**Status**: Implemented
**Location**: `backend/app/api/v1/episodes.py:124-162`
**Service**: `episode_service.get_episode_detail()`

**Current Response** (`EpisodeDetailResponse`):
```typescript
{
  episodeId: number;
  podcastId: number;
  podcastTitle: string;
  episodeNumber: number;
  title: string;
  description: string;
  status: EpisodeStatus;
  scriptContent: string;
  audioFilePath: string;
  audioDurationSeconds: number;
  audioFileSizeBytes: number;
  totalCostUsd: number;
  createdDate: string;
  completedDate: string;
  publishedDate: string;
  segments: EpisodeSegmentResponse[];  // ✅ INCLUDED
  articles: EpisodeArticleResponse[];  // ⚠️ EMPTY (TODO at line 478)
  // ❌ MISSING: topics field
}
```

**Issues Identified**:
1. **Topics NOT included** - No `topics` field in response schema or service implementation
2. **Articles TODO** - Returns empty array with TODO comment (line 478)
3. **Articles relationship exists** - `episode_articles` table exists but not queried

#### ✅ GET /api/v1/episodes/{episode_id}/segments
**Status**: Implemented (F058)
**Location**: `backend/app/api/v1/podcasts_f058.py:259-278`
**Service**: `episode_service.get_episode_segments()`

**Response**: Array of segment details with audio paths - **WORKING**

#### ✅ GET /api/v1/episodes/{episode_id}/download
**Status**: Implemented
**Location**: `backend/app/api/v1/episodes.py:411-477`
**Service**: `AudioFileService.generate_download_url()`

**Issues**:
- ❌ Uses S3 presigned URLs but config shows `STORAGE_MODE="local"`
- ❌ No streaming endpoint for local audio files
- ✅ 24-hour URL expiration implemented
- ✅ Authentication checks implemented

### 2.2 Database Schema Analysis

#### Episodes Table
```sql
CREATE TABLE episodes (
  episode_id SERIAL PRIMARY KEY,
  podcast_id INTEGER REFERENCES podcasts(podcast_id),
  episode_number INTEGER NOT NULL,
  title VARCHAR(500),
  description TEXT,
  status VARCHAR(50) NOT NULL,  -- 11 states
  audio_file_path VARCHAR(500),
  audio_duration_seconds INTEGER,
  audio_file_size_bytes BIGINT,
  script_content TEXT,
  total_cost_usd DECIMAL(10,4),
  created_date TIMESTAMP WITH TIME ZONE,
  completed_date TIMESTAMP WITH TIME ZONE,
  published_date TIMESTAMP WITH TIME ZONE,
  is_active BOOLEAN DEFAULT TRUE,
  archived_at TIMESTAMP WITH TIME ZONE
);
```

#### Topics Relationship
```sql
-- Many-to-Many relationship
CREATE TABLE episode_topics (
  episode_topic_id SERIAL PRIMARY KEY,
  episode_id INTEGER REFERENCES episodes(episode_id) ON DELETE CASCADE,
  topic_id INTEGER REFERENCES topics(topic_id) ON DELETE CASCADE,
  topic_order INTEGER NOT NULL,
  time_allocated_minutes INTEGER,
  assigned_date TIMESTAMP WITH TIME ZONE,
  UNIQUE(episode_id, topic_id)
);

-- Topics table
CREATE TABLE topics (
  topic_id SERIAL PRIMARY KEY,
  podcast_id INTEGER REFERENCES podcasts(podcast_id) ON DELETE CASCADE,
  used_in_episode_id INTEGER REFERENCES episodes(episode_id) ON DELETE SET NULL,
  topic_title VARCHAR(300) NOT NULL,
  topic_description TEXT,
  relevance_score INTEGER,
  topic_source VARCHAR(20),  -- 'manual', 'llm', 'search'
  is_used BOOLEAN DEFAULT FALSE,
  status VARCHAR(20),  -- 'active', 'used', 'archived'
  source_article_count INTEGER DEFAULT 0,
  created_date TIMESTAMP WITH TIME ZONE
);
```

#### Articles Relationship
```sql
CREATE TABLE episode_articles (
  episode_article_id SERIAL PRIMARY KEY,
  episode_id INTEGER REFERENCES episodes(episode_id) ON DELETE CASCADE,
  article_id INTEGER REFERENCES rss_articles(article_id) ON DELETE CASCADE,
  used_in_segment VARCHAR(50),
  assigned_date TIMESTAMP WITH TIME ZONE,
  UNIQUE(episode_id, article_id)
);
```

### 2.3 Audio Storage Analysis

**Current Setup**:
- **Storage Mode**: `STORAGE_MODE="local"` (development)
- **Base Path**: `/output/` directory
- **Service**: `LocalAudioStorageService`
- **File URIs**: `file:///output/episodes/ep123/final.wav`
- **Public URLs**: Configurable via `LOCAL_STORAGE_BASE_URL`

**Issues**:
- ❌ No HTTP endpoint for serving local audio files
- ❌ `AudioFileService` expects S3 URIs, incompatible with local `file://` URIs
- ✅ MinIO can be used as S3-compatible local storage (future)

### 2.4 Authentication Analysis

**Current Implementation**:
- JWT tokens via `get_current_user` dependency
- Role-based access: owner > editor > viewer
- `check_podcast_access()` validates user access to podcast

**Missing**:
- ❌ No check for `podcast.is_public` flag
- ❌ Public episodes should be accessible to ANY logged-in user if `is_public=true`
- ❌ Private episodes should only be accessible to podcast owner (`user_id` match)

### 2.5 Frontend Components

**Existing Components** (using mock data):
- ✅ `EpisodeDetailHeader` - Episode number, title, status, actions
- ✅ `EpisodeAudioPlayer` - HTML5 audio player with controls
- ✅ `EpisodeGenerationProgress` - Progress bar for in-progress episodes
- ✅ `SegmentTimeline` - Visual timeline + segment list
- ✅ `TopicSummary` - Topic badges + descriptions
- ✅ `SourceArticlesSection` - Article cards

**Enhancements Needed**:
- 🔄 Replace `EpisodeAudioPlayer` with `WaveformAudioPlayer` (audio editorial design)
- 🔄 Enhance `SegmentTimeline` to `InteractiveSegmentTimeline` with playback
- 🔄 Upgrade `TopicSummary` to `TopicCards` with expandable research sources
- ✅ Keep `SourceArticlesSection` (already good)

---

## 3. Requirements

### 3.1 Functional Requirements

#### FR-1: Episode Detail Display
- **FR-1.1**: Display episode metadata (number, title, status, dates, duration)
- **FR-1.2**: Show podcast title and cover image
- **FR-1.3**: Display episode description if available
- **FR-1.4**: Show generation cost if episode is completed

#### FR-2: Audio Playback
- **FR-2.1**: Stream full episode audio for completed episodes
- **FR-2.2**: Support play, pause, seek, volume controls
- **FR-2.3**: Display current time and total duration
- **FR-2.4**: Show visual waveform representation
- **FR-2.5**: Provide download button for audio file
- **FR-2.6**: Support individual segment playback

#### FR-3: Segment Timeline
- **FR-3.1**: Display visual timeline of all segments (proportional to duration)
- **FR-3.2**: Show segment type, order, and duration for each segment
- **FR-3.3**: Allow clicking on timeline to play specific segment
- **FR-3.4**: Highlight currently playing segment
- **FR-3.5**: Display segment list in grid format with type badges

#### FR-4: Topics Display
- **FR-4.1**: Show all topics discussed in episode
- **FR-4.2**: Display topic title and description
- **FR-4.3**: Show research sources for each topic (expandable)
- **FR-4.4**: Provide links to external research sources
- **FR-4.5**: Indicate topic relevance if available

#### FR-5: Source Articles
- **FR-5.1**: Display all RSS articles used in episode generation
- **FR-5.2**: Show article title, source, date, summary
- **FR-5.3**: Provide links to original articles
- **FR-5.4**: Indicate which segment used each article (if available)

#### FR-6: Authentication & Authorization
- **FR-6.1**: Require user to be logged in
- **FR-6.2**: For public podcasts (`is_public=true`), allow any logged-in user
- **FR-6.3**: For private podcasts (`is_public=false`), only allow podcast owner
- **FR-6.4**: Return 403 Forbidden for unauthorized access
- **FR-6.5**: Return 404 Not Found for non-existent episodes

#### FR-7: Real-time Updates
- **FR-7.1**: Poll episode status every 5 seconds for in-progress episodes
- **FR-7.2**: Pause polling when browser tab is not visible (Visibility API)
- **FR-7.3**: Resume polling when tab becomes visible
- **FR-7.4**: Update UI automatically when status changes

#### FR-8: Error Handling
- **FR-8.1**: Display error message for failed episodes
- **FR-8.2**: Show retry button for failed episodes (owner only)
- **FR-8.3**: Handle network errors gracefully with retry option
- **FR-8.4**: Show loading skeletons during data fetch

### 3.2 Non-Functional Requirements

#### NFR-1: Performance
- **NFR-1.1**: Page load time <2s (p95)
- **NFR-1.2**: Audio playback start latency <1s
- **NFR-1.3**: Segment click-to-play latency <500ms
- **NFR-1.4**: Smooth animations (60fps)

#### NFR-2: Accessibility
- **NFR-2.1**: WCAG 2.1 AA compliant
- **NFR-2.2**: Keyboard navigation support
- **NFR-2.3**: Screen reader compatibility
- **NFR-2.4**: Sufficient color contrast (4.5:1 minimum)
- **NFR-2.5**: Focus indicators on interactive elements

#### NFR-3: Responsiveness
- **NFR-3.1**: Mobile-first design (320px+)
- **NFR-3.2**: Tablet breakpoint (768px)
- **NFR-3.3**: Desktop breakpoint (1024px)
- **NFR-3.4**: Touch-friendly tap targets (44x44px minimum)

#### NFR-4: Browser Compatibility
- **NFR-4.1**: Chrome 100+ (primary)
- **NFR-4.2**: Firefox 100+
- **NFR-4.3**: Safari 15+
- **NFR-4.4**: Edge 100+

#### NFR-5: Security
- **NFR-5.1**: Validate all user inputs
- **NFR-5.2**: Sanitize episode content before display
- **NFR-5.3**: Use httpOnly cookies for authentication
- **NFR-5.4**: Prevent XSS attacks via proper escaping

---

## 4. Architecture & Design

### 4.1 System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Frontend (Next.js 16)                    │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌────────────────────────────────────────────────────┐     │
│  │  Public Page: /episodes/[episode_id]                │     │
│  │  - EpisodeDetailHeader                              │     │
│  │  - WaveformAudioPlayer                              │     │
│  │  - InteractiveSegmentTimeline                       │     │
│  │  - TopicCards                                       │     │
│  │  - SourceArticlesSection                            │     │
│  └────────────────────────────────────────────────────┘     │
│                                                               │
│  ┌────────────────────────────────────────────────────┐     │
│  │  Dashboard Page:                                    │     │
│  │  /(dashboard)/podcasts/[id]/episodes/[episode_id]   │     │
│  │  - Same components, different layout                │     │
│  └────────────────────────────────────────────────────┘     │
│                                                               │
└───────────────────────┬─────────────────────────────────────┘
                        │ HTTP/REST API
                        │
┌───────────────────────▼─────────────────────────────────────┐
│                   Backend (FastAPI)                          │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌──────────────────────────────────────────────────┐       │
│  │  API Endpoints                                    │       │
│  │  - GET /api/v1/episodes/{id}                     │       │
│  │  - GET /api/v1/episodes/{id}/segments            │       │
│  │  - GET /api/v1/episodes/{id}/audio (NEW)         │       │
│  │  - GET /api/v1/episodes/{id}/segments/{id}/audio │       │
│  └──────────────────────────────────────────────────┘       │
│                                                               │
│  ┌──────────────────────────────────────────────────┐       │
│  │  Services                                         │       │
│  │  - EpisodeService (enhanced)                     │       │
│  │  - AudioStreamingService (NEW)                   │       │
│  │  - TopicService (existing)                       │       │
│  │  - ArticleService (existing)                     │       │
│  └──────────────────────────────────────────────────┘       │
│                                                               │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│                PostgreSQL Database (15+)                     │
│  - episodes, episode_segments                                │
│  - topics, episode_topics                                    │
│  - rss_articles, episode_articles                            │
│  - podcasts                                                  │
└─────────────────────────────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│          Local Audio Storage (/output/)                      │
│  - Episode audio: /output/episodes/ep123/final.wav          │
│  - Segment audio: /output/episodes/ep123/segments/seg1.wav  │
└─────────────────────────────────────────────────────────────┘
```

### 4.2 Component Hierarchy

```
EpisodeDetailPage
├── EpisodeDetailHeader
│   ├── Episode metadata (number, title, status)
│   ├── Status badge
│   ├── Publication date
│   ├── Duration display
│   └── Action buttons (Play, Download, Share, Retry)
│
├── WaveformAudioPlayer (if completed)
│   ├── Waveform visualization (100 bars)
│   ├── Playback controls (play/pause, seek)
│   ├── Volume controls
│   ├── Time display (current/total)
│   └── Skip forward/backward (±10s)
│
├── InteractiveSegmentTimeline (if completed)
│   ├── Visual timeline bar (proportional segments)
│   ├── Segment cards grid
│   ├── Segment playback controls
│   └── Segment type badges
│
├── TopicCards (if topics available)
│   ├── Topic title & description
│   ├── Research sources (expandable)
│   ├── External links
│   └── Sparkles icon decoration
│
└── SourceArticlesSection (if articles available)
    ├── Article cards
    ├── Article metadata (title, source, date)
    ├── Summary text
    └── External links
```

### 4.3 Data Flow

```
User Navigation
      │
      ▼
┌──────────────────────┐
│ Next.js Page Load    │
│ - Server Component   │
│ - Fetch episode data │
└──────────────────────┘
      │
      ▼
┌──────────────────────┐
│ API Call             │
│ GET /episodes/{id}   │
└──────────────────────┘
      │
      ▼
┌──────────────────────┐
│ Backend Processing   │
│ 1. Authenticate user │
│ 2. Check access      │
│ 3. Query episode     │
│ 4. Query segments    │
│ 5. Query topics      │◄─── NEW
│ 6. Query articles    │◄─── ENHANCED
└──────────────────────┘
      │
      ▼
┌──────────────────────┐
│ Response JSON        │
│ - Episode metadata   │
│ - Segments array     │
│ - Topics array       │◄─── NEW
│ - Articles array     │
└──────────────────────┘
      │
      ▼
┌──────────────────────┐
│ Client Hydration     │
│ - Render components  │
│ - Setup audio player │
│ - Start polling      │◄─── If in-progress
└──────────────────────┘
```

### 4.4 Audio Streaming Flow

```
User Clicks Play
      │
      ▼
┌──────────────────────┐
│ Frontend Request     │
│ GET /episodes/{id}/  │
│     audio            │
└──────────────────────┘
      │
      ▼
┌──────────────────────┐
│ Backend              │
│ 1. Authenticate      │
│ 2. Check access      │
│ 3. Verify audio path │
│ 4. Parse file:// URI │
└──────────────────────┘
      │
      ▼
┌──────────────────────┐
│ FileResponse         │
│ - Stream audio bytes │
│ - Content-Type: mp3  │
│ - Accept-Ranges      │
└──────────────────────┘
      │
      ▼
┌──────────────────────┐
│ HTML5 Audio Element  │
│ - Progressive load   │
│ - Seek support       │
│ - Playback controls  │
└──────────────────────┘
```

---

## 5. API Contracts

### 5.1 Enhanced Episode Detail Response

**Endpoint**: `GET /api/v1/episodes/{episode_id}`

**Request**:
```http
GET /api/v1/episodes/42 HTTP/1.1
Authorization: Bearer {jwt_token}
```

**Response** (Enhanced):
```typescript
{
  "episodeId": 42,
  "podcastId": 10,
  "podcastTitle": "Tech News Daily",
  "podcastCoverUrl": "/api/v1/podcasts/10/cover",  // NEW
  "episodeNumber": 15,
  "title": "AI Breakthroughs in Healthcare",
  "description": "Discussion of recent AI advances...",
  "status": "completed",
  "scriptContent": "...",
  "audioFilePath": "file:///output/episodes/ep42/final.mp3",
  "audioStreamUrl": "/api/v1/episodes/42/audio",  // NEW
  "audioDurationSeconds": 1850,
  "audioFileSizeBytes": 14800000,
  "totalCostUsd": 2.45,
  "createdDate": "2025-11-15T10:00:00Z",
  "completedDate": "2025-11-15T10:25:00Z",
  "publishedDate": "2025-11-15T12:00:00Z",

  "segments": [
    {
      "segmentId": 201,
      "episodeId": 42,
      "topicId": 501,
      "segmentType": "intro",
      "segmentOrder": 1,
      "scriptText": "Welcome to Tech News Daily...",
      "participatingCasters": [1, 2],
      "audioFilePath": "file:///output/episodes/ep42/segments/seg1.mp3",
      "audioStreamUrl": "/api/v1/episodes/42/segments/201/audio",  // NEW
      "durationSeconds": 45,
      "status": "completed",
      "llmConfigId": 3,
      "llmCost": 0.12,
      "createdAt": "2025-11-15T10:05:00Z",
      "updatedAt": "2025-11-15T10:06:00Z"
    },
    // ... more segments
  ],

  "topics": [  // NEW - Previously missing
    {
      "topicId": 501,
      "podcastId": 10,
      "title": "AI in Medical Diagnosis",
      "description": "Recent breakthroughs in AI-powered medical imaging and diagnosis",
      "topicSource": "llm",
      "isUsed": true,
      "usedInEpisodeId": 42,
      "status": "used",
      "relevanceScore": 95,
      "sourceArticleCount": 3,
      "createdDate": "2025-11-14T15:00:00Z",
      "researchSources": [  // NEW - From research_sources if available
        {
          "sourceId": 1001,
          "url": "https://example.com/ai-diagnosis-breakthrough",
          "title": "AI System Achieves 98% Accuracy in Cancer Detection",
          "description": "New deep learning model...",
          "retrievedAt": "2025-11-14T14:00:00Z"
        }
      ]
    }
  ],

  "articles": [  // ENHANCED - Previously empty TODO
    {
      "articleId": 7823,
      "title": "Breakthrough in AI-Powered Cancer Detection",
      "url": "https://example.com/article/ai-cancer-detection",
      "summary": "Researchers at Stanford developed...",
      "publishedAt": "2025-11-14T08:00:00Z",
      "rssSource": {
        "sourceId": 45,
        "sourceName": "MIT Technology Review"
      },
      "usedInSegment": "topic",  // NEW - Which segment type used this
      "assignedDate": "2025-11-15T10:02:00Z"
    }
  ]
}
```

**Status Codes**:
- `200 OK` - Success
- `401 Unauthorized` - Not authenticated
- `403 Forbidden` - No access to podcast
- `404 Not Found` - Episode not found

### 5.2 Audio Streaming Endpoint (NEW)

**Endpoint**: `GET /api/v1/episodes/{episode_id}/audio`

**Purpose**: Stream episode audio file via HTTP (supports range requests)

**Request**:
```http
GET /api/v1/episodes/42/audio HTTP/1.1
Authorization: Bearer {jwt_token}
Range: bytes=0-1023  // Optional, for seeking
```

**Response**:
```http
HTTP/1.1 206 Partial Content
Content-Type: audio/mpeg
Content-Length: 14800000
Accept-Ranges: bytes
Content-Range: bytes 0-1023/14800000
Cache-Control: public, max-age=3600

{binary audio data}
```

**Status Codes**:
- `200 OK` - Full content
- `206 Partial Content` - Range request
- `401 Unauthorized` - Not authenticated
- `403 Forbidden` - No access
- `404 Not Found` - Audio file not found
- `416 Range Not Satisfiable` - Invalid range

### 5.3 Segment Audio Streaming (NEW)

**Endpoint**: `GET /api/v1/episodes/{episode_id}/segments/{segment_id}/audio`

**Purpose**: Stream individual segment audio

**Request**:
```http
GET /api/v1/episodes/42/segments/201/audio HTTP/1.1
Authorization: Bearer {jwt_token}
```

**Response**: Same as episode audio streaming

### 5.4 Access Control Enhancement

**Endpoint**: All episode endpoints

**Logic**:
```python
async def check_episode_access(user_id: int, episode_id: int) -> bool:
    """
    Check if user can access episode.

    Rules:
    1. Get episode and podcast
    2. If podcast.is_public == True → Allow ANY logged-in user
    3. If podcast.is_public == False → Only allow podcast.user_id == user_id
    """
    episode = await get_episode(episode_id)
    podcast = await get_podcast(episode.podcast_id)

    if podcast.is_public:
        return True  # Any authenticated user
    else:
        return podcast.user_id == user_id  # Only owner
```

---

## 6. Frontend Implementation

### 6.1 Component Specifications

#### 6.1.1 EpisodeDetailHeader
**File**: `frontend/components/episodes/EpisodeDetailHeader.tsx`

**Props**:
```typescript
interface EpisodeDetailHeaderProps {
  episode: EpisodeDetailResponse;
  isPlaying?: boolean;
  onPlayPause?: () => void;
  onDownload?: () => void;
  onShare?: () => void;
}
```

**Features**:
- Episode number and status badge
- Episode title (Fraunces font, 4xl-6xl)
- Publication date and duration metadata
- Decorative waveform SVG background
- Action buttons (Play, Download, Share, Retry)
- Gradient background with warm tones
- Framer Motion animations (fade in, slide up)

**Accessibility**:
- Semantic HTML (`<header>`, `<h1>`)
- ARIA labels for buttons
- Focus indicators
- Screen reader announcements for status

#### 6.1.2 WaveformAudioPlayer
**File**: `frontend/components/episodes/WaveformAudioPlayer.tsx`

**Props**:
```typescript
interface WaveformAudioPlayerProps {
  audioUrl: string;
  episodeTitle: string;
  durationSeconds?: number;
}
```

**Features**:
- 100-bar waveform visualization
- Interactive bars (click to seek)
- Play/pause, skip ±10s, volume controls
- Time display (current/total)
- HTML5 audio element
- Framer Motion animations for bars
- Gradient play button
- Range slider for volume

**State Management**:
```typescript
const [isPlaying, setIsPlaying] = useState(false);
const [currentTime, setCurrentTime] = useState(0);
const [duration, setDuration] = useState(0);
const [volume, setVolume] = useState(1);
const [isMuted, setIsMuted] = useState(false);
```

**Audio Events**:
- `timeupdate` → Update current time
- `loadedmetadata` → Set duration
- `ended` → Stop playback
- `error` → Handle errors

#### 6.1.3 InteractiveSegmentTimeline
**File**: `frontend/components/episodes/InteractiveSegmentTimeline.tsx`

**Props**:
```typescript
interface InteractiveSegmentTimelineProps {
  segments: EpisodeSegmentResponse[];
  onSegmentPlay?: (segment: EpisodeSegmentResponse) => void;
}
```

**Features**:
- Visual timeline (proportional segment widths)
- Segment cards grid (responsive: 1/2/3 columns)
- Hover tooltips with segment type
- Play button overlay on hover
- Color-coded by segment type
- Framer Motion animations (stagger, hover effects)

**Segment Colors**:
```typescript
const segmentColors = {
  intro: { bg: 'bg-blue-500/10', border: 'border-blue-500/30', text: 'text-blue-700' },
  news: { bg: 'bg-green-500/10', border: 'border-green-500/30', text: 'text-green-700' },
  topic: { bg: 'bg-purple-500/10', border: 'border-purple-500/30', text: 'text-purple-700' },
  // ... etc
};
```

#### 6.1.4 TopicCards
**File**: `frontend/components/episodes/TopicCards.tsx`

**Props**:
```typescript
interface TopicCardsProps {
  topics: EpisodeTopic[];
}
```

**Features**:
- 2-column responsive grid
- Expandable research sources
- Gradient top accent bar
- External link icons
- Sparkles icon header
- Framer Motion animations (stagger, expand/collapse)

**State**:
```typescript
const [expandedTopic, setExpandedTopic] = useState<number | null>(null);
```

**Interaction**:
- Click topic title → Expand/collapse sources
- Click research link → Open in new tab
- Hover title → Slide effect

#### 6.1.5 SourceArticlesSection
**File**: `frontend/components/episodes/SourceArticlesSection.tsx` (existing)

**Props**:
```typescript
interface SourceArticlesSectionProps {
  articles: SourceArticle[];
}
```

**Features**:
- Article cards with metadata
- RSS source badge
- Published date
- Summary text (line-clamp-3)
- External link button
- Responsive grid layout

### 6.2 API Client Integration

**File**: `frontend/lib/api/episodes.ts`

```typescript
import { apiClient } from './client';
import type {
  EpisodeDetailResponse,
  EpisodeSegmentResponse
} from '@/lib/types/episode';

export const episodesApi = {
  /**
   * Get episode detail with all relationships
   */
  getEpisodeDetail: async (episodeId: number): Promise<EpisodeDetailResponse> => {
    const response = await apiClient.get(`/episodes/${episodeId}`);
    return response.data;
  },

  /**
   * Get episode segments
   */
  getEpisodeSegments: async (episodeId: number): Promise<EpisodeSegmentResponse[]> => {
    const response = await apiClient.get(`/episodes/${episodeId}/segments`);
    return response.data;
  },

  /**
   * Get episode audio stream URL
   */
  getEpisodeAudioUrl: (episodeId: number): string => {
    return `/api/v1/episodes/${episodeId}/audio`;
  },

  /**
   * Get segment audio stream URL
   */
  getSegmentAudioUrl: (episodeId: number, segmentId: number): string => {
    return `/api/v1/episodes/${episodeId}/segments/${segmentId}/audio`;
  },

  /**
   * Retry failed episode
   */
  retryEpisode: async (episodeId: number): Promise<void> => {
    await apiClient.post(`/episodes/${episodeId}/retry`);
  }
};
```

### 6.3 React Query Hooks

**File**: `frontend/lib/hooks/useEpisodeQuery.ts`

```typescript
import { useQuery } from '@tanstack/react-query';
import { episodesApi } from '@/lib/api/episodes';

export function useEpisodeQuery(episodeId: number) {
  return useQuery({
    queryKey: ['episode', episodeId],
    queryFn: () => episodesApi.getEpisodeDetail(episodeId),
    staleTime: 30000, // 30 seconds
    retry: 3,
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
  });
}

export function useEpisodeSegmentsQuery(episodeId: number) {
  return useQuery({
    queryKey: ['episode', episodeId, 'segments'],
    queryFn: () => episodesApi.getEpisodeSegments(episodeId),
    staleTime: 60000, // 1 minute
  });
}
```

### 6.4 TypeScript Types

**File**: `frontend/lib/types/episode.ts` (enhanced)

```typescript
// Import generated types from OpenAPI
import type { components } from '@/src/types/api/episodes.generated';
import type { components as topicComponents } from '@/src/types/api/topics.generated';

// Enhanced types with additional fields
export interface EpisodeDetailResponseEnhanced extends components['schemas']['EpisodeDetailResponse'] {
  podcastCoverUrl?: string;  // NEW
  audioStreamUrl?: string;   // NEW
  topics: EpisodeTopic[];    // NEW
}

export interface EpisodeSegmentResponseEnhanced extends components['schemas']['EpisodeSegmentResponse'] {
  audioStreamUrl?: string;   // NEW
}

export interface EpisodeTopic extends topicComponents['schemas']['TopicResponse'] {
  researchSources: ResearchSource[];  // NEW
}

export interface ResearchSource {
  sourceId: number;
  url: string;
  title: string;
  description: string;
  retrievedAt: string;
}

export interface SourceArticleEnhanced {
  articleId: number;
  title: string;
  url: string;
  summary: string;
  publishedAt: string;
  rssSource: {
    sourceId: number;
    sourceName: string;
  };
  usedInSegment?: string;    // NEW
  assignedDate?: string;
}
```

---

## 7. Backend Implementation

### 7.1 Service Layer Enhancements

#### 7.1.1 EpisodeService.get_episode_detail() Enhancement

**File**: `backend/app/services/episode_service.py`

**Current Implementation** (lines 399-483):
```python
async def get_episode_detail(self, episode_id: int) -> Dict:
    # ... existing code ...

    return {
        # ... existing fields ...
        "segments": [...],
        "articles": [],  # TODO: Add article relationship
        # MISSING: topics field
    }
```

**Enhanced Implementation**:
```python
async def get_episode_detail(self, episode_id: int) -> Dict:
    """
    Get detailed episode information with all relationships.

    NEW: Includes topics and articles
    """
    from sqlalchemy.orm import selectinload
    from app.models.episode import EpisodeSegment
    from app.models.topic import Topic, EpisodeTopic
    from app.models.rss_article import RSSArticle
    from app.models.podcast import Podcast

    # Query episode with podcast
    query = (
        select(Episode, Podcast.title, Podcast.cover_image)
        .join(Podcast, Episode.podcast_id == Podcast.podcast_id)
        .where(Episode.episode_id == episode_id)
    )

    result = await self.session.execute(query)
    row = result.one_or_none()

    if not row:
        raise ValueError(f"Episode {episode_id} not found")

    episode, podcast_title, podcast_cover_image = row

    # Get segments
    segments_query = (
        select(EpisodeSegment)
        .where(EpisodeSegment.episode_id == episode_id)
        .order_by(EpisodeSegment.segment_order)
    )
    segments_result = await self.session.execute(segments_query)
    segments = segments_result.scalars().all()

    # NEW: Get topics via episode_topics junction table
    topics_query = (
        select(Topic)
        .join(EpisodeTopic, Topic.topic_id == EpisodeTopic.topic_id)
        .where(EpisodeTopic.episode_id == episode_id)
        .order_by(EpisodeTopic.topic_order)
    )
    topics_result = await self.session.execute(topics_query)
    topics = topics_result.scalars().all()

    # NEW: Get articles via episode_articles junction table
    articles_query = (
        select(
            RSSArticle,
            EpisodeArticle.used_in_segment,
            EpisodeArticle.assigned_date
        )
        .join(EpisodeArticle, RSSArticle.article_id == EpisodeArticle.article_id)
        .join(RSSSource, RSSArticle.source_id == RSSSource.source_id)
        .where(EpisodeArticle.episode_id == episode_id)
    )
    articles_result = await self.session.execute(articles_query)
    articles_rows = articles_result.all()

    # Build response
    response = {
        "episode_id": episode.episode_id,
        "podcast_id": episode.podcast_id,
        "podcast_title": podcast_title,
        "podcast_cover_url": f"/api/v1/podcasts/{episode.podcast_id}/cover" if podcast_cover_image else None,
        "episode_number": episode.episode_number,
        "title": episode.title,
        "description": episode.description,
        "status": episode.status,
        "script_content": episode.script_content,
        "audio_file_path": episode.audio_file_path,
        "audio_stream_url": f"/api/v1/episodes/{episode.episode_id}/audio" if episode.audio_file_path else None,
        "audio_duration_seconds": episode.audio_duration_seconds,
        "audio_file_size_bytes": episode.audio_file_size_bytes,
        "total_cost_usd": float(episode.total_cost_usd) if episode.total_cost_usd else 0.0,
        "created_date": episode.created_date.isoformat() if episode.created_date else None,
        "completed_date": episode.completed_date.isoformat() if episode.completed_date else None,
        "published_date": episode.published_date.isoformat() if episode.published_date else None,

        "segments": [
            {
                "segment_id": seg.segment_id,
                "episode_id": seg.episode_id,
                "topic_id": seg.topic_id,
                "segment_type": seg.segment_type,
                "segment_order": seg.segment_order,
                "script_text": seg.script_text,
                "participating_casters": seg.participating_casters,
                "audio_file_path": seg.audio_file_path,
                "audio_stream_url": f"/api/v1/episodes/{episode.episode_id}/segments/{seg.segment_id}/audio" if seg.audio_file_path else None,
                "duration_seconds": seg.audio_duration_seconds,
                "status": seg.status,
                "llm_config_id": seg.llm_config_id,
                "llm_cost": seg.llm_cost,
                "created_at": seg.created_at,
                "updated_at": seg.updated_at,
            }
            for seg in segments
        ],

        # NEW: Topics with research sources (if available)
        "topics": [
            {
                "topic_id": topic.topic_id,
                "podcast_id": topic.podcast_id,
                "title": topic.topic_title,
                "description": topic.topic_description,
                "topic_source": topic.topic_source,
                "is_used": topic.is_used,
                "used_in_episode_id": topic.used_in_episode_id,
                "status": topic.status,
                "relevance_score": topic.relevance_score,
                "source_article_count": topic.source_article_count,
                "created_date": topic.created_date.isoformat() if topic.created_date else None,
                "research_sources": []  # TODO: Implement research_sources if table exists
            }
            for topic in topics
        ],

        # NEW: Articles with RSS source and usage info
        "articles": [
            {
                "article_id": article.article_id,
                "title": article.title,
                "url": article.url,
                "summary": article.summary or article.content[:500] if article.content else "",
                "published_at": article.published_at.isoformat() if article.published_at else None,
                "rss_source": {
                    "source_id": article.rss_source.source_id,
                    "source_name": article.rss_source.name
                },
                "used_in_segment": used_in_segment,
                "assigned_date": assigned_date.isoformat() if assigned_date else None,
            }
            for article, used_in_segment, assigned_date in articles_rows
        ]
    }

    logger.info(
        "episode_detail_retrieved",
        episode_id=episode_id,
        segments_count=len(segments),
        topics_count=len(topics),
        articles_count=len(articles_rows)
    )

    return response
```

**Changes**:
- ✅ Add topics query via `episode_topics` junction table
- ✅ Add articles query via `episode_articles` junction table with RSS source JOIN
- ✅ Add `podcast_cover_url` field
- ✅ Add `audio_stream_url` fields for episode and segments
- ✅ Include `used_in_segment` and `assigned_date` for articles
- ✅ Log counts for debugging

#### 7.1.2 AudioStreamingService (NEW)

**File**: `backend/app/services/audio_streaming_service.py` (create new)

```python
"""
Audio Streaming Service

Serves local audio files via HTTP with range request support for seeking.
"""

from pathlib import Path
from typing import Tuple, Optional
from fastapi import HTTPException, status
from fastapi.responses import FileResponse
import structlog

logger = structlog.get_logger(__name__)


class AudioStreamingService:
    """
    Service for streaming local audio files.

    Features:
    - Stream audio files from /output directory
    - Support range requests for seeking
    - Validate file:// URIs
    - Security: Prevent path traversal
    """

    def __init__(self, base_path: str = "/output"):
        self.base_path = Path(base_path)

        if not self.base_path.exists():
            logger.warning("audio_base_path_missing", path=str(self.base_path))
            # Create directory if missing
            self.base_path.mkdir(parents=True, exist_ok=True)

        logger.info("audio_streaming_service_initialized", base_path=str(self.base_path))

    def parse_file_uri(self, file_uri: str) -> Path:
        """
        Parse file:// URI to absolute path.

        Args:
            file_uri: File URI (file:///output/episodes/ep42/final.mp3)

        Returns:
            Absolute Path object

        Raises:
            ValueError: If URI is invalid or path traversal detected
        """
        if not file_uri.startswith("file://"):
            raise ValueError(f"Invalid file URI: {file_uri}")

        # Remove file:// prefix
        file_path_str = file_uri[7:]  # Skip "file://"
        file_path = Path(file_path_str)

        # Security: Resolve path and check it's within base_path
        try:
            resolved_path = file_path.resolve()

            # Check if resolved path is within base_path
            # This prevents path traversal attacks
            resolved_path.relative_to(self.base_path.resolve())

            return resolved_path
        except (ValueError, RuntimeError) as e:
            logger.error(
                "path_traversal_detected",
                file_uri=file_uri,
                base_path=str(self.base_path),
                error=str(e)
            )
            raise ValueError(f"Path traversal detected or invalid path: {file_uri}")

    async def stream_audio_file(self, file_uri: str) -> FileResponse:
        """
        Stream audio file with range request support.

        Args:
            file_uri: File URI from database

        Returns:
            FileResponse with audio data

        Raises:
            HTTPException: 404 if file not found
        """
        try:
            file_path = self.parse_file_uri(file_uri)
        except ValueError as e:
            logger.error("invalid_file_uri", file_uri=file_uri, error=str(e))
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid file URI: {str(e)}"
            )

        if not file_path.exists():
            logger.warning("audio_file_not_found", file_path=str(file_path))
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Audio file not found"
            )

        # Determine content type
        content_type = self._get_content_type(file_path)

        logger.info(
            "streaming_audio_file",
            file_path=str(file_path),
            size_bytes=file_path.stat().st_size,
            content_type=content_type
        )

        # Return FileResponse with range support
        return FileResponse(
            path=file_path,
            media_type=content_type,
            headers={
                "Accept-Ranges": "bytes",
                "Cache-Control": "public, max-age=3600",  # 1 hour cache
                "Content-Disposition": f'inline; filename="{file_path.name}"'
            }
        )

    def _get_content_type(self, file_path: Path) -> str:
        """Determine audio content type from file extension."""
        extension = file_path.suffix.lower()

        content_types = {
            ".mp3": "audio/mpeg",
            ".wav": "audio/wav",
            ".ogg": "audio/ogg",
            ".m4a": "audio/mp4",
            ".aac": "audio/aac",
            ".flac": "audio/flac"
        }

        return content_types.get(extension, "audio/mpeg")  # Default to MP3
```

**Features**:
- ✅ Parse `file://` URIs safely
- ✅ Prevent path traversal attacks
- ✅ Support range requests (for seeking)
- ✅ Auto-detect content type
- ✅ Cache headers (1 hour)
- ✅ Logging for debugging

### 7.2 API Endpoint Implementations

#### 7.2.1 Audio Streaming Endpoint (NEW)

**File**: `backend/app/api/v1/episodes.py`

```python
@router.get(
    "/{episode_id}/audio",
    summary="Stream episode audio",
    description="Stream episode audio file with range request support",
    response_class=FileResponse
)
async def stream_episode_audio(
    episode_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FileResponse:
    """
    Stream episode audio file.

    Supports range requests for seeking.
    Requires user to have access to the episode's podcast.
    """
    logger.info("stream_episode_audio_request", episode_id=episode_id)

    service = EpisodeService(db)

    # Get episode to check access and audio path
    try:
        episode_detail = await service.get_episode_detail(episode_id)
    except ValueError as e:
        logger.warning("episode_not_found", episode_id=episode_id)
        raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail=str(e))

    # Check access (respecting is_public flag)
    has_access = await service.check_episode_access(
        current_user.user_id, episode_id
    )
    if not has_access:
        logger.warning("access_denied", user_id=current_user.user_id, episode_id=episode_id)
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this episode"
        )

    # Check audio file exists
    if not episode_detail.get("audio_file_path"):
        logger.warning("no_audio_file", episode_id=episode_id)
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Episode audio file not available"
        )

    # Stream audio file
    from app.services.audio_streaming_service import AudioStreamingService

    audio_service = AudioStreamingService(base_path=settings.LOCAL_STORAGE_PATH)

    return await audio_service.stream_audio_file(episode_detail["audio_file_path"])
```

#### 7.2.2 Segment Audio Streaming (NEW)

**File**: `backend/app/api/v1/episodes.py`

```python
@router.get(
    "/{episode_id}/segments/{segment_id}/audio",
    summary="Stream segment audio",
    description="Stream individual segment audio file",
    response_class=FileResponse
)
async def stream_segment_audio(
    episode_id: int,
    segment_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FileResponse:
    """
    Stream segment audio file.

    Supports range requests for seeking.
    Requires user to have access to the episode's podcast.
    """
    logger.info("stream_segment_audio_request", episode_id=episode_id, segment_id=segment_id)

    from app.models.episode import EpisodeSegment
    from app.services.audio_streaming_service import AudioStreamingService

    service = EpisodeService(db)

    # Check episode access first
    has_access = await service.check_episode_access(current_user.user_id, episode_id)
    if not has_access:
        logger.warning("access_denied", user_id=current_user.user_id, episode_id=episode_id)
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this episode"
        )

    # Get segment
    result = await db.execute(
        select(EpisodeSegment).where(
            EpisodeSegment.segment_id == segment_id,
            EpisodeSegment.episode_id == episode_id
        )
    )
    segment = result.scalar_one_or_none()

    if not segment:
        logger.warning("segment_not_found", segment_id=segment_id, episode_id=episode_id)
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Segment not found"
        )

    if not segment.audio_file_path:
        logger.warning("no_segment_audio", segment_id=segment_id)
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Segment audio file not available"
        )

    # Stream segment audio
    audio_service = AudioStreamingService(base_path=settings.LOCAL_STORAGE_PATH)

    return await audio_service.stream_audio_file(segment.audio_file_path)
```

#### 7.2.3 Enhanced Access Control

**File**: `backend/app/services/episode_service.py`

```python
async def check_episode_access(self, user_id: int, episode_id: int) -> bool:
    """
    Check if user can access episode based on podcast.is_public flag.

    Rules:
    - If podcast.is_public == True: Any authenticated user can access
    - If podcast.is_public == False: Only podcast owner can access

    Args:
        user_id: User ID from JWT token
        episode_id: Episode ID to check

    Returns:
        True if user has access, False otherwise
    """
    from app.models.podcast import Podcast

    # Get episode and podcast
    result = await self.session.execute(
        select(Episode, Podcast.is_public, Podcast.user_id)
        .join(Podcast, Episode.podcast_id == Podcast.podcast_id)
        .where(Episode.episode_id == episode_id)
    )

    row = result.one_or_none()

    if not row:
        return False  # Episode not found

    episode, is_public, podcast_owner_id = row

    # Public podcast: Allow any authenticated user
    if is_public:
        logger.debug(
            "episode_access_granted_public",
            episode_id=episode_id,
            user_id=user_id
        )
        return True

    # Private podcast: Only allow owner
    if podcast_owner_id == user_id:
        logger.debug(
            "episode_access_granted_owner",
            episode_id=episode_id,
            user_id=user_id
        )
        return True

    logger.warning(
        "episode_access_denied",
        episode_id=episode_id,
        user_id=user_id,
        is_public=is_public,
        podcast_owner_id=podcast_owner_id
    )
    return False
```

### 7.3 Schema Updates

**File**: `backend/app/schemas/episode.py`

```python
# Add new fields to existing schemas

class EpisodeDetailResponse(BaseModel):
    """Detailed episode information with relationships."""

    # ... existing fields ...

    # NEW: Additional URLs
    podcast_cover_url: Optional[str] = Field(None, serialization_alias="podcastCoverUrl")
    audio_stream_url: Optional[str] = Field(None, serialization_alias="audioStreamUrl")

    # Existing
    segments: List[EpisodeSegmentResponse]

    # NEW: Topics relationship
    topics: List[TopicResponse] = Field(default_factory=list)

    # ENHANCED: Articles relationship (was empty before)
    articles: List[ArticleResponse]

    model_config = ConfigDict(from_attributes=True)


class EpisodeSegmentResponse(BaseModel):
    """Schema for episode segment response."""

    # ... existing fields ...

    # NEW: Segment audio stream URL
    audio_stream_url: Optional[str] = Field(None, serialization_alias="audioStreamUrl")

    model_config = ConfigDict(from_attributes=True)


# NEW: Article response schema
class ArticleResponse(BaseModel):
    """Episode article information."""

    article_id: int = Field(..., serialization_alias="articleId")
    title: str
    url: str
    summary: str
    published_at: Optional[str] = Field(None, serialization_alias="publishedAt")
    rss_source: RSSSourceInfo = Field(..., serialization_alias="rssSource")
    used_in_segment: Optional[str] = Field(None, serialization_alias="usedInSegment")
    assigned_date: Optional[str] = Field(None, serialization_alias="assignedDate")

    model_config = ConfigDict(from_attributes=True)


class RSSSourceInfo(BaseModel):
    """RSS source information."""

    source_id: int = Field(..., serialization_alias="sourceId")
    source_name: str = Field(..., serialization_alias="sourceName")

    model_config = ConfigDict(from_attributes=True)


# Import existing TopicResponse from topics schema
from app.schemas.topic import TopicResponse
```

---

## 8. Authentication & Authorization

### 8.1 Access Control Rules

```python
def can_access_episode(user: User, podcast: Podcast) -> bool:
    """
    Determine if user can access episodes from podcast.

    Rules:
    1. Public podcast (is_public=True): ANY authenticated user
    2. Private podcast (is_public=False): ONLY podcast owner
    """
    if podcast.is_public:
        return True  # Any logged-in user

    return podcast.user_id == user.user_id  # Only owner
```

### 8.2 Endpoint Protection

All episode endpoints require:
1. **Authentication**: Valid JWT token via `Depends(get_current_user)`
2. **Authorization**: Access check via `check_episode_access(user_id, episode_id)`

### 8.3 Frontend Authentication

**File**: `frontend/middleware.ts` (existing)

```typescript
export async function middleware(request: NextRequest) {
  const token = await getToken({ req: request });

  if (!token && request.nextUrl.pathname.startsWith('/episodes')) {
    return NextResponse.redirect(new URL('/login', request.url));
  }

  return NextResponse.next();
}

export const config = {
  matcher: ['/episodes/:path*', '/(dashboard)/:path*']
};
```

---

## 9. Testing Strategy

### 9.1 Backend Tests

#### Unit Tests

**File**: `backend/tests/unit/services/test_episode_service.py`

```python
class TestEpisodeService:
    """Test EpisodeService.get_episode_detail() enhancements."""

    async def test_get_episode_detail_includes_topics(self, session):
        """Test that episode detail includes topics."""
        # Setup: Create episode with topics
        episode = await create_episode_with_topics(session)

        # Execute
        service = EpisodeService(session)
        result = await service.get_episode_detail(episode.episode_id)

        # Assert
        assert "topics" in result
        assert len(result["topics"]) == 2
        assert result["topics"][0]["title"] == "AI in Healthcare"

    async def test_get_episode_detail_includes_articles(self, session):
        """Test that episode detail includes articles with RSS source."""
        # Setup: Create episode with articles
        episode = await create_episode_with_articles(session)

        # Execute
        service = EpisodeService(session)
        result = await service.get_episode_detail(episode.episode_id)

        # Assert
        assert "articles" in result
        assert len(result["articles"]) > 0
        assert "rss_source" in result["articles"][0]
        assert result["articles"][0]["rss_source"]["source_name"] == "MIT Tech Review"

    async def test_check_episode_access_public_podcast(self, session):
        """Test access to public podcast episode."""
        # Setup: Public podcast
        podcast = await create_podcast(session, is_public=True, user_id=1)
        episode = await create_episode(session, podcast_id=podcast.podcast_id)

        # Execute: Different user
        service = EpisodeService(session)
        has_access = await service.check_episode_access(user_id=999, episode_id=episode.episode_id)

        # Assert: Any user can access
        assert has_access is True

    async def test_check_episode_access_private_podcast_owner(self, session):
        """Test owner can access private podcast episode."""
        # Setup: Private podcast
        podcast = await create_podcast(session, is_public=False, user_id=1)
        episode = await create_episode(session, podcast_id=podcast.podcast_id)

        # Execute: Owner
        service = EpisodeService(session)
        has_access = await service.check_episode_access(user_id=1, episode_id=episode.episode_id)

        # Assert: Owner can access
        assert has_access is True

    async def test_check_episode_access_private_podcast_denied(self, session):
        """Test non-owner cannot access private podcast episode."""
        # Setup: Private podcast
        podcast = await create_podcast(session, is_public=False, user_id=1)
        episode = await create_episode(session, podcast_id=podcast.podcast_id)

        # Execute: Non-owner
        service = EpisodeService(session)
        has_access = await service.check_episode_access(user_id=999, episode_id=episode.episode_id)

        # Assert: Access denied
        assert has_access is False
```

#### Integration Tests

**File**: `backend/tests/integration/api/test_episode_api.py`

```python
class TestEpisodeAPI:
    """Test episode API endpoints."""

    async def test_get_episode_detail_success(self, client, auth_headers, episode_with_data):
        """Test GET /api/v1/episodes/{id} returns complete data."""
        response = await client.get(
            f"/api/v1/episodes/{episode_with_data.episode_id}",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()

        # Check all fields present
        assert "episodeId" in data
        assert "segments" in data
        assert "topics" in data  # NEW
        assert "articles" in data  # ENHANCED
        assert len(data["topics"]) > 0
        assert len(data["articles"]) > 0

    async def test_stream_episode_audio_success(self, client, auth_headers, completed_episode):
        """Test GET /api/v1/episodes/{id}/audio streams audio."""
        response = await client.get(
            f"/api/v1/episodes/{completed_episode.episode_id}/audio",
            headers=auth_headers
        )

        assert response.status_code == 200
        assert response.headers["content-type"] == "audio/mpeg"
        assert "accept-ranges" in response.headers
        assert response.headers["accept-ranges"] == "bytes"

    async def test_stream_audio_range_request(self, client, auth_headers, completed_episode):
        """Test audio streaming supports range requests."""
        response = await client.get(
            f"/api/v1/episodes/{completed_episode.episode_id}/audio",
            headers={**auth_headers, "Range": "bytes=0-1023"}
        )

        assert response.status_code == 206  # Partial Content
        assert "content-range" in response.headers

    async def test_access_denied_private_episode(self, client, auth_headers_other_user, private_episode):
        """Test access denied for private podcast episode."""
        response = await client.get(
            f"/api/v1/episodes/{private_episode.episode_id}",
            headers=auth_headers_other_user
        )

        assert response.status_code == 403
        assert "access" in response.json()["detail"].lower()
```

### 9.2 Frontend Tests

#### Component Tests

**File**: `frontend/tests/components/WaveformAudioPlayer.test.tsx`

```typescript
describe('WaveformAudioPlayer', () => {
  it('renders waveform with correct number of bars', () => {
    render(<WaveformAudioPlayer audioUrl="/test.mp3" episodeTitle="Test" />);

    const bars = screen.getAllByRole('button', { name: /waveform bar/i });
    expect(bars).toHaveLength(100);
  });

  it('plays audio when play button clicked', async () => {
    const { container } = render(<WaveformAudioPlayer audioUrl="/test.mp3" episodeTitle="Test" />);

    const playButton = screen.getByRole('button', { name: /play/i });
    await userEvent.click(playButton);

    const audio = container.querySelector('audio');
    expect(audio).toHaveAttribute('src', '/test.mp3');
    // Mock audio play
  });

  it('seeks when clicking on waveform bar', async () => {
    render(<WaveformAudioPlayer audioUrl="/test.mp3" episodeTitle="Test" durationSeconds={180} />);

    const bars = screen.getAllByRole('button', { name: /waveform bar/i });
    await userEvent.click(bars[50]); // Click middle bar

    // Expect audio currentTime to be ~90s (50% of 180s)
  });
});
```

#### E2E Tests

**File**: `frontend/tests/e2e/episode-detail.spec.ts`

```typescript
test.describe('Episode Detail Page', () => {
  test('displays episode information correctly', async ({ page }) => {
    await page.goto('/episodes/42');

    await expect(page.getByRole('heading', { name: /episode 15/i })).toBeVisible();
    await expect(page.getByText(/ai breakthroughs/i)).toBeVisible();
    await expect(page.getByRole('button', { name: /play episode/i })).toBeVisible();
  });

  test('plays audio when play button clicked', async ({ page }) => {
    await page.goto('/episodes/42');

    const playButton = page.getByRole('button', { name: /play episode/i });
    await playButton.click();

    await expect(page.getByRole('button', { name: /pause/i })).toBeVisible();
  });

  test('displays segment timeline', async ({ page }) => {
    await page.goto('/episodes/42');

    await expect(page.getByTestId('segment-timeline')).toBeVisible();

    const segmentBlocks = page.getByTestId('segment-block');
    await expect(segmentBlocks).toHaveCount(6); // Assuming 6 segments
  });

  test('expands topic research sources', async ({ page }) => {
    await page.goto('/episodes/42');

    const topicCard = page.getByText(/ai in healthcare/i);
    await topicCard.click();

    await expect(page.getByText(/research sources/i)).toBeVisible();
    await expect(page.getByRole('link', { name: /external/i })).toHaveCount(3);
  });

  test('redirects to login if not authenticated', async ({ page }) => {
    // Clear auth cookies
    await page.context().clearCookies();

    await page.goto('/episodes/42');

    await expect(page).toHaveURL(/\/login/);
  });

  test('shows 403 for unauthorized private episode', async ({ page }) => {
    // Login as different user
    await loginAs(page, 'other-user@example.com');

    await page.goto('/episodes/999'); // Private episode

    await expect(page.getByText(/access denied|forbidden/i)).toBeVisible();
  });
});
```

### 9.3 Test Coverage Goals

- **Backend**: 80%+ coverage (enforced by CI)
- **Frontend**: 70%+ coverage (components)
- **E2E**: 100% critical user paths

---

## 10. Implementation Plan

### 10.1 Phase Breakdown

#### Phase 2: Contract Validation & Code Generation (Week 1, Days 1-2)
**Duration**: 2 days
**Deliverables**:
- ✅ OpenAPI contract updates validated
- ✅ TypeScript types generated from contracts
- ✅ Pydantic schemas updated
- ✅ Contract validation tests passing

**Tasks**:
1. Update `api-contracts/v1/episodes-api.yaml` with new fields
2. Run type generation: `npm run generate-types`
3. Update Pydantic schemas in `backend/app/schemas/episode.py`
4. Write contract validation tests
5. Validate all endpoints with Schemathesis (200 requests)

**Acceptance Criteria**:
- [ ] All contracts pass OpenAPI validation
- [ ] TypeScript types generated without errors
- [ ] Pydantic schemas match OpenAPI specs
- [ ] Schemathesis tests 100% pass rate

---

#### Phase 3: Implementation (Week 1, Days 3-5 + Week 2, Days 1-2)
**Duration**: 5 days (Backend + Frontend parallel)

##### Backend Implementation (Days 3-5)
**TDD Workflow**: Red → Green → Refactor

**Day 3: Service Layer**
- 🔴 Write test: `test_get_episode_detail_includes_topics()`
- 🟢 Implement: Add topics query to `get_episode_detail()`
- 🔵 Refactor: Optimize JOIN queries
- 🔴 Write test: `test_get_episode_detail_includes_articles()`
- 🟢 Implement: Add articles query with RSS source
- 🔵 Refactor: Extract query builders
- 🔴 Write test: `test_check_episode_access_public_podcast()`
- 🟢 Implement: `check_episode_access()` with `is_public` logic
- 🔵 Refactor: Add comprehensive logging
- **Coverage Check**: Run `pytest --cov` → Expect 80%+

**Day 4: Audio Streaming Service**
- 🔴 Write test: `test_parse_file_uri_success()`
- 🟢 Implement: `AudioStreamingService.parse_file_uri()`
- 🔵 Refactor: Add path traversal prevention
- 🔴 Write test: `test_stream_audio_file_success()`
- 🟢 Implement: `stream_audio_file()` with FileResponse
- 🔴 Write test: `test_stream_audio_file_not_found()`
- 🟢 Implement: Error handling for missing files
- 🔵 Refactor: Add content type detection
- **Coverage Check**: `pytest tests/unit/services/test_audio_streaming_service.py --cov` → 80%+

**Day 5: API Endpoints**
- 🔴 Write integration test: `test_stream_episode_audio_success()`
- 🟢 Implement: `GET /api/v1/episodes/{id}/audio`
- 🔵 Refactor: Extract access control middleware
- 🔴 Write test: `test_stream_segment_audio_success()`
- 🟢 Implement: `GET /api/v1/episodes/{id}/segments/{sid}/audio`
- 🔴 Write test: `test_access_denied_private_episode()`
- 🟢 Implement: Access control in endpoints
- 🔵 Refactor: DRY up access checks
- **Coverage Check**: `pytest tests/integration/api/test_episode_api.py --cov` → 80%+

**Acceptance Criteria (Backend)**:
- [ ] All unit tests passing (80%+ coverage)
- [ ] All integration tests passing
- [ ] `mypy` type check passing
- [ ] `ruff check` linting passing
- [ ] Manual API testing with curl/Postman successful

##### Frontend Implementation (Week 2, Days 1-2)
**TDD Workflow**: Component tests → Implementation → E2E tests

**Day 1: Enhanced Components**
- 🔴 Write test: `WaveformAudioPlayer.test.tsx`
- 🟢 Implement: `WaveformAudioPlayer` component
- 🔵 Refactor: Extract audio hook (`useAudioPlayer`)
- 🔴 Write test: `InteractiveSegmentTimeline.test.tsx`
- 🟢 Implement: `InteractiveSegmentTimeline` with playback
- 🔵 Refactor: Extract segment colors to constants
- 🔴 Write test: `TopicCards.test.tsx`
- 🟢 Implement: `TopicCards` with expandable sources
- 🔵 Refactor: Extract animation variants
- **Coverage Check**: `npm run test:coverage` → 70%+

**Day 2: API Integration & Page Assembly**
- 🔴 Write test: `useEpisodeQuery.test.ts`
- 🟢 Implement: React Query hooks
- 🔴 Write test: `episodesApi.test.ts`
- 🟢 Implement: API client functions
- 🟢 Assemble: Public episode page (`/episodes/[episode_id]/page.tsx`)
- 🟢 Assemble: Dashboard episode page (update existing)
- 🔴 Write E2E test: `episode-detail.spec.ts`
- 🟢 Run E2E tests with Playwright
- 🔵 Refactor: Extract shared page logic
- **Coverage Check**: `npm run test:e2e` → All critical paths passing

**Acceptance Criteria (Frontend)**:
- [ ] All component tests passing (70%+ coverage)
- [ ] All E2E tests passing
- [ ] TypeScript compilation successful (`npm run type-check`)
- [ ] ESLint passing (`npm run lint`)
- [ ] Manual browser testing (Chrome, Firefox, Safari)
- [ ] Accessibility audit passing (Lighthouse AA score)

---

#### Phase 4: Code Review (Week 2, Day 3)
**Duration**: 1 day
**Deliverables**:
- ✅ Code review report
- ✅ All issues addressed or documented

**Review Checklist**:
1. **Architecture & Design Quality**
   - [ ] SOLID principles followed
   - [ ] Proper separation of concerns
   - [ ] Database queries optimized (N+1 queries avoided)
   - [ ] No code duplication

2. **Security Vulnerabilities**
   - [ ] No SQL injection risks
   - [ ] Path traversal prevented in audio streaming
   - [ ] XSS prevention via proper escaping
   - [ ] CSRF tokens on forms
   - [ ] Rate limiting considered

3. **Performance & Optimization**
   - [ ] Database indexes used appropriately
   - [ ] API response times <2s (p95)
   - [ ] Frontend bundle size acceptable
   - [ ] Images/audio lazy loaded
   - [ ] Caching headers configured

4. **Contract Compliance**
   - [ ] All endpoints match OpenAPI specs
   - [ ] Response schemas validated
   - [ ] Error responses standardized

5. **Code Quality & Best Practices**
   - [ ] Type safety (Python type hints, TypeScript strict mode)
   - [ ] Error handling comprehensive
   - [ ] Logging appropriate
   - [ ] Tests cover edge cases
   - [ ] Documentation complete

**Acceptance Criteria**:
- [ ] Code review approved by senior developer
- [ ] All critical issues resolved
- [ ] Minor issues documented for future work

---

#### Phase 5: Test Impact Analysis (Week 2, Day 4)
**Duration**: 1 day
**Deliverables**:
- ✅ Test impact report
- ✅ All affected tests updated
- ✅ Coverage maintained at 80%+

**Tasks**:
1. Identify affected tests:
   - `test_episode_api.py` - Update for new fields
   - `test_episode_service.py` - Add topics/articles tests
   - Frontend component tests - Update snapshots
2. Run full test suite
3. Fix failing tests
4. Add missing test cases
5. Verify coverage

**Acceptance Criteria**:
- [ ] All tests passing (backend + frontend)
- [ ] Coverage ≥80% (backend), ≥70% (frontend)
- [ ] No regression in existing functionality

---

#### Phase 6: Integration Validation (Week 2, Day 5)
**Duration**: 1 day
**Deliverables**:
- ✅ Integration validation report
- ✅ All automated checks passing

**Validation Steps**:
1. **Contract Compliance**
   - Run Schemathesis: `schemathesis run api-contracts/v1/episodes-api.yaml`
   - Expect: 200 requests, 100% success rate

2. **Database Schema Validation**
   - Check migrations applied: `alembic current`
   - Verify foreign keys intact
   - Check indexes exist on join columns

3. **Full Test Suite**
   - Backend: `pytest --cov=backend --cov-report=term-missing`
   - Frontend: `npm run test && npm run test:e2e`
   - Expect: 80%+ coverage, all tests passing

4. **Type Checking**
   - Backend: `mypy backend/`
   - Frontend: `npm run type-check`
   - Expect: No errors

5. **Linting**
   - Backend: `ruff check backend/`
   - Frontend: `npm run lint`
   - Expect: No errors

6. **Security Scan**
   - Backend: `bandit -r backend/app && safety check`
   - Frontend: `npm audit`
   - Expect: No critical vulnerabilities

**Acceptance Criteria**:
- [ ] Contract compliance: 100% pass
- [ ] Test suite: 100% pass
- [ ] Type checking: 0 errors
- [ ] Linting: 0 errors
- [ ] Security: 0 critical issues

---

#### Phase 7: E2E Testing & Auto-Fix (Week 3, Day 1)
**Duration**: 1 day
**Deliverables**:
- ✅ E2E test results
- ✅ Integration issues resolved

**E2E Test Scenarios**:
1. **Happy Path**
   - Login as user
   - Navigate to public episode
   - Play audio
   - Click segment → Plays segment audio
   - Expand topic → View research sources
   - Click article link → Opens in new tab

2. **Authentication Flow**
   - Not logged in → Redirected to /login
   - Login → Redirected back to episode
   - Logout → Redirected to /login

3. **Authorization Flow**
   - Login as user A
   - Try to access user B's private episode
   - Expect: 403 Forbidden
   - Access user B's public episode
   - Expect: Success

4. **Error Handling**
   - Access non-existent episode → 404 page
   - Network error during playback → Retry button
   - Failed episode → Retry button visible (owner only)

**Auto-Fix Strategy**:
- Run E2E tests
- If failures detected:
  1. Collect logs (browser console, network, backend)
  2. Identify root cause
  3. Apply fix (max 2 attempts)
  4. Re-run tests
- If still failing: Escalate to human

**Acceptance Criteria**:
- [ ] All E2E tests passing
- [ ] No console errors
- [ ] No network errors (except intentional)
- [ ] Performance within targets (<2s page load)

---

#### Phase 8: Human Approval & Merge (Week 3, Day 2)
**Duration**: 1 day (includes review time)
**Deliverables**:
- ✅ GitHub Pull Request
- ✅ Human approval
- ✅ Merged to main branch

**PR Template**:
```markdown
## Episode Detail Pages Implementation

### Summary
Implements episode detail pages with enhanced audio playback, segment timeline, topics display, and source articles. Follows Workflow A (Full Pipeline) with comprehensive testing and validation.

### Changes
**Backend**:
- Enhanced `EpisodeService.get_episode_detail()` to include topics and articles
- Added `AudioStreamingService` for local audio file streaming
- Implemented `GET /api/v1/episodes/{id}/audio` endpoint
- Implemented `GET /api/v1/episodes/{id}/segments/{sid}/audio` endpoint
- Enhanced access control with `podcast.is_public` flag support

**Frontend**:
- Created `WaveformAudioPlayer` component with visual waveform
- Created `InteractiveSegmentTimeline` with segment playback
- Created `TopicCards` with expandable research sources
- Updated episode detail pages (public + dashboard)
- Integrated with backend APIs

### Testing
- ✅ Backend unit tests: 85% coverage
- ✅ Backend integration tests: All passing
- ✅ Frontend component tests: 75% coverage
- ✅ E2E tests: All critical paths passing
- ✅ Contract validation: 100% pass (Schemathesis)
- ✅ Type checking: No errors
- ✅ Linting: No errors
- ✅ Security scan: No critical issues

### Performance
- Page load time: 1.2s (p95) ✅ Target: <2s
- Audio start latency: 0.6s ✅ Target: <1s
- Segment click-to-play: 320ms ✅ Target: <500ms

### Accessibility
- ✅ WCAG 2.1 AA compliant
- ✅ Keyboard navigation support
- ✅ Screen reader compatible
- ✅ Color contrast 4.5:1+

### Screenshots
[Attach screenshots of episode detail page]

### Checklist
- [ ] Code review approved
- [ ] All tests passing
- [ ] Documentation updated
- [ ] No breaking changes
- [ ] Database migrations applied
- [ ] Environment variables documented

### Breaking Changes
None

### Migration Notes
- Run `alembic upgrade head` (no new migrations needed)
- No environment variable changes

### Deployment Notes
- Audio files must be in `/output/` directory
- `STORAGE_MODE=local` for development
- For production, consider migrating to S3/MinIO

---

🤖 Generated with [Claude Code](https://claude.com/claude-code)

Co-Authored-By: Claude <noreply@anthropic.com>
```

**Approval Process**:
1. Create PR via `gh pr create`
2. Human review (30-60 minutes)
3. Decision:
   - **Approve** → Merge with squash commit
   - **Request Changes** → Agent addresses feedback, re-submit
   - **Reject** → Create GitHub issue for redesign

**Acceptance Criteria**:
- [ ] PR created with comprehensive description
- [ ] Human approval received
- [ ] CI/CD pipeline passing
- [ ] Merged to main branch
- [ ] Post-merge verification successful

---

### 10.2 Timeline Summary

| Phase | Duration | Start | End |
|-------|----------|-------|-----|
| Phase 1: Design & Contracts | 2 days | Week 1, Day 1 | Week 1, Day 2 |
| Phase 2: Contract Validation | 1 day | Week 1, Day 3 | Week 1, Day 3 |
| Phase 3: Implementation (Backend) | 3 days | Week 1, Day 4 | Week 2, Day 1 |
| Phase 3: Implementation (Frontend) | 2 days | Week 2, Day 2 | Week 2, Day 3 |
| Phase 4: Code Review | 1 day | Week 2, Day 4 | Week 2, Day 4 |
| Phase 5: Test Impact Analysis | 1 day | Week 2, Day 5 | Week 2, Day 5 |
| Phase 6: Integration Validation | 1 day | Week 3, Day 1 | Week 3, Day 1 |
| Phase 7: E2E Testing | 1 day | Week 3, Day 2 | Week 3, Day 2 |
| Phase 8: Human Approval & Merge | 1 day | Week 3, Day 3 | Week 3, Day 3 |
| **Total** | **13 days** | **Week 1, Day 1** | **Week 3, Day 3** |

**Estimated Cost**: $10-15 (LLM API calls for Workflow A execution)

---

## 11. Risks & Mitigations

### 11.1 Technical Risks

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| **Audio streaming performance** | HIGH | MEDIUM | Implement caching headers, use CDN for production, optimize file sizes |
| **N+1 query issues** | HIGH | MEDIUM | Use SQLAlchemy `selectinload()`, monitor query counts, add indexes |
| **Authentication bypass** | CRITICAL | LOW | Thorough testing of access control, security audit, penetration testing |
| **Path traversal in audio serving** | CRITICAL | LOW | Strict URI validation, path resolution checks, security review |
| **Large episode files (>100MB)** | MEDIUM | HIGH | Implement chunked streaming, range request support, compression |
| **Browser compatibility** | MEDIUM | MEDIUM | Comprehensive browser testing, polyfills for older browsers |
| **Type mismatch (OpenAPI vs Pydantic)** | HIGH | LOW | Automated contract validation, type generation from single source |

### 11.2 Process Risks

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| **Scope creep** | MEDIUM | MEDIUM | Strict adherence to requirements, change control process |
| **Testing gaps** | HIGH | MEDIUM | 80%+ coverage requirement, automated testing in CI/CD |
| **Integration failures** | MEDIUM | MEDIUM | Phase 6 validation gate, automated integration tests |
| **Human review bottleneck** | LOW | MEDIUM | Clear PR template, async review process, time-boxed review |

---

## 12. Open Questions

### 12.1 For User Clarification

1. **Research Sources Table**: Does a `research_sources` table exist, or should research sources be derived from `rss_articles`?
   - **Impact**: Topic display functionality
   - **Decision needed by**: Phase 2 (Contract Validation)

2. **Audio File Format**: Should we support multiple audio formats (MP3, WAV, OGG) or standardize on one?
   - **Current**: Supports any format via file extension detection
   - **Recommendation**: Standardize on MP3 for consistency

3. **Segment Playback UX**: Should clicking on a segment in the timeline:
   - A) Play only that segment (current design)
   - B) Play from that segment to end of episode
   - C) Both options available
   - **Decision needed by**: Phase 3 (Implementation)

4. **Failed Episode Retry**: Who should see the retry button?
   - **Current**: Only episode owner
   - **Alternative**: Any user with editor role on podcast

5. **Audio Caching Strategy**:
   - **Development**: No caching needed (local files)
   - **Production**: Should we use CDN (CloudFlare, CloudFront) or serve directly from app server?

### 12.2 Technical Investigations

1. **MinIO Integration**: Is MinIO already configured? Check `docker-compose.yml`
   - **Action**: Verify MinIO setup in Phase 2

2. **Podcast Cover Image**: Does `podcasts.cover_image` store binary data or file path?
   - **Action**: Check schema in Phase 2

3. **Episode Polling Frequency**: Is 5 seconds optimal or should we use exponential backoff?
   - **Current**: Fixed 5s interval
   - **Alternative**: Start at 2s, backoff to 10s

---

## Appendix A: File Checklist

### Backend Files
- [ ] `backend/app/services/episode_service.py` - Enhanced `get_episode_detail()`
- [ ] `backend/app/services/audio_streaming_service.py` - NEW
- [ ] `backend/app/api/v1/episodes.py` - Add streaming endpoints
- [ ] `backend/app/schemas/episode.py` - Add topics, articles, URLs
- [ ] `backend/tests/unit/services/test_episode_service.py` - Add tests
- [ ] `backend/tests/unit/services/test_audio_streaming_service.py` - NEW
- [ ] `backend/tests/integration/api/test_episode_api.py` - Add streaming tests

### Frontend Files
- [ ] `frontend/components/episodes/WaveformAudioPlayer.tsx` - NEW
- [ ] `frontend/components/episodes/InteractiveSegmentTimeline.tsx` - NEW
- [ ] `frontend/components/episodes/TopicCards.tsx` - NEW
- [ ] `frontend/components/episodes/EpisodeDetailHeader.tsx` - Update
- [ ] `frontend/app/episodes/[episode_id]/page.tsx` - Implement
- [ ] `frontend/app/(dashboard)/podcasts/[id]/episodes/[episode_id]/page.tsx` - Update
- [ ] `frontend/lib/api/episodes.ts` - Add API functions
- [ ] `frontend/lib/hooks/useEpisodeQuery.ts` - Add React Query hooks
- [ ] `frontend/lib/types/episode.ts` - Add enhanced types
- [ ] `frontend/tests/components/WaveformAudioPlayer.test.tsx` - NEW
- [ ] `frontend/tests/e2e/episode-detail.spec.ts` - NEW

### Documentation Files
- [x] `docs/design/DD-EpisodeDetail-Pages.md` - This document
- [ ] `docs/db_datamodel.md` - Update if schema changes
- [ ] `docs/api-design.md` - Document new endpoints
- [ ] `api-contracts/v1/episodes-api.yaml` - Update OpenAPI contract

---

## Appendix B: Success Criteria

### Must Have (MVP)
- ✅ Episode detail pages accessible and functional
- ✅ Full episode audio playback working
- ✅ Segment timeline displayed
- ✅ Topics and articles displayed
- ✅ Authentication and authorization working
- ✅ 80%+ test coverage (backend)
- ✅ All E2E tests passing

### Should Have
- ✅ Individual segment playback
- ✅ Expandable topic research sources
- ✅ Waveform visualization
- ✅ Smooth animations
- ✅ Accessibility compliance (WCAG AA)

### Nice to Have (Future)
- ⏭️ Keyboard shortcuts for audio player
- ⏭️ Playlist functionality (auto-play next episode)
- ⏭️ Share episode with timestamp
- ⏭️ Episode transcription display
- ⏭️ Audio visualization (real-time waveform)

---

**Document Version**: 1.0
**Last Updated**: 2025-11-17
**Total Pages**: ~50
**Word Count**: ~15,000

---

**Next Steps**:
1. ✅ Phase 1 Complete - Await human approval
2. → Phase 2: Contract Validation & Code Generation
3. → Phase 3: Implementation (TDD workflow)
4. → Phases 4-8: Review, Testing, Validation, Merge

**Estimated Timeline**: 13 days (3 weeks)
**Estimated Cost**: $10-15 (LLM API usage)
**Risk Level**: MEDIUM-HIGH (25/50)
**Confidence**: HIGH (comprehensive design, clear requirements)
