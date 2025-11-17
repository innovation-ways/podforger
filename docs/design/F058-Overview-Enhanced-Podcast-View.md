# F058: Enhanced Podcast View - Functional Specification

**Feature ID**: F058
**Feature Name**: Enhanced Podcast View
**Status**: Design Phase
**Priority**: High
**Created**: 2025-11-11
**Last Updated**: 2025-11-11
**Design Version**: 1.0

---

## Table of Contents

1. [Overview](#overview)
2. [User Stories](#user-stories)
3. [Design Principles](#design-principles)
4. [Layout Architecture](#layout-architecture)
5. [Responsive Design Strategy](#responsive-design-strategy)
6. [Navigation & URL Structure](#navigation--url-structure)
7. [Component Hierarchy](#component-hierarchy)
8. [Shared UX Patterns](#shared-ux-patterns)
9. [User Flows](#user-flows)
10. [Accessibility Requirements](#accessibility-requirements)
11. [Design Tokens](#design-tokens)

---

## Overview

### Purpose

Transform the podcast management view from a simple grid layout to a sophisticated, Spotify-inspired master-detail interface that enables users to:
- View and manage their podcast collection efficiently
- Edit podcast configuration (description, casters, cover image, schedule, content areas)
- Browse completed episodes with rich metadata
- Play individual episode segments with interactive timeline visualization
- Manage episodes (play, download, share, edit metadata, archive)

### Current State

**Current URL**: `http://localhost:3000/dashboard/podcasts`

**Current Implementation**:
- Simple grid layout with `PodcastCard` components
- Filter tabs: All / Active / Archived
- Limited podcast details visible
- No in-place editing capabilities
- No episode detail view
- No segment-level playback

### Desired State

**Enhanced Multi-Zone Interface**:
- **Left Zone**: Scrollable podcast list with thumbnails, episode counts, last generated date
- **Middle Zone**: Selected podcast details (editable) + completed episodes list
- **Right Zone**: Episode detail drawer with interactive timeline and segment playback
- **Responsive**: Adapts seamlessly from mobile → tablet → desktop

---

## User Stories

### Epic: Enhanced Podcast Management

**As a podcast creator, I want to:**

1. **View My Podcast Collection**
   - See all active podcasts in a sidebar with thumbnails and metadata
   - Quickly identify podcasts by cover image, title, and episode count
   - See the date of the last generated episode at a glance

2. **Edit Podcast Configuration**
   - Toggle edit mode to modify podcast details without navigating away
   - Update description, casters, cover image, schedule, and content areas
   - Upload cover images via drag-and-drop or file browser
   - Crop cover images before saving
   - Select up to 5 content areas with visual chip interface
   - Configure episode generation schedule (daily/weekly/monthly/manual)
   - Preview voice samples for casters before confirming selection

3. **Browse Completed Episodes**
   - View only successfully generated episodes (hide failed/pending)
   - See episode title, date, duration, and thumbnail waveform
   - Access quick actions: play, download, share, edit, delete

4. **Explore Episode Details**
   - View episode in detailed drawer without losing podcast context
   - See interactive timeline showing all segments (intro, news, topics, outro, transitions)
   - Hover over timeline segments to preview and play individual MP3s
   - Expand topic cards to see descriptions and article sources
   - Play full episode audio with embedded player

5. **Manage Episodes**
   - Edit episode metadata (title, description)
   - Generate shareable links for episodes
   - Archive episodes (soft delete) with confirmation
   - Download episodes for offline use

---

## Design Principles

### 1. **Spotify-Inspired Aesthetics**

**Visual Hierarchy**:
- Generous whitespace (don't cram elements together)
- Clear size and weight differentiation for content layers
- Subtle elevation with light shadows instead of heavy borders
- Muted color palette with accent colors for primary actions

**Typography**:
- Clear heading hierarchy (H1 → H2 → H3 → body)
- Consistent font weights (700 for headings, 400/500 for body)
- Readable line height (1.5 for body text, 1.2 for headings)

**Iconography**:
- Modern icon set (Lucide or Heroicons)
- Consistent 20px/24px sizing
- Paired with labels for clarity (not icon-only buttons)

### 2. **Smooth Animations**

- Transitions: 200-300ms ease-in-out for selections
- Drawer open/close: 350ms spring animation
- Hover states: 150ms color/shadow transitions
- Loading states: Skeleton loaders (not spinners)

### 3. **Progressive Disclosure**

- Show essentials first (podcast list → details → episode → segments)
- Collapse advanced options until needed (edit mode toggle)
- Expandable cards for detailed information (topics, segments)

### 4. **Accessibility First**

- WCAG 2.1 AA compliance minimum
- Keyboard navigation for all interactions
- Screen reader announcements for state changes
- Focus visible indicators for all interactive elements
- Proper ARIA labels and roles

---

## Layout Architecture

### Three-Zone Desktop Layout (>1024px)

```
┌─────────────────────────────────────────────────────────────────┐
│  Navbar (top, sticky)                                           │
├───────┬─────────────────────────────────────┬───────────────────┤
│       │                                     │                   │
│  L    │           M I D D L E              │    R I G H T      │
│  E    │                                     │                   │
│  F    │  ┌────────────────────────┐        │  ┌──────────────┐│
│  T    │  │ Podcast Header         │        │  │ Episode      ││
│       │  │ - Cover, Title, Desc   │        │  │ Detail       ││
│  S    │  └────────────────────────┘        │  │ Drawer       ││
│  I    │                                     │  │              ││
│  D    │  ┌────────────────────────┐        │  │ - Timeline   ││
│  E    │  │ Edit Form (toggle)     │        │  │ - Player     ││
│  B    │  │ - Schedule, Casters    │        │  │ - Topics     ││
│  A    │  │ - Content Areas, Image │        │  │ - Actions    ││
│  R    │  └────────────────────────┘        │  │              ││
│       │                                     │  └──────────────┘│
│  P    │  ┌────────────────────────┐        │                   │
│  O    │  │ Episodes List          │        │                   │
│  D    │  │ - Completed only       │        │                   │
│  C    │  │ - Title, date, actions │        │                   │
│  A    │  └────────────────────────┘        │                   │
│  S    │                                     │                   │
│  T    │                                     │                   │
│  S    │                                     │                   │
│       │                                     │                   │
└───────┴─────────────────────────────────────┴───────────────────┘
  20%                50%                           30%
```

**Zone Responsibilities**:

- **Left Sidebar (20% width)**:
  - Podcast list with thumbnails
  - Active/archived filter toggle
  - Scroll independently
  - Always visible on desktop

- **Middle Panel (50% width)**:
  - Selected podcast details
  - Edit mode toggle
  - Episodes list (completed only)
  - Scroll independently

- **Right Drawer (30% width)**:
  - Episode detail view
  - Slides in when episode selected
  - Interactive timeline
  - Audio player
  - Topic cards

---

## Responsive Design Strategy

### Breakpoints

| Device    | Width      | Layout Strategy                                    |
|-----------|------------|----------------------------------------------------|
| Mobile    | < 768px    | Full-screen stack with bottom sheet drawer         |
| Tablet    | 768-1024px | Two-column: Sidebar (30%) + Main (70%)            |
| Desktop   | > 1024px   | Three-zone: Sidebar (20%) + Main (50%) + Drawer (30%) |

### Mobile Layout (< 768px)

**Stack Navigation**:
1. **Default View**: Podcast list (full screen)
2. **Tap Podcast**: Navigate to podcast detail (full screen)
3. **Tap Episode**: Bottom sheet drawer slides up (75% height)
4. **Back Button**: Returns to previous screen

**Bottom Sheet Drawer**:
- Slides up from bottom with spring animation
- Semi-transparent backdrop (dim background)
- Swipe down to close
- Full-height expansion on drag

**Navigation Pattern**:
```
Podcast List → Podcast Detail → Episode Detail (bottom sheet)
     ↑              ↓                    ↓
     ←──────────────┴────────────────────┘
         (Back button or swipe)
```

### Tablet Layout (768-1024px)

**Two-Column Split**:
- **Left (30%)**: Podcast list sidebar (persistent)
- **Right (70%)**: Podcast detail + episodes list

**Episode Detail**:
- Slides in from right as drawer (50% width)
- Overlays podcast detail with backdrop
- Click backdrop or close button to dismiss

### Desktop Layout (>1024px)

**Three-Zone Layout**:
- **Left (20%)**: Podcast list sidebar (persistent)
- **Middle (50%)**: Podcast detail + episodes list
- **Right (30%)**: Episode detail drawer (when episode selected)

**Zone Behavior**:
- All zones scroll independently
- Episode drawer slides in from right (no overlay)
- Smooth transitions between states

---

## Navigation & URL Structure

### URL-Based State Management

**Benefits**:
✅ Bookmarkable URLs for specific podcasts/episodes
✅ Browser back/forward navigation works naturally
✅ Shareable links to episodes
✅ Page refresh preserves context
✅ Better SEO for public podcast pages (future)

### URL Patterns

```
/dashboard/podcasts
→ Default view (no podcast selected)
→ Left sidebar visible, middle panel shows empty state

/dashboard/podcasts/[podcastId]
→ Podcast selected, shows details + episodes list
→ URL: /dashboard/podcasts/123
→ Browser back: returns to /dashboard/podcasts

/dashboard/podcasts/[podcastId]/[episodeId]
→ Episode selected, shows episode detail drawer
→ URL: /dashboard/podcasts/123/456
→ Browser back: returns to /dashboard/podcasts/123
→ Close drawer: navigates back to parent route
```

### Next.js 15 App Router Structure

```
app/
  (dashboard)/
    podcasts/
      page.tsx                    # Main podcasts list
      [podcastId]/
        page.tsx                  # Podcast detail + episodes list
        [episodeId]/
          page.tsx                # Episode detail (drawer)
```

### Navigation Behavior

**Selecting a Podcast**:
- Click podcast in left sidebar
- URL updates to `/dashboard/podcasts/[podcastId]`
- Middle panel loads podcast details
- Browser history adds entry (back button works)

**Selecting an Episode**:
- Click episode in episodes list
- URL updates to `/dashboard/podcasts/[podcastId]/[episodeId]`
- Episode drawer opens from right
- Browser history adds entry

**Closing Episode Drawer**:
- Click close button or backdrop (mobile/tablet)
- `router.back()` or navigate to `/dashboard/podcasts/[podcastId]`
- Drawer slides out with animation

**Direct Links**:
- User bookmarks `/dashboard/podcasts/123/456`
- Page loads with podcast 123 selected
- Episode 456 drawer opens automatically
- All zones render with correct data

---

## Component Hierarchy

### Top-Level Structure

```
EnhancedPodcastView
├─ PodcastListSidebar
│  ├─ FilterToggle (All / Active / Archived)
│  └─ PodcastList
│     └─ PodcastListItem[]
│        ├─ Thumbnail (cover image 48x48)
│        ├─ Title
│        ├─ EpisodeCount (e.g., "42 episodes")
│        └─ LastGeneratedDate (e.g., "Last: Nov 10")
│
├─ PodcastDetailPanel
│  ├─ PodcastHeader
│  │  ├─ CoverImage (256x256)
│  │  ├─ Title (editable in edit mode)
│  │  ├─ Description (editable in edit mode)
│  │  └─ EditModeToggle (Edit / Save / Cancel buttons)
│  │
│  ├─ PodcastEditForm (visible in edit mode)
│  │  ├─ CoverImageUpload
│  │  │  ├─ DragDropArea
│  │  │  ├─ FileInput (hidden, triggered by button)
│  │  │  ├─ ImageCropModal (react-image-crop or similar)
│  │  │  └─ PreviewThumbnail
│  │  │
│  │  ├─ DescriptionTextarea
│  │  │
│  │  ├─ ScheduleSelector
│  │  │  ├─ FrequencyDropdown (daily/weekly/monthly/manual)
│  │  │  ├─ DayOfWeekSelect (shown if weekly)
│  │  │  └─ TimeSelect (shown if not manual)
│  │  │
│  │  ├─ ContentAreaChipSelector
│  │  │  ├─ SelectedChips (max 5, drag to reorder)
│  │  │  └─ AvailableChips (click to select)
│  │  │     └─ DisabledState (when 5 selected)
│  │  │
│  │  └─ CasterCardList
│  │     └─ CasterCard[]
│  │        ├─ Avatar (48x48)
│  │        ├─ Name
│  │        ├─ Bio (truncated to 2 lines)
│  │        ├─ PersonalityTraits (chips)
│  │        ├─ ExpertiseAreas (chips)
│  │        ├─ VoiceSampleButton (click-to-play)
│  │        └─ SelectCheckbox
│  │
│  └─ EpisodesList
│     ├─ SectionHeader ("Completed Episodes")
│     └─ EpisodeCard[]
│        ├─ Thumbnail (waveform preview 64x64)
│        ├─ Title
│        ├─ Date (formatted: "Nov 10, 2025")
│        ├─ Duration (formatted: "15:30")
│        └─ QuickActions
│           ├─ PlayButton
│           ├─ DownloadButton
│           ├─ ShareButton
│           ├─ EditButton
│           └─ DeleteButton (archive)
│
└─ EpisodeDetailDrawer (slides in from right)
   ├─ DrawerHeader
   │  ├─ Title (editable)
   │  ├─ Metadata (date, duration)
   │  └─ CloseButton
   │
   ├─ EpisodeTimeline
   │  └─ SegmentBlock[]
   │     ├─ SegmentType (intro/news/topic/transition/outro)
   │     ├─ Duration (visual width proportional)
   │     ├─ ColorCode (by segment type)
   │     └─ HoverMiniPlayer
   │        ├─ SegmentTitle
   │        ├─ PlayPauseButton
   │        └─ ProgressBar
   │
   ├─ AudioPlayer (embedded, plays full episode)
   │  ├─ PlayPauseButton
   │  ├─ ProgressBar (scrubber)
   │  ├─ TimeDisplay (current / total)
   │  ├─ VolumeControl
   │  └─ DownloadButton
   │
   ├─ TopicsOverview
   │  └─ TopicCard[] (expandable)
   │     ├─ TopicTitle
   │     ├─ TopicDescription (collapsed)
   │     ├─ ArticleCount (e.g., "5 sources")
   │     └─ ExpandButton
   │
   └─ EpisodeActions
      ├─ ShareButton (copy link, social sharing)
      ├─ EditMetadataButton (title, description)
      └─ DeleteButton (archive with confirmation)
```

---

## Shared UX Patterns

### 1. Interactive Timeline with Segment Playback

**Visual Design**:
```
┌──────────────────────────────────────────────────────────────┐
│ Episode Timeline (12:34 total)                               │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│ ┌─┬───────────┬──┬────────────┬──┬────────────┬──┬─┐       │
│ │I│  News     │T │  AI Topic  │T │ Climate    │T │O│       │
│ └─┴───────────┴──┴────────────┴──┴────────────┴──┴─┘       │
│ 0:00  0:30   2:15  2:30      5:45  6:00     10:20 10:35     │
│        ↑ Hover shows mini player                            │
│                                                              │
│ ┌─────────────────────────────────────┐                     │
│ │ 🔊 News Summary (1:45)              │                     │
│ │ ▶️ │━━━━━━━━━━━━━━━━━━━━━━━━━| 0:23 │                     │
│ └─────────────────────────────────────┘                     │
└──────────────────────────────────────────────────────────────┘
```

**Segment Color Coding**:
- **Intro/Outro**: Light gray (#E5E7EB)
- **News**: Blue (#3B82F6)
- **Topics**: Green gradient (#10B981 → #059669)
- **Transitions**: Thin dark gray (#6B7280)

**Interaction**:
1. **Hover over segment** → Mini player appears above/below
2. **Click play** → Segment audio loads and plays
3. **Progress bar** → Shows current playback position
4. **Download icon** → Downloads individual segment MP3

**Technical Requirements**:
- Each segment block sized proportionally to `duration_seconds`
- Uses `audio_file_path` from `episode_segments` API response
- Lazy load audio files (only when hover or play)
- Separate `<audio>` element per segment
- Pause main episode player when segment plays

### 2. Voice Sample Inline Player (Click-to-Play)

**Design**:
```
┌───────────────────────────────────────┐
│ 🎙️ Sarah Johnson              [×]   │
│ Experienced tech journalist          │
│                                       │
│ 🧠 Personality: Curious, analytical  │
│ 🎯 Expertise: AI, Software, Startups │
│                                       │
│ [▶️ Voice Sample] [View Profile]    │
└───────────────────────────────────────┘
         ↓ (click)
┌───────────────────────────────────────┐
│ [⏸ Voice Sample] ━━━●━━━━━━ 0:05    │
└───────────────────────────────────────┘
```

**Behavior**:
1. **Click "Voice Sample"** button
2. Fetch voice sample file:
   - If `casters.voice_sample IS NOT NULL` → use `casters.voice_sample`
   - Else → join to `casters_ref` via `caster_ref_id` → use `casters_ref.voice_sample`
3. Load audio in inline mini player
4. Show play/pause toggle + progress bar
5. Auto-pause other playing voice samples (only one at a time)

**API Integration**:
```
GET /api/v1/casters/{caster_id}/voice-sample
→ Returns audio file (MP3/WAV) with appropriate MIME type
→ Implements fallback logic: casters → casters_ref
```

### 3. Cover Image Upload with Drag-and-Drop + Crop Tool

**Upload Flow**:
```
┌───────────────────────────────────────────────┐
│  Cover Image                                  │
│  ┌─────────────────────────────────────────┐ │
│  │                                         │ │
│  │     📁 Drag & drop image here          │ │
│  │        or click to browse              │ │
│  │                                         │ │
│  │     [Browse Files]                     │ │
│  └─────────────────────────────────────────┘ │
│  Supported: JPG, PNG, WebP (max 5MB)         │
└───────────────────────────────────────────────┘
         ↓ (file selected)
┌───────────────────────────────────────────────┐
│  Crop Your Image                              │
│  ┌─────────────────────────────────────────┐ │
│  │  [Image with crop overlay grid]        │ │
│  │  Aspect Ratio: 1:1 (Square)            │ │
│  └─────────────────────────────────────────┘ │
│  [Cancel]                         [Save]     │
└───────────────────────────────────────────────┘
```

**Features**:
- **Drag-and-drop area**: Highlight on drag-over
- **File browser fallback**: Hidden input triggered by button
- **Image validation**:
  - File type: JPEG, PNG, WebP
  - Max size: 5MB
  - Min dimensions: 512x512 (recommended: 1024x1024)
- **Crop tool**:
  - Library: react-image-crop or similar
  - Aspect ratio locked to 1:1 (square)
  - Zoom and pan controls
  - Preview thumbnail (256x256)
- **Save action**:
  - Upload cropped image to `POST /api/v1/podcasts/{id}/cover`
  - Backend stores image + crop parameters
  - Update UI with new cover image

### 4. Content Area Chip Selector (Max 5)

**Visual Design**:
```
┌─────────────────────────────────────────────────┐
│ Content Areas (3/5 selected)                    │
├─────────────────────────────────────────────────┤
│                                                 │
│ Selected:                                       │
│ ┌──────────┐ ┌──────────┐ ┌──────────┐        │
│ │ 📰 News  │ │ 💼 Busn. │ │ 🔬 Tech  │ [+Add]│
│ │    ✓     │ │    ✓     │ │    ✓     │        │
│ └──────────┘ └──────────┘ └──────────┘        │
│                                                 │
│ Available:                                      │
│ ┌──────────┐ ┌──────────┐ ┌──────────┐        │
│ │ ⚽ Sports│ │ 🎬 Entmt.│ │ 🏥 Health│        │
│ └──────────┘ └──────────┘ └──────────┘        │
│    (disabled when 5 selected)                  │
└─────────────────────────────────────────────────┘
```

**Behavior**:
1. **Selected chips** appear at top with checkmark and primary color border
2. **Available chips** appear below with muted style
3. **Click to toggle** selection
4. **Max 5 enforced**:
   - When 5 selected, available chips become disabled (grayed out)
   - Tooltip: "Maximum 5 content areas allowed"
5. **Drag to reorder** selected chips (affects display priority)
6. **Counter** shows "X/5 selected"

**Backend Integration**:
- Fetch all content areas: `GET /api/v1/content-areas`
- Fetch podcast's selected areas: Included in podcast detail response
- Update selection: `PUT /api/v1/podcasts/{id}` with `content_area_ids: [1, 3, 5]`
- Configurable max limit stored in `podforger_config.max_content_areas` (default: 5)

### 5. Schedule Selector (Dropdown)

**Dynamic UI Based on Frequency**:

```
Frequency: [▼ Weekly          ]
           ↓
Publish on: [▼ Monday          ]  (shown only if weekly)
Time:       [▼ 09:00 AM        ]  (shown for daily/weekly/monthly)
```

**Frequency Options**:
- **Daily**: Hide day selector, show time selector
- **Weekly**: Show day selector (Mon-Sun) + time selector
- **Monthly**: Show time selector (defaults to 1st of month at time)
- **Manual**: Hide day and time selectors (no automatic scheduling)

**Backend Integration**:
- Stored in `podcasts.episode_frequency` (VARCHAR)
- Stored in `podcasts.publication_schedule` (JSONB):
  ```json
  {
    "day_of_week": 0,  // 0=Mon, 6=Sun (null for daily/manual)
    "time_of_day": "09:00"  // HH:MM format
  }
  ```

---

## User Flows

### Flow 1: Edit Podcast Configuration

**Steps**:
1. User navigates to `/dashboard/podcasts/123`
2. Clicks **"Edit"** button in podcast header
3. Edit mode activates:
   - Description becomes textarea
   - Cover image shows upload area
   - Schedule selector appears
   - Content area selector appears
   - Caster cards show checkboxes
   - **Save** and **Cancel** buttons appear
4. User makes changes (e.g., upload new cover, select different casters)
5. Clicks **"Save"**
6. Frontend sends `PUT /api/v1/podcasts/123` with updated data
7. Backend validates and saves changes
8. UI exits edit mode, shows updated podcast details
9. Success toast: "Podcast updated successfully"

**Cancel Behavior**:
- Discards all changes
- Reverts to original values
- Exits edit mode
- No API call made

### Flow 2: Select and Play Episode Segment

**Steps**:
1. User navigates to `/dashboard/podcasts/123/456` (episode selected)
2. Episode detail drawer slides in from right
3. Interactive timeline displays all segments
4. User hovers over "AI Topic" segment (segment_type=topic)
5. Mini player appears above segment block:
   - Shows: "AI Topic (3:15)"
   - Play button + progress bar
6. User clicks **Play** button
7. Frontend fetches segment audio from `episode_segments.audio_file_path`
8. Segment audio plays in mini player
9. Main episode player pauses (if playing)
10. User can scrub progress bar or pause
11. Segment completes → mini player resets

**Segment Hover Behavior**:
- Mouse enter → Fade in mini player (150ms)
- Mouse leave → Fade out mini player (150ms)
- Click outside → Pause and hide player

### Flow 3: Share Episode

**Steps**:
1. User opens episode detail drawer
2. Clicks **"Share"** button in episode actions
3. Share modal appears with options:
   - **Copy Link**: Copies `/dashboard/podcasts/123/456` to clipboard
   - **Twitter**: Opens Twitter share dialog with pre-filled text
   - **LinkedIn**: Opens LinkedIn share dialog
   - **Email**: Opens email client with episode details
4. User clicks **"Copy Link"**
5. Toast notification: "Link copied to clipboard"
6. Modal closes

**Share Link Format**:
```
https://podforger.com/dashboard/podcasts/123/456
Title: "Episode 42: AI Breakthroughs"
Description: "Latest developments in AI..."
```

### Flow 4: Archive Episode (Soft Delete)

**Steps**:
1. User clicks **Delete** button on episode card
2. Confirmation modal appears:
   - "Are you sure you want to archive this episode?"
   - "This will remove it from your podcast feed but can be restored later."
   - **Cancel** / **Archive** buttons
3. User clicks **"Archive"**
4. Frontend sends `DELETE /api/v1/episodes/456`
5. Backend sets `is_active=false` (soft delete)
6. Episode card fades out with animation
7. Success toast: "Episode archived successfully"
8. Episode removed from UI
9. If episode drawer was open → closes automatically

**Restoration** (future enhancement):
- Archived episodes accessible via "Show Archived" toggle
- Restore button sends `PATCH /api/v1/episodes/456/restore`

---

## Accessibility Requirements

### WCAG 2.1 AA Compliance

**Keyboard Navigation**:
- All interactive elements focusable via Tab key
- Logical tab order (left sidebar → middle panel → right drawer)
- Escape key closes modals and drawers
- Arrow keys navigate lists (podcasts, episodes)
- Enter/Space activates buttons and selects items

**Screen Reader Support**:
- Semantic HTML (header, main, aside, article)
- ARIA labels for icon-only buttons
- ARIA live regions for dynamic content updates
- Role="dialog" for modals with proper focus trap
- Role="tablist" for filter tabs (All/Active/Archived)

**Focus Management**:
- Visible focus indicators (2px solid ring)
- Focus trap in modals and drawers
- Return focus to trigger element when closing
- Skip to content link for keyboard users

**Color Contrast**:
- Text: Minimum 4.5:1 contrast ratio
- Large text (18px+): Minimum 3:1 ratio
- Interactive elements: Minimum 3:1 against background
- Color not sole indicator (use icons + text)

**Responsive Text**:
- Base font size: 16px (1rem)
- Scalable with browser zoom (up to 200%)
- No horizontal scrolling at 320px width

**Alternative Text**:
- All images have descriptive alt text
- Decorative images use `alt=""`
- Icon buttons include aria-label

---

## Design Tokens

### Breakpoints

```css
--breakpoint-mobile: 0px;
--breakpoint-tablet: 768px;
--breakpoint-desktop: 1024px;
--breakpoint-wide: 1440px;
```

### Spacing Scale

```css
--space-1: 4px;
--space-2: 8px;
--space-3: 12px;
--space-4: 16px;
--space-6: 24px;
--space-8: 32px;
--space-12: 48px;
--space-16: 64px;
```

### Typography

```css
--font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', sans-serif;
--font-size-xs: 12px;
--font-size-sm: 14px;
--font-size-base: 16px;
--font-size-lg: 18px;
--font-size-xl: 20px;
--font-size-2xl: 24px;
--font-size-3xl: 30px;

--font-weight-normal: 400;
--font-weight-medium: 500;
--font-weight-semibold: 600;
--font-weight-bold: 700;

--line-height-tight: 1.2;
--line-height-normal: 1.5;
--line-height-relaxed: 1.75;
```

### Colors (Muted Palette)

```css
/* Neutrals */
--color-gray-50: #F9FAFB;
--color-gray-100: #F3F4F6;
--color-gray-200: #E5E7EB;
--color-gray-300: #D1D5DB;
--color-gray-400: #9CA3AF;
--color-gray-500: #6B7280;
--color-gray-600: #4B5563;
--color-gray-700: #374151;
--color-gray-800: #1F2937;
--color-gray-900: #111827;

/* Primary (Blue) */
--color-primary-50: #EFF6FF;
--color-primary-500: #3B82F6;
--color-primary-600: #2563EB;
--color-primary-700: #1D4ED8;

/* Success (Green) */
--color-success-500: #10B981;
--color-success-600: #059669;

/* Danger (Red) */
--color-danger-500: #EF4444;
--color-danger-600: #DC2626;
```

### Shadows

```css
--shadow-sm: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
--shadow-md: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
--shadow-lg: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
--shadow-xl: 0 20px 25px -5px rgba(0, 0, 0, 0.1);
```

### Border Radius

```css
--radius-sm: 4px;
--radius-md: 6px;
--radius-lg: 8px;
--radius-xl: 12px;
--radius-full: 9999px;
```

### Transitions

```css
--transition-fast: 150ms ease-in-out;
--transition-normal: 200ms ease-in-out;
--transition-slow: 300ms ease-in-out;
--transition-drawer: 350ms cubic-bezier(0.4, 0, 0.2, 1);
```

---

## Summary

This functional specification provides the foundation for implementing F058: Enhanced Podcast View. Key highlights:

✅ **Spotify-inspired** master-detail interface
✅ **Responsive design** (mobile → tablet → desktop)
✅ **URL-based state** management for bookmarkability
✅ **Interactive timeline** with segment-level playback
✅ **In-place editing** with drag-and-drop + crop tools
✅ **Voice sample preview** with fallback logic
✅ **Content area chips** with visual selection (max 5)
✅ **WCAG 2.1 AA** accessibility compliance
✅ **Smooth animations** and progressive disclosure

**Next Steps**:
1. Backend implementation (API endpoints, services, database)
2. Frontend implementation (React components, state management, UI)
3. Integration testing (API alignment, E2E user flows)
4. Accessibility audit (keyboard nav, screen readers, contrast)

---

**Document Status**: Ready for Implementation
**Approved By**: [To be filled after review]
**Implementation Start**: [To be scheduled]
