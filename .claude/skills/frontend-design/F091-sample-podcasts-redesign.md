# F091 Sample Podcasts Section Redesign

## Design Direction: Spotify-Inspired "Sonic Noir"

**Aesthetic**: Clean, modern dark theme with emerald green accents
**Tone**: Premium streaming service feel - polished, functional, immersive
**Key Differentiator**: Seamless audio preview with elegant info reveal

## Issues Addressed

1. **Audio Playback**: Play button only shows toast, doesn't play audio
2. **Card Height Inconsistency**: Cards have variable heights due to optional content
3. **Image Proportions**: Cover images too large (full aspect-square)
4. **Description Truncation**: "..." not clickable, no way to see full info
5. **Missing Caster Info**: No host/guest information displayed

## Design Solutions

### 1. Uniform Card Layout (Fixed Height: 340px)

```
┌─────────────────────────────┐
│  ┌─────────────────────┐    │
│  │    Cover Image      │    │  ← 160px height (aspect-[4/3])
│  │    (with overlay)   │    │
│  │        ▶️           │    │  ← Play button centered
│  └─────────────────────┘    │
│                             │
│  Podcast Title              │  ← line-clamp-1
│  Description text that...   │  ← line-clamp-2 + clickable "..."
│                             │
│  👥 150  |  ⏱️ 19 min       │  ← Stats row
│                             │
│  ──────────────────────     │  ← Divider
│  Latest: Episode title...   │  ← Always shown (placeholder if none)
└─────────────────────────────┘
```

### 2. Clickable Description Modal

When user clicks "..." on truncated description:

```
┌─────────────────────────────────────────┐
│  [Cover]  Podcast Title                 │
│           ═══════════════               │
│                                         │
│  ABOUT                                  │
│  Full podcast description spanning      │
│  multiple lines without truncation...   │
│                                         │
│  LATEST EPISODE                         │
│  "Episode Title Goes Here"              │
│  December 13, 2025                      │
│                                         │
│  HOSTS                                  │
│  👤 Alex Chen - Host                    │
│  👤 Jordan Lee - Co-host                │
│                                         │
│             [▶️ Play Episode]           │
└─────────────────────────────────────────┘
```

### 3. Audio Player Implementation

- Use HTML5 `<audio>` element with ref
- Single audio instance shared across cards (stop others when one plays)
- Visual feedback: pulsing animation on playing card
- Play/Pause toggle with loading state

### 4. Color Palette (Existing Sonic Noir)

```css
--background: oklch(0.12 0.005 270);  /* Deep dark */
--primary: oklch(0.65 0.2 155);       /* Emerald green */
--muted-foreground: oklch(0.6 0 0);   /* Subdued text */
--border: oklch(0.2 0.01 270);        /* Subtle borders */
```

## Component Architecture

```
SamplePodcastsSection/
├── AudioContext (shared audio state)
├── PodcastCard
│   ├── CoverImage (with play overlay)
│   ├── CardContent (title, description, stats)
│   └── LatestEpisodeRow
├── PodcastInfoModal
│   ├── Header (cover + title)
│   ├── Description
│   ├── LatestEpisode
│   ├── CastersList
│   └── PlayButton
└── CarouselNavigation
```

## API Changes Required

### Backend: Fix Audio URL Path
```python
# Line 762 in public_podcast_service.py
# FROM: audio_url = f"/api/episodes/{episode.episode_id}/audio"
# TO:   audio_url = f"/api/v1/episodes/{episode.episode_id}/audio"
```

### Frontend: Add Caster Data
Since caster info isn't in landing page API, we'll show "Host & Guests" placeholder and fetch details when modal opens (optional enhancement).

## Implementation Files

1. `frontend/components/landing/SamplePodcastsSection.tsx` - Main component
2. `frontend/components/landing/PodcastInfoModal.tsx` - Modal component
3. `backend/app/services/public_podcast_service.py` - Fix audio URL
4. `frontend/tests/unit/components/landing/SamplePodcastsSection.test.tsx` - Updated tests
5. `frontend/tests/e2e/specs/sample-podcasts.spec.ts` - E2E tests

## Accessibility

- Play button: `aria-label="Play [podcast name]"`
- Modal: Focus trap, ESC to close
- Carousel: Arrow key navigation
- Description: `aria-expanded` for truncation state
